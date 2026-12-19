"""Workspace CRUD endpoints with strict membership and role enforcement."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.core.exceptions import AuthorizationError
from app.database.models import User, Workspace, WorkspaceMember
from app.database.repositories.common import list_user_workspaces
from app.database.session import get_db

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    default_year: int = Field(default=2025, ge=2000, le=2100)


class UpdateWorkspaceRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    default_year: int | None = Field(default=None, ge=2000, le=2100)


class WorkspaceResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    owner_user_id: uuid.UUID
    default_year: int
    role: str
    is_demo: bool
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime


def _serialize(ws: Workspace, role: str) -> WorkspaceResponse:
    return WorkspaceResponse(
        id=ws.id,
        name=ws.name,
        description=ws.description,
        owner_user_id=ws.owner_user_id,
        default_year=ws.default_year,
        role=role,
        is_demo=ws.is_demo,
        is_synthetic=ws.is_synthetic,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
    )


@router.get("", response_model=list[WorkspaceResponse])
def list_workspaces(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WorkspaceResponse]:
    return [_serialize(ws, role) for ws, role in list_user_workspaces(db, user.id)]


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: CreateWorkspaceRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceResponse:
    ws = Workspace(
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
        owner_user_id=user.id,
        default_year=payload.default_year,
        is_demo=False,
        is_synthetic=False,
    )
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(ws)
    return _serialize(ws, "owner")


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceResponse:
    ws, membership = require_workspace_access(db, workspace_id, user)
    return _serialize(ws, membership.role)


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    workspace_id: uuid.UUID,
    payload: UpdateWorkspaceRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceResponse:
    ws, membership = require_workspace_access(
        db, workspace_id, user, allowed_roles={"owner", "admin"}
    )
    if payload.name is not None:
        ws.name = payload.name.strip()
    if payload.description is not None:
        ws.description = payload.description.strip() or None
    if payload.default_year is not None:
        ws.default_year = payload.default_year
    db.commit()
    db.refresh(ws)
    return _serialize(ws, membership.role)


@router.delete("/{workspace_id}", status_code=status.HTTP_200_OK)
def delete_workspace(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    ws, _ = require_workspace_access(db, workspace_id, user, allowed_roles={"owner"})
    if ws.is_demo:
        raise AuthorizationError("Demo workspaces cannot be deleted directly; use demo reset instead.")
    db.delete(ws)
    db.commit()
    return {"status": "deleted", "workspace_id": str(workspace_id)}
