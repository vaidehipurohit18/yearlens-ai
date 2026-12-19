"""Ask Your Year conversational analysis routes."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.core.config import Settings, get_settings
from app.core.exceptions import AIQuotaExceededError, AIUnavailableError, AIValidationError, NotFoundError
from app.database.base import utcnow
from app.database.models import AnalysisRun, Conversation, ExtractedRecord, Message, User
from app.database.session import get_db
from app.services.ai.schemas import AskYourYearAIOutput
from app.services.ai.service import ask_your_year_ai, retrieve_relevant_records
from app.services.analytics.engine import compute_year_analytics
from app.services.evidence.service import resolve_and_filter_evidence_ids

router = APIRouter(prefix="/conversations", tags=["conversations"])


class CreateConversationRequest(BaseModel):
    workspace_id: uuid.UUID
    target_year: int = Field(ge=2000, le=2100)
    title: str = Field(default="Ask Your Year", min_length=1, max_length=200)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=2, max_length=2000)


class MessageResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    classification: str | None
    cited_evidence_ids: list[str]
    cited_source_ids: list[str]
    limitations: list[str]
    ai_model: str | None
    ai_status: str | None
    prompt_tokens: int
    completion_tokens: int
    created_at: datetime


class ConversationResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    target_year: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse] = []


class AskTurnResponse(BaseModel):
    user_message: MessageResponse
    assistant_message: MessageResponse
    follow_up_questions: list[str] = []


def _serialize_message(m: Message) -> MessageResponse:
    return MessageResponse(
        id=m.id,
        conversation_id=m.conversation_id,
        role=m.role,
        content=m.content,
        classification=m.classification,
        cited_evidence_ids=m.cited_evidence_ids or [],
        cited_source_ids=m.cited_source_ids or [],
        limitations=m.limitations or [],
        ai_model=m.ai_model,
        ai_status=m.ai_status,
        prompt_tokens=m.prompt_tokens,
        completion_tokens=m.completion_tokens,
        created_at=m.created_at,
    )


def _serialize_conversation(conv: Conversation, messages: list[Message] | None = None) -> ConversationResponse:
    return ConversationResponse(
        id=conv.id,
        workspace_id=conv.workspace_id,
        target_year=conv.target_year,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[_serialize_message(m) for m in (messages or [])],
    )


@router.get("", response_model=list[ConversationResponse])
def list_conversations(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConversationResponse]:
    require_workspace_access(db, workspace_id, user)
    rows = (
        db.execute(
            select(Conversation)
            .where(Conversation.workspace_id == workspace_id)
            .order_by(Conversation.updated_at.desc())
        )
        .scalars()
        .all()
    )
    return [_serialize_conversation(c) for c in rows]


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: CreateConversationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationResponse:
    ws, _ = require_workspace_access(db, payload.workspace_id, user)
    conv = Conversation(
        workspace_id=ws.id,
        user_id=user.id,
        target_year=payload.target_year,
        title=payload.title.strip(),
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _serialize_conversation(conv, [])


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationResponse:
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise NotFoundError("Conversation not found.")
    require_workspace_access(db, conv.workspace_id, user)
    messages = (
        db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc())
        )
        .scalars()
        .all()
    )
    return _serialize_conversation(conv, list(messages))


@router.post("/{conversation_id}/messages", response_model=AskTurnResponse, status_code=status.HTTP_201_CREATED)
def send_message(
    conversation_id: uuid.UUID,
    payload: SendMessageRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AskTurnResponse:
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise NotFoundError("Conversation not found.")
    require_workspace_access(db, conv.workspace_id, user)

    question = payload.content.strip()
    user_msg = Message(
        conversation_id=conv.id,
        workspace_id=conv.workspace_id,
        role="user",
        content=question,
    )
    db.add(user_msg)
    db.flush()

    history = (
        db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id, Message.id != user_msg.id)
            .order_by(Message.created_at.asc())
        )
        .scalars()
        .all()
    )

    records = (
        db.execute(
            select(ExtractedRecord).where(ExtractedRecord.workspace_id == conv.workspace_id)
        )
        .scalars()
        .all()
    )
    year_records = [r for r in records if r.record_year == conv.target_year]
    relevant = retrieve_relevant_records(year_records or list(records), question, limit=35)

    latest_run = db.execute(
        select(AnalysisRun)
        .where(AnalysisRun.workspace_id == conv.workspace_id, AnalysisRun.target_year == conv.target_year)
        .order_by(AnalysisRun.created_at.desc())
    ).scalars().first()
    if latest_run is not None:
        analytics_summary = latest_run.summary_payload
    else:
        analytics_summary = compute_year_analytics(list(records), target_year=conv.target_year).summary

    follow_ups: list[str] = []
    try:
        ai_res = ask_your_year_ai(
            target_year=conv.target_year,
            question=question,
            history=list(history),
            analytics_summary=analytics_summary,
            relevant_records=relevant,
            settings=settings,
        )
        parsed: AskYourYearAIOutput = ai_res.parsed  # type: ignore[assignment]
        verified_recs, rejected = resolve_and_filter_evidence_ids(
            db,
            workspace_id=conv.workspace_id,
            candidate_ids=parsed.cited_record_ids,
        )
        limitations = list(parsed.limitations)
        if rejected:
            limitations.append(f"Removed {len(rejected)} unverified evidence citation(s).")
        classification = parsed.classification
        if not verified_recs and classification in {"FACT", "INTERPRETATION"}:
            classification = "INSUFFICIENT_EVIDENCE"
            limitations.append("No verified record citations matched this response.")

        assistant_msg = Message(
            conversation_id=conv.id,
            workspace_id=conv.workspace_id,
            role="assistant",
            content=parsed.answer,
            classification=classification,
            cited_evidence_ids=[str(r.id) for r in verified_recs],
            cited_source_ids=list({str(r.source_id) for r in verified_recs}),
            limitations=limitations,
            ai_model=ai_res.model,
            ai_status="completed",
            prompt_tokens=ai_res.prompt_tokens,
            completion_tokens=ai_res.completion_tokens,
        )
        follow_ups = parsed.follow_up_questions
        conv.updated_at = utcnow()
        db.add(assistant_msg)
        db.commit()
        db.refresh(user_msg)
        db.refresh(assistant_msg)
    except (AIUnavailableError, AIQuotaExceededError, AIValidationError):
        # Save the user's question and propagate an honest error (never fabricate an AI answer)
        db.commit()
        raise

    return AskTurnResponse(
        user_message=_serialize_message(user_msg),
        assistant_message=_serialize_message(assistant_msg),
        follow_up_questions=follow_ups,
    )


@router.delete("/{conversation_id}", status_code=status.HTTP_200_OK)
def delete_conversation(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise NotFoundError("Conversation not found.")
    require_workspace_access(db, conv.workspace_id, user)
    db.delete(conv)
    db.commit()
    return {"status": "deleted", "conversation_id": str(conversation_id)}
