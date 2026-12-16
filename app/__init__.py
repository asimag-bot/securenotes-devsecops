"""SecureNotes application factory.

The web modules are imported inside create_app(), so importing a small helper such as
`python -m app.initdb` (the one-shot `db-init` service in docker compose) does not load the
whole web application, its rate limiter or its Prometheus metrics.
"""

from __future__ import annotations

import logging
import secrets
import time
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from flask import Flask

log = logging.getLogger("securenotes.request")


def create_app(overrides: dict[str, Any] | None = None, env: dict[str, str] | None = None) -> Flask:
    from flask import Flask, g, request
    from werkzeug.middleware.proxy_fix import ProxyFix

    from app import auth, db, errors, health, metrics, notes, security
    from app.config import load_config
    from app.extensions import csrf, limiter
    from app.logging_setup import configure_logging, request_context

    app = Flask(__name__)
    app.config.update(load_config(env))
    if overrides:
        app.config.update(overrides)

    configure_logging(app.config["LOG_LEVEL"])

    if app.config["TRUSTED_PROXY_COUNT"] > 0:
        n = app.config["TRUSTED_PROXY_COUNT"]
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=n, x_proto=n, x_host=0, x_port=0, x_prefix=0)

    db.init_app(app)
    security.init_app(app)

    # Registered BEFORE the CSRF and rate-limit hooks, so that even requests those reject are
    # logged with a request id and the user id.
    @app.before_request
    def _start_request() -> None:
        g.request_id = secrets.token_hex(8)
        g.start = time.perf_counter()
        auth.load_logged_in_user()

    csrf.init_app(app)
    limiter.init_app(app)  # reads RATELIMIT_DEFAULT / RATELIMIT_STORAGE_URI from app.config
    errors.init_app(app)
    metrics.init_app(app)

    app.register_blueprint(health.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(notes.bp)

    @app.after_request
    def _log_request(response: Any) -> Any:
        response.headers["X-Request-ID"] = g.get("request_id", "")
        if request.endpoint not in ("health.healthz", "health.readyz", "static"):
            duration_ms = round((time.perf_counter() - g.get("start", time.perf_counter())) * 1000)
            log.info(
                "request",
                extra={**request_context(), "status": response.status_code, "ms": duration_ms},
            )
        return response

    return app
