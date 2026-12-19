"""Shared isolated pytest fixtures (SQLite temp DB, in-memory storage, injectable fake Gemini)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings
from app.core.security import auth_rate_limiter
from app.database.base import Base
from app.database.session import build_engine, configure_database, dispose_engine
from app.main import create_app
from app.services.ai.client import AIGenerationResult, set_gemini_client_override
from app.services.storage.service import InMemoryStorageBackend, set_storage_backend_override


class FakeGeminiClient:
    """Deterministic test double for unit/integration tests (NEVER used in production)."""

    def __init__(self, handler=None, error: Exception | None = None) -> None:
        self.handler = handler
        self.error = error
        self.calls: list[dict] = []

    def generate_structured(self, *, system_instruction: str, prompt: str, response_schema):
        self.calls.append(
            {
                "system_instruction": system_instruction,
                "prompt": prompt,
                "response_schema": response_schema.__name__,
            }
        )
        if self.error is not None:
            raise self.error
        if self.handler is not None:
            parsed = self.handler(prompt=prompt, response_schema=response_schema)
            return AIGenerationResult(
                parsed=parsed,
                model="mock-gemini-test",
                prompt_tokens=120,
                completion_tokens=60,
                total_tokens=180,
            )
        raise RuntimeError("FakeGeminiClient has no handler or error configured.")


@pytest.fixture()
def test_env(tmp_path: Path):
    db_file = tmp_path / "test_yearlens.db"
    settings = Settings(
        app_env="test",
        app_name="YearLens AI Test",
        app_secret_key="test-secret-key-at-least-32-chars-long-0000",
        database_url=f"sqlite:///{db_file.as_posix()}",
        storage_backend="memory",
        supabase_storage_bucket="yearlens-test-private",
        gemini_api_key="",
        gemini_model="gemini-2.5-flash",
        session_cookie_name="yearlens_session",
        session_cookie_secure=False,
        login_rate_limit_max_attempts=20,
        login_rate_limit_window_seconds=300,
    )
    engine = build_engine(settings.resolved_database_url(), settings)
    Base.metadata.create_all(engine)
    configure_database(engine)

    storage = InMemoryStorageBackend(bucket=settings.supabase_storage_bucket)
    set_storage_backend_override(storage)
    set_gemini_client_override(None)
    auth_rate_limiter.reset()

    app = create_app(settings_override=settings)
    app.dependency_overrides[get_settings] = lambda: settings

    with TestClient(app) as client:
        yield client, settings, storage

    set_gemini_client_override(None)
    set_storage_backend_override(None)
    auth_rate_limiter.reset()
    dispose_engine()


def register_user(client: TestClient, email: str, password: str = "StrongPass123!", full_name: str = "Test User") -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(auth_data: dict) -> dict[str, str]:
    return {"X-CSRF-Token": auth_data["csrf_token"]}
