"""Health endpoints.

/healthz (liveness): the process is up. The image's HEALTHCHECK (`python -m app.healthcheck`)
calls it, so Docker and `docker compose up --wait` see whether the app container is healthy.
It deliberately does NOT touch the database, so a database outage does not mark a healthy app
container as unhealthy (or, in the planned Kubernetes deployment, restart healthy pods).
/readyz (readiness): the app can serve traffic, i.e. the database answers.
"""

from __future__ import annotations

import logging
from typing import Any

from flask import Blueprint, current_app

from app.db import ping
from app.extensions import limiter

bp = Blueprint("health", __name__)
log = logging.getLogger(__name__)


@bp.route("/healthz")
@limiter.exempt
def healthz() -> Any:
    return {"status": "ok"}


@bp.route("/readyz")
@limiter.exempt
def readyz() -> Any:
    try:
        ping(current_app.extensions["db_engine"])
    except Exception as exc:
        # Details go to the log; the response reveals nothing about the database.
        log.warning("readiness check failed: %s", type(exc).__name__)
        return {"status": "unavailable"}, 503
    return {"status": "ready"}
