"""Gunicorn configuration (production WSGI server).

Metrics: every worker writes its Prometheus numbers into PROMETHEUS_MULTIPROC_DIR (/run/metrics,
an in-memory tmpfs in docker compose). The gunicorn *master* serves the merged metrics on
METRICS_PORT, a separate internal port (the app port has no /metrics) that docker compose binds
to 127.0.0.1 only. In the planned Kubernetes deployment (future work) the ingress would route
only the app port and a NetworkPolicy would let only Prometheus reach the metrics port.
"""

import logging
import os
from pathlib import Path

APP_PORT = int(os.environ.get("PORT", "8080"))
METRICS_PORT = int(os.environ.get("METRICS_PORT", "9200"))
MULTIPROC_DIR = os.environ.get("PROMETHEUS_MULTIPROC_DIR", "")

wsgi_app = "app:create_app()"
bind = [f"0.0.0.0:{APP_PORT}"]
# One worker process with threads: the rate limiter keeps its counters in process memory, so a
# single worker makes the login limit exact per container (with 2 workers an attacker gets 2x
# the attempts). Scale out with more containers, not more workers. See docs/accepted-risks.md.
workers = int(os.environ.get("GUNICORN_WORKERS", "1"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "8"))
timeout = 30
graceful_timeout = 20
keepalive = 5
# Recycle workers now and then (bounds memory growth); jitter avoids all restarting at once.
max_requests = 2000
max_requests_jitter = 200
# Heartbeat files in /tmp (an in-memory tmpfs in docker compose; the root filesystem is read-only).
worker_tmp_dir = "/tmp"  # noqa: S108

# HTTP request hardening (gunicorn's defaults, written out so they are visible and reviewed).
limit_request_line = 4094
limit_request_fields = 50
limit_request_field_size = 8190

# Gunicorn >= 25.1 opens a control socket by default (runtime worker management via
# `gunicornc`). Not needed in a container: disabled to reduce attack surface.
control_socket_disable = True

# Logs: the app writes one JSON line per request itself, so gunicorn's access log is off.
accesslog = None
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info").lower()
logconfig_dict = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "app.logging_setup.JsonFormatter"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            "stream": "ext://sys.stdout",
        }
    },
    "loggers": {
        "gunicorn.error": {"handlers": ["console"], "level": loglevel.upper(), "propagate": False}
    },
}


def on_starting(server):
    """Master start: wipe metric files left by a previous run (if the directory was kept)."""
    if MULTIPROC_DIR:
        for f in Path(MULTIPROC_DIR).glob("*.db"):
            f.unlink()


def when_ready(server):
    """Master ready: start the internal metrics HTTP server."""
    if not MULTIPROC_DIR:
        logging.getLogger("gunicorn.error").warning(
            "PROMETHEUS_MULTIPROC_DIR not set: metrics endpoint disabled"
        )
        return
    from prometheus_flask_exporter.multiprocess import GunicornPrometheusMetrics

    GunicornPrometheusMetrics.start_http_server_when_ready(METRICS_PORT)
    server.log.info("metrics server listening on :%s", METRICS_PORT)


def child_exit(server, worker):
    """A worker died: merge its live gauges out, so totals stay correct."""
    if MULTIPROC_DIR:
        from prometheus_flask_exporter.multiprocess import GunicornPrometheusMetrics

        GunicornPrometheusMetrics.mark_process_dead_on_child_exit(worker.pid)
