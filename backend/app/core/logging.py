"""Structured logging with request correlation IDs and secret redaction."""

import contextvars
import json
import logging
import re
import sys
from datetime import datetime, timezone

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

_SENSITIVE_PATTERN = re.compile(
    r"(?i)(authorization|cookie|set-cookie|password|secret|api[_-]?key|service[_-]?role[_-]?key|csrf[_-]?token)"
    r"\s*[:=]\s*['\"]?[^\s'\",;}]+",
)


def redact_sensitive(text: str) -> str:
    return _SENSITIVE_PATTERN.sub(r"\1=[REDACTED]", text)


class SafeFormatter(logging.Formatter):
    """JSON-friendly structured log formatter that strips accidental secret leaks."""

    def format(self, record: logging.LogRecord) -> str:
        msg = redact_sensitive(record.getMessage())
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_var.get("-"),
            "message": msg,
        }
        if record.exc_info:
            payload["exception"] = redact_sensitive(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(SafeFormatter())
    root.handlers.clear()
    root.addHandler(handler)
    # Silence noisy loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
