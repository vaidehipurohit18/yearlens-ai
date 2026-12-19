"""Structured application exceptions mapped to standard JSON error envelopes."""

from typing import Any


class AppError(Exception):
    """Base domain/API exception with safe client-facing error fields."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "APP_ERROR",
        status_code: int = 400,
        details: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        self.headers = headers or {}


class AuthenticationError(AppError):
    def __init__(self, message: str = "Authentication required.", code: str = "UNAUTHORIZED") -> None:
        super().__init__(message, code=code, status_code=401)


class AuthorizationError(AppError):
    def __init__(self, message: str = "You do not have permission to perform this action.") -> None:
        super().__init__(message, code="FORBIDDEN", status_code=403)


class NotFoundError(AppError):
    def __init__(self, message: str = "The requested resource could not be found.") -> None:
        super().__init__(message, code="RESOURCE_NOT_FOUND", status_code=404)


class ConflictError(AppError):
    def __init__(self, message: str, *, code: str = "CONFLICT", details: Any = None) -> None:
        super().__init__(message, code=code, status_code=409, details=details)


class ValidationError(AppError):
    def __init__(self, message: str, *, code: str = "VALIDATION_ERROR", details: Any = None) -> None:
        super().__init__(message, code=code, status_code=422, details=details)


class RateLimitError(AppError):
    def __init__(self, message: str = "Too many requests. Please try again later.", retry_after: int = 60) -> None:
        super().__init__(
            message,
            code="RATE_LIMITED",
            status_code=429,
            headers={"Retry-After": str(max(1, retry_after))},
        )


class StorageError(AppError):
    def __init__(self, message: str = "Private file storage operation failed.", status_code: int = 502) -> None:
        super().__init__(message, code="STORAGE_ERROR", status_code=status_code)


class AIUnavailableError(AppError):
    def __init__(
        self,
        message: str = "AI interpretation is currently unavailable.",
        *,
        code: str = "AI_UNAVAILABLE",
        status_code: int = 503,
        details: Any = None,
    ) -> None:
        super().__init__(message, code=code, status_code=status_code, details=details)


class AIQuotaExceededError(AIUnavailableError):
    def __init__(self, message: str = "AI provider quota or rate limit exceeded. Please try again later.") -> None:
        super().__init__(message, code="AI_QUOTA_EXCEEDED", status_code=429)


class AIValidationError(AppError):
    def __init__(self, message: str = "AI response failed structured validation.", details: Any = None) -> None:
        super().__init__(message, code="AI_RESPONSE_INVALID", status_code=502, details=details)
