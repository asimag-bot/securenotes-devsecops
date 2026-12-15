"""Structured JSON logging and security-event helper.

One JSON object per line on stdout (Kubernetes collects stdout). json.dumps escapes newlines
and quotes, so user input cannot forge extra log lines (log injection, OWASP A09).
Never pass passwords, tokens, cookies or note contents to these functions.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from flask import g, has_request_context, request

SECURITY_LOGGER = "securenotes.security"
# Attributes every LogRecord has; anything else was passed via `extra=` and is emitted.
_STANDARD_ATTRS = set(logging.makeLogRecord({}).__dict__) | {"message", "asctime", "taskName"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _STANDARD_ATTRS and not key.startswith("_"):
                entry[key] = value
        if record.exc_info:
            # Stack traces go to the log only, never to the HTTP response.
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)


def request_context() -> dict[str, Any]:
    if not has_request_context():
        return {}
    user = g.get("user")
    return {
        "request_id": g.get("request_id"),
        "ip": request.remote_addr,
        "method": request.method,
        "path": request.path,
        "user_id": user.id if user is not None else None,
    }


def security_event(event: str, level: int = logging.INFO, **fields: Any) -> None:
    """Log a security-relevant event (login success/failure, denials, rate limits...)."""
    data = {"event": event, **request_context(), **fields}
    logging.getLogger(SECURITY_LOGGER).log(level, event, extra=data)
