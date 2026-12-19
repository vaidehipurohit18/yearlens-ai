"""Authentication endpoints: register, login, logout, current session."""

from __future__ import annotations

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError, ConflictError, RateLimitError
from app.core.security import (
    auth_rate_limiter,
    generate_csrf_token,
    generate_session_token,
    hash_password,
    hash_token,
    ip_prefix,
    needs_rehash,
    validate_password_strength,
    verify_password,
)
from app.database.base import utcnow
from app.database.models import User, UserSession, Workspace, WorkspaceMember
from app.database.repositories.common import list_user_workspaces
from app.database.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    full_name: str = Field(default="", max_length=160)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserSummary(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_demo_user: bool


class WorkspaceBrief(BaseModel):
    id: uuid.UUID
    name: str
    default_year: int
    role: str
    is_demo: bool
    is_synthetic: bool


class AuthResponse(BaseModel):
    user: UserSummary
    csrf_token: str
    workspaces: list[WorkspaceBrief]
    default_workspace_id: uuid.UUID | None = None


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _set_session_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.session_cookie_samesite,
        max_age=settings.session_expire_minutes * 60,
        path="/",
    )


def _clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.session_cookie_samesite,
        path="/",
    )


def _create_session(
    db: Session,
    user: User,
    request: Request,
    settings: Settings,
) -> tuple[str, UserSession]:
    raw_token = generate_session_token()
    csrf = generate_csrf_token()
    now = utcnow()
    session_obj = UserSession(
        token_hash=hash_token(raw_token),
        csrf_token=csrf,
        user_id=user.id,
        expires_at=now + timedelta(minutes=settings.session_expire_minutes),
        ip_prefix=ip_prefix(_client_ip(request)),
        user_agent=(request.headers.get("User-Agent") or "")[:255] or None,
        created_at=now,
        last_seen_at=now,
    )
    db.add(session_obj)
    return raw_token, session_obj


def _build_auth_response(db: Session, user: User, csrf_token: str) -> AuthResponse:
    ws_rows = list_user_workspaces(db, user.id)
    briefs = [
        WorkspaceBrief(
            id=ws.id,
            name=ws.name,
            default_year=ws.default_year,
            role=role,
            is_demo=ws.is_demo,
            is_synthetic=ws.is_synthetic,
        )
        for ws, role in ws_rows
    ]
    return AuthResponse(
        user=UserSummary(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            is_demo_user=user.is_demo_user,
        ),
        csrf_token=csrf_token,
        workspaces=briefs,
        default_workspace_id=briefs[0].id if briefs else None,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    client = _client_ip(request)
    allowed, retry = auth_rate_limiter.check_and_record(
        f"register:{client}",
        settings.login_rate_limit_max_attempts,
        settings.login_rate_limit_window_seconds,
    )
    if not allowed:
        raise RateLimitError(retry_after=retry)

    email = payload.email.strip().lower()
    validate_password_strength(payload.password)

    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("An account with this email could not be registered.", code="EMAIL_EXISTS")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        is_active=True,
        is_demo_user=False,
    )
    db.add(user)
    db.flush()

    workspace = Workspace(
        name="My YearLens Workspace",
        description="Personal year-in-review workspace",
        owner_user_id=user.id,
        default_year=utcnow().year - 1,
        is_demo=False,
        is_synthetic=False,
    )
    db.add(workspace)
    db.flush()

    db.add(WorkspaceMember(workspace_id=workspace.id, user_id=user.id, role="owner"))
    raw_token, session_obj = _create_session(db, user, request, settings)
    db.commit()

    _set_session_cookie(response, raw_token, settings)
    return _build_auth_response(db, user, session_obj.csrf_token)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    email = payload.email.strip().lower()
    client = _client_ip(request)

    for key in (f"login:ip:{client}", f"login:email:{email}"):
        allowed, retry = auth_rate_limiter.check_and_record(
            key,
            settings.login_rate_limit_max_attempts,
            settings.login_rate_limit_window_seconds,
        )
        if not allowed:
            raise RateLimitError(retry_after=retry)

    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        # Generic failure message to prevent account enumeration
        raise AuthenticationError("Invalid email or password.", code="INVALID_CREDENTIALS")

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)

    raw_token, session_obj = _create_session(db, user, request, settings)
    db.commit()

    _set_session_cookie(response, raw_token, settings)
    return _build_auth_response(db, user, session_obj.csrf_token)


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    response: Response,
    auth: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    auth.session.revoked_at = utcnow()
    db.commit()
    _clear_session_cookie(response, settings)
    return {"status": "logged_out"}


@router.get("/me", response_model=AuthResponse)
def me(
    auth: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
) -> AuthResponse:
    return _build_auth_response(db, auth.user, auth.session.csrf_token)
