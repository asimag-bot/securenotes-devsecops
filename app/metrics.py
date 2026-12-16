"""Prometheus metrics.

Under gunicorn (PROMETHEUS_MULTIPROC_DIR set) each worker writes its numbers to files in that
directory, and the gunicorn *master* serves the merged result on an internal port (see
gunicorn.conf.py). The app port has no /metrics, and docker compose binds the metrics port to
127.0.0.1 only, so /metrics is not public.
Without PROMETHEUS_MULTIPROC_DIR (tests, `flask run`) metrics are collected in-process and not
exposed over HTTP at all.
"""

from __future__ import annotations

import os

from flask import Flask
from prometheus_client import CollectorRegistry, Counter
from prometheus_flask_exporter import PrometheusMetrics

LOGIN_FAILURES = Counter(
    "securenotes_login_failures_total", "Failed login attempts (wrong username or password)"
)
LOGIN_SUCCESSES = Counter("securenotes_login_successes_total", "Successful logins")
RATE_LIMIT_HITS = Counter(
    "securenotes_rate_limit_hits_total", "Requests rejected by the rate limiter", ["endpoint"]
)
AUTHZ_DENIALS = Counter("securenotes_authz_denials_total", "Attempts to access another user's note")
CSRF_FAILURES = Counter("securenotes_csrf_failures_total", "Requests rejected by CSRF protection")

# Pre-create the label values we know about, so these series exist (at 0) before the first hit:
# dashboards and alert rules then work from the start instead of showing "no data".
for _endpoint in ("auth.login", "auth.register"):
    RATE_LIMIT_HITS.labels(endpoint=_endpoint)

# Health checks and static files would only add noise to the request metrics.
EXCLUDED_PATHS = ["^/healthz$", "^/readyz$", "^/static/"]


def init_app(app: Flask) -> PrometheusMetrics:
    # group_by="endpoint" labels requests by Flask endpoint (e.g. "notes.view") instead of the
    # raw path (/notes/17): bounded label cardinality, and no IDs in metric labels.
    options = {"group_by": "endpoint", "excluded_paths": EXCLUDED_PATHS}
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        from prometheus_flask_exporter.multiprocess import GunicornPrometheusMetrics

        metrics = GunicornPrometheusMetrics(app, **options)
    else:
        metrics = PrometheusMetrics(app, path=None, registry=CollectorRegistry(), **options)
    metrics.info("securenotes_app_info", "SecureNotes application", version="1.0.0")
    app.extensions["metrics"] = metrics
    return metrics
