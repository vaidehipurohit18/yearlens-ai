"""Security utilities: Argon2id hashing, opaque sessions, CSRF, rate limiting, filename safety."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.exceptions import ValidationError

_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,  # 64 MiB — strong & Render-safe
    parallelism=1,
    hash_len=32,
    salt_len=16,
)

_COMMON_WEAK_PASSWORDS = frozenset(
    {
        "password123",
        "password1234",
        "1234567890",
        "qwerty12345",
        "letmein1234",
        "welcome1234",
        "yearlens123",
    }
)

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        return False


def needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def validate_password_strength(password: str) -> None:
    """Enforce baseline password policy before hashing."""
    if not password or len(password) < 10:
        raise ValidationError("Password must be at least 10 characters long.", code="WEAK_PASSWORD")
    if len(password) > 128:
        raise ValidationError("Password must not exceed 128 characters.", code="WEAK_PASSWORD")
    if password.lower() in _COMMON_WEAK_PASSWORDS:
        raise ValidationError("Please choose a less common password.", code="WEAK_PASSWORD")
    has_letter = any(ch.isalpha() for ch in password)
    has_digit_or_symbol = any(not ch.isalpha() and not ch.isspace() for ch in password)
    if not (has_letter and has_digit_or_symbol):
        raise ValidationError(
            "Password must include both letters and at least one number or symbol.",
            code="WEAK_PASSWORD",
        )


def generate_session_token() -> str:
    """Generate a high-entropy opaque session identifier."""
    return secrets.token_urlsafe(32)


def generate_csrf_token() -> str:
    """Generate a cryptographically random CSRF token bound to a session."""
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Store only SHA-256 hash of session tokens in the database."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    """Compare two secrets safely in constant time."""
    if not a or not b:
        return False
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sanitize_filename(filename: str) -> str:
    """Strip path traversal, null bytes, and unsafe characters from an uploaded filename."""
    cleaned = (filename or "upload").replace("\x00", "").replace("\\", "/")
    base = Path(cleaned).name.strip()
    if not base or base in {".", ".."}:
        base = "upload"
    stem = _SAFE_FILENAME_RE.sub("_", Path(base).stem).strip("._-") or "file"
    suffix = _SAFE_FILENAME_RE.sub("", Path(base).suffix.lower())
    stem = stem[:80]
    return f"{stem}{suffix}"


def strip_control_chars(text: str) -> str:
    """Remove non-printable control characters except tab, newline, and carriage return."""
    return "".join(ch for ch in text if ch in ("\n", "\r", "\t") or ord(ch) >= 32)


def ip_prefix(ip_address: str | None) -> str | None:
    """Store only a coarse IP prefix for audit metadata minimization."""
    if not ip_address:
        return None
    if ":" in ip_address:
        parts = ip_address.split(":")
        return ":".join(parts[:3]) + "::"
    parts = ip_address.split(".")
    if len(parts) == 4:
        return ".".join(parts[:3]) + ".0"
    return ip_address[:16]


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter (single-instance safe)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(self, key: str, max_attempts: int, window_seconds: int) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._events[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= max_attempts:
                retry_after = int(max(1, window_seconds - (now - q[0])))
                return False, retry_after
            q.append(now)
            return True, 0

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._events.clear()
            else:
                self._events.pop(key, None)


auth_rate_limiter = SlidingWindowRateLimiter()
