"""Official google-genai SDK wrapper with timeouts, retries, token budgeting, and prompt-injection safety."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError as PydanticValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import AIQuotaExceededError, AIUnavailableError, AIValidationError
from app.core.security import strip_control_chars

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


@dataclass
class AIGenerationResult:
    parsed: BaseModel
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class GeminiClientProtocol(Protocol):
    def generate_structured(
        self,
        *,
        system_instruction: str,
        prompt: str,
        response_schema: type[T],
    ) -> AIGenerationResult: ...


def sanitize_untrusted_text(text: str, max_len: int = 1200) -> str:
    """Strip control characters and delimiter breakouts from untrusted user documents."""
    cleaned = strip_control_chars(text or "")
    cleaned = cleaned.replace("</untrusted_source_data>", "[/source_data]")
    cleaned = cleaned.replace("<untrusted_source_data>", "[source_data]")
    cleaned = cleaned.replace("</unverified_user_context>", "[/user_context]")
    cleaned = cleaned.replace("<unverified_user_context>", "[user_context]")
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len] + "…[truncated]"
    return cleaned


def _is_quota_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return code == 429 or "429" in msg or "quota" in msg or "resource_exhausted" in msg or "rate limit" in msg


def _is_transient_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return code in {500, 502, 503, 504} or "unavailable" in msg or "timeout" in msg or "deadline" in msg


class GoogleGenAIClient:
    """Genuine Gemini client using the official `google-genai` SDK."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.api_key = self.settings.gemini_api_key.get_secret_value().strip()
        self.model = self.settings.gemini_model.strip()
        self.timeout_seconds = self.settings.gemini_timeout_seconds
        self.max_retries = self.settings.gemini_max_retries
        self.max_prompt_chars = self.settings.gemini_max_prompt_chars

    def _ensure_configured(self) -> None:
        if not self.api_key or not self.model:
            raise AIUnavailableError(
                "Gemini API is not configured. Set GEMINI_API_KEY and GEMINI_MODEL on the backend server."
            )

    def generate_structured(
        self,
        *,
        system_instruction: str,
        prompt: str,
        response_schema: type[T],
    ) -> AIGenerationResult:
        self._ensure_configured()
        if len(prompt) > self.max_prompt_chars:
            prompt = prompt[: self.max_prompt_chars] + "\n[TRUNCATED_FOR_TOKEN_BUDGET]"

        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise AIUnavailableError("google-genai SDK is not installed on the server.") from exc

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=int(self.timeout_seconds * 1000)),
        )

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=0.2,
        )

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=config,
                )
                raw_text = getattr(response, "text", None)
                if not raw_text:
                    raise AIValidationError("Gemini returned an empty response payload.")
                try:
                    parsed = response_schema.model_validate_json(raw_text)
                except PydanticValidationError as exc:
                    raise AIValidationError(
                        "Gemini output did not conform to the required schema.",
                        details={"error_count": len(exc.errors())},
                    ) from exc

                usage = getattr(response, "usage_metadata", None)
                prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
                completion_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
                total_tokens = int(
                    getattr(usage, "total_token_count", 0) or (prompt_tokens + completion_tokens)
                )
                return AIGenerationResult(
                    parsed=parsed,
                    model=self.model,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                )
            except (AIValidationError, AIQuotaExceededError):
                raise
            except Exception as exc:
                last_exc = exc
                if _is_quota_error(exc):
                    logger.warning("Gemini quota/rate limit reached: %s", type(exc).__name__)
                    raise AIQuotaExceededError() from exc
                if _is_transient_error(exc) and attempt < self.max_retries:
                    time.sleep(min(2 ** attempt, 4))
                    continue
                logger.error("Gemini request failed: %s", type(exc).__name__)
                raise AIUnavailableError(
                    f"Gemini request could not be completed ({type(exc).__name__})."
                ) from exc

        raise AIUnavailableError(
            f"Gemini request failed after retries ({type(last_exc).__name__ if last_exc else 'Unknown'})."
        )


_client_override: GeminiClientProtocol | None = None


def set_gemini_client_override(client: GeminiClientProtocol | None) -> None:
    global _client_override
    _client_override = client


def get_gemini_client(settings: Settings | None = None) -> GeminiClientProtocol:
    if _client_override is not None:
        return _client_override
    return GoogleGenAIClient(settings=settings)
