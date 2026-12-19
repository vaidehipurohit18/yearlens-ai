"""Environment-driven application configuration with strict validation."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Centralized configuration loaded from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core app
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_name: str = "YearLens AI"
    app_secret_key: SecretStr = Field(default=SecretStr("dev-only-insecure-change-me-in-production-0000"))

    # Database
    database_url: SecretStr = Field(default=SecretStr(""))
    db_pool_size: int = 3
    db_max_overflow: int = 2
    db_pool_timeout_seconds: int = 30

    # Supabase private storage (server-side only)
    supabase_url: str = ""
    supabase_service_role_key: SecretStr = Field(default=SecretStr(""))
    supabase_storage_bucket: str = "yearlens-private"
    signed_url_expires_seconds: int = 300

    # Google Gemini API (official google-genai SDK)
    gemini_api_key: SecretStr = Field(default=SecretStr(""))
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_seconds: int = 45
    gemini_max_retries: int = 2
    gemini_max_prompt_chars: int = 60000

    # Session & cookies
    session_cookie_name: str = "yearlens_session"
    session_expire_minutes: int = 10080  # 7 days
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    session_cookie_secure: bool | None = None

    # CORS
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Upload & rate limits
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB
    login_rate_limit_max_attempts: int = 10
    login_rate_limit_window_seconds: int = 300

    # Demo / evaluator bootstrap (no hardcoded password)
    demo_evaluator_email: str = "evaluator@yearlens.app"
    demo_bootstrap_password: SecretStr = Field(default=SecretStr(""))

    # Optional future React production build directory for same-origin serving
    frontend_dist_dir: str = ""

    # Storage backend selector (used in test suites)
    storage_backend: Literal["supabase", "memory"] = "supabase"

    @field_validator("supabase_url")
    @classmethod
    def strip_trailing_slash(cls, v: str) -> str:
        return v.strip().rstrip("/")

    @field_validator("gemini_model")
    @classmethod
    def clean_model_name(cls, v: str) -> str:
        return v.strip()

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_test(self) -> bool:
        return self.app_env == "test"

    @property
    def cookie_secure(self) -> bool:
        if self.session_cookie_secure is not None:
            return self.session_cookie_secure
        return self.is_production

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [item.strip() for item in self.allowed_origins.split(",") if item.strip()]
        return origins

    @property
    def is_database_configured(self) -> bool:
        return bool(self.database_url.get_secret_value().strip())

    @property
    def is_supabase_storage_configured(self) -> bool:
        return bool(
            self.supabase_url.strip()
            and self.supabase_service_role_key.get_secret_value().strip()
            and self.supabase_storage_bucket.strip()
        )

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.get_secret_value().strip() and self.gemini_model.strip())

    def resolved_frontend_dist_dir(self) -> Path | None:
        """Resolve explicit FRONTEND_DIST_DIR or auto-detect repo-root frontend/dist for single-service deploys."""
        explicit = self.frontend_dist_dir.strip()
        if explicit:
            p = Path(explicit)
            if not p.is_absolute():
                # Check relative to backend/ first, then repo root
                cand_backend = (BACKEND_ROOT / p).resolve()
                cand_root = (PROJECT_ROOT / p).resolve()
                if cand_backend.is_dir() and (cand_backend / "index.html").is_file():
                    return cand_backend
                if cand_root.is_dir() and (cand_root / "index.html").is_file():
                    return cand_root
            elif p.is_dir() and (p / "index.html").is_file():
                return p.resolve()
            return None
        default_dist = (PROJECT_ROOT / "frontend" / "dist").resolve()
        if default_dist.is_dir() and (default_dist / "index.html").is_file():
            return default_dist
        return None

    def resolved_database_url(self) -> str:
        raw = self.database_url.get_secret_value().strip()
        if not raw:
            if self.is_production:
                raise RuntimeError("DATABASE_URL must be configured in production.")
            # Safe local dev fallback so the app can still start for OpenAPI inspection if needed
            return f"sqlite:///{(BACKEND_ROOT / 'yearlens_dev.db').as_posix()}"
        # Normalize Heroku/Supabase postgres:// URLs for SQLAlchemy + psycopg3
        if raw.startswith("postgres://"):
            raw = "postgresql+psycopg://" + raw[len("postgres://") :]
        elif raw.startswith("postgresql://") and "+psycopg" not in raw:
            raw = "postgresql+psycopg://" + raw[len("postgresql://") :]
        return raw

    def validate_production_secrets(self) -> list[str]:
        """Return list of startup validation issues without leaking secret values."""
        issues: list[str] = []
        if self.is_production:
            secret = self.app_secret_key.get_secret_value()
            if len(secret) < 32 or "dev-only-insecure" in secret:
                issues.append("APP_SECRET_KEY must be a strong random value (>=32 chars) in production.")
            if not self.is_database_configured:
                issues.append("DATABASE_URL is required in production.")
            if self.storage_backend == "supabase" and not self.is_supabase_storage_configured:
                issues.append("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required in production.")
        return issues


@lru_cache
def get_settings() -> Settings:
    return Settings()
