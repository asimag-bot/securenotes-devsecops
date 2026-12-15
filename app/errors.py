"""Custom error pages: friendly messages, no stack traces, security events where relevant."""

from __future__ import annotations

import logging
from typing import Any

from flask import Flask, render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from app.logging_setup import security_event
from app.metrics import CSRF_FAILURES, RATE_LIMIT_HITS

log = logging.getLogger(__name__)

MESSAGES = {
    400: "The request could not be understood.",
    403: "You are not allowed to do that.",
    404: "We could not find that page.",
    405: "That method is not allowed here.",
    413: "The request is too large.",
    429: "Too many requests. Please wait a moment and try again.",
    500: "Something went wrong on our side.",
}


def _page(code: int) -> tuple[str, int]:
    message = MESSAGES.get(code, "Something went wrong.")
    return render_template("error.html", code=code, message=message), code


def init_app(app: Flask) -> None:
    @app.errorhandler(CSRFError)
    def _csrf_error(exc: CSRFError) -> Any:
        CSRF_FAILURES.inc()
        security_event("csrf_rejected", logging.WARNING, reason=exc.description)
        return _page(400)

    @app.errorhandler(429)
    def _rate_limited(exc: HTTPException) -> Any:
        RATE_LIMIT_HITS.labels(endpoint=request.endpoint or "unknown").inc()
        security_event("rate_limit_exceeded", logging.WARNING, limit=str(exc.description))
        # Flask-Limiter adds Retry-After / X-RateLimit-* headers in its after_request hook.
        return _page(429)

    @app.errorhandler(HTTPException)
    def _http_error(exc: HTTPException) -> Any:
        return _page(exc.code or 500)

    @app.errorhandler(Exception)
    def _unhandled(exc: Exception) -> Any:
        # Full traceback to the JSON log, a generic page to the user.
        log.error("unhandled exception", exc_info=exc)
        return _page(500)
