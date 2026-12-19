"""Secure deployment-time evaluator account bootstrap script.

Usage:
    cd backend
    python -m scripts.bootstrap_evaluator

Reads DEMO_EVALUATOR_EMAIL and DEMO_BOOTSTRAP_PASSWORD from environment.
If DEMO_BOOTSTRAP_PASSWORD is not set, generates a strong random password and prints it ONCE
to stdout for secure handoff to the competition evaluator. Never hardcodes a password.
"""

from __future__ import annotations

import secrets
import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password, validate_password_strength
from app.database.models import User, Workspace, WorkspaceMember
from app.database.session import get_session_factory
from app.services.demo.service import seed_demo_workspace


def bootstrap_evaluator(*, email: str | None = None, password: str | None = None, seed: bool = True) -> dict:
    settings = get_settings()
    eval_email = (email or settings.demo_evaluator_email).strip().lower()
    raw_password = (password or settings.demo_bootstrap_password.get_secret_value()).strip()
    generated = False

    if not raw_password:
        raw_password = secrets.token_urlsafe(18) + "!9"
        generated = True

    validate_password_strength(raw_password)

    factory = get_session_factory()
    db = factory()
    try:
        user = db.execute(select(User).where(User.email == eval_email)).scalar_one_or_none()
        created = False
        if user is None:
            user = User(
                email=eval_email,
                password_hash=hash_password(raw_password),
                full_name="Competition Evaluator",
                is_active=True,
                is_demo_user=True,
            )
            db.add(user)
            db.flush()

            personal_ws = Workspace(
                name="Evaluator Personal Workspace",
                description="Blank workspace for custom upload testing.",
                owner_user_id=user.id,
                default_year=2025,
                is_demo=False,
                is_synthetic=False,
            )
            db.add(personal_ws)
            db.flush()
            db.add(WorkspaceMember(workspace_id=personal_ws.id, user_id=user.id, role="owner"))
            db.commit()
            db.refresh(user)
            created = True
        else:
            # Never silently overwrite an existing password unless explicitly supplied via env
            if not generated and password is not None:
                user.password_hash = hash_password(raw_password)
                db.commit()

        seed_result = None
        if seed:
            seed_result = seed_demo_workspace(db, user, settings=settings)

        return {
            "email": eval_email,
            "created": created,
            "password_generated": generated,
            "password_once": raw_password if (created or not generated) else None,
            "demo_seeded": bool(seed_result),
            "demo_workspace_id": seed_result["workspace_id"] if seed_result else None,
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = bootstrap_evaluator(seed=True)
    print(f"Evaluator account: {result['email']} (created={result['created']})")
    if result["password_generated"] and result["password_once"]:
        print(f"Generated one-time password (store securely, not saved anywhere): {result['password_once']}")
    elif result["created"]:
        print("Password initialized from DEMO_BOOTSTRAP_PASSWORD environment variable.")
    else:
        print("Existing evaluator account preserved; demo workspace verified idempotently.")
    if result["demo_workspace_id"]:
        print(f"Demo workspace ID: {result['demo_workspace_id']}")
    sys.exit(0)
