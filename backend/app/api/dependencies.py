"""FastAPI dependencies for authentication, CSRF verification, and workspace ownership."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError, AuthorizationError, NotFoundError
from app.core.security import constant_time_equals, hash_token
from app.database.models import User, UserSession, Workspace, WorkspaceMember
from app.database.repositories.common import get_workspace_membership
from app.database.session import get_db
from app.database.base import utcnow

STATE_CHANGING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


@dataclass(frozen=True)
class AuthContext:
    user: User
    session: UserSession


def _ensure_utc(dt):
    if dt is not None and dt.tzinfo is None:
        from datetime import timezone
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_auth_context(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthContext:
    """Resolve and validate the server-side session from the HttpOnly cookie."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        raise AuthenticationError("Authentication required.")

    token_digest = hash_token(raw_token)
    stmt = (
        select(UserSession, User)
        .join(User, User.id == UserSession.user_id)
        .where(UserSession.token_hash == token_digest)
    )
    row = db.execute(stmt).first()
    if row is None:
        raise AuthenticationError("Session is invalid or expired.")

    session_obj, user = row
    now = utcnow()
    expires_at = _ensure_utc(session_obj.expires_at)

    if session_obj.revoked_at is not None or (expires_at is not None and expires_at <= now):
        raise AuthenticationError("Session is invalid or expired.")
    if not user.is_active:
        raise AuthenticationError("Account is inactive.")

    # Enforce CSRF token on all state-changing cookie-authenticated requests
    if request.method.upper() in STATE_CHANGING_METHODS:
        csrf_header = request.headers.get("X-CSRF-Token", "")
        if not constant_time_equals(csrf_header, session_obj.csrf_token):
            raise AuthorizationError("Invalid or missing CSRF token.")

    # Update last_seen_at softly without failing request on minor race
    if (now - _ensure_utc(session_obj.last_seen_at)).total_seconds() > 60:
        session_obj.last_seen_at = now
        db.commit()

    return AuthContext(user=user, session=session_obj)


def get_current_user(auth: AuthContext = Depends(get_auth_context)) -> User:
    return auth.user


def require_workspace_access(
    db: Session,
    workspace_id: uuid.UUID,
    user: User,
    *,
    allowed_roles: set[str] | None = None,
) -> tuple[Workspace, WorkspaceMember]:
    """Verify workspace exists and authenticated user holds a permitted membership role."""
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise NotFoundError("Workspace not found.")
    membership = get_workspace_membership(db, workspace_id, user.id)
    if membership is None:
        # Return 404 to prevent workspace UUID enumeration
        raise NotFoundError("Workspace not found.")
    if allowed_roles is not None and membership.role not in allowed_roles:
        raise AuthorizationError("Insufficient workspace permissions.")
    return workspace, membership
