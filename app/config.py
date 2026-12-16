"""Configuration loaded only from environment variables (12-factor).

Secure defaults: APP_ENV defaults to "production", which requires SECRET_KEY, forces debug off
and marks the session cookie Secure. Development and testing must be chosen explicitly.
"""

from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path
from typing import Any

from sqlalchemy.engine import URL, make_url

VALID_ENVS = ("production", "development", "testing")
MIN_SECRET_KEY_LENGTH = 32
TRUTHY = {"1", "true", "yes", "on"}


class ConfigError(RuntimeError):
    """Raised when the app is started with an unsafe or incomplete configuration."""


def _bool(env: dict[str, str], name: str, default: bool) -> bool:
    value = env.get(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in TRUTHY


def _int(env: dict[str, str], name: str, default: int) -> int:
    value = env.get(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer") from exc


def secret(env: dict[str, str], name: str) -> str:
    """Read a secret from the file named by NAME_FILE (preferred) or from NAME.

    Files are how Docker and Kubernetes mount secrets; unlike environment variables they do not
    show up in `docker inspect`, /proc/<pid>/environ or crash reports.
    """
    path = env.get(f"{name}_FILE")
    if path:
        try:
            return Path(path).read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise ConfigError(f"Cannot read {name}_FILE") from exc
    return env.get(name, "")


def database_url(env: dict[str, str]) -> URL:
    """Build the database URL.

    Preferred: separate DB_* variables, so the password never has to be URL-encoded into a
    connection string (and can come straight from a Kubernetes Secret). DATABASE_URL is
    accepted for local development and tests.
    """
    if env.get("DB_HOST"):
        password = secret(env, "DB_PASSWORD")
        if not password:
            raise ConfigError("DB_PASSWORD (or DB_PASSWORD_FILE) is required when DB_HOST is set")
        return URL.create(
            "postgresql+psycopg",
            username=env.get("DB_USER", "securenotes"),
            password=password,
            host=env["DB_HOST"],
            port=_int(env, "DB_PORT", 5432),
            database=env.get("DB_NAME", "securenotes"),
        )
    if env.get("DATABASE_URL"):
        return make_url(env["DATABASE_URL"])
    raise ConfigError("Set DB_HOST/DB_USER/DB_PASSWORD/DB_NAME or DATABASE_URL")


def load_config(env: dict[str, str] | None = None) -> dict[str, Any]:
    """Return a Flask config mapping built from environment variables."""
    env = dict(os.environ if env is None else env)
    app_env = env.get("APP_ENV", "production").strip().lower()
    if app_env not in VALID_ENVS:
        raise ConfigError(f"APP_ENV must be one of {', '.join(VALID_ENVS)}")
    production = app_env == "production"

    # Debug mode is never allowed in production, whatever FLASK_DEBUG says.
    if production and _bool(env, "FLASK_DEBUG", False):
        raise ConfigError("Debug mode must not be enabled in production")

    secret_key = secret(env, "SECRET_KEY")
    if production and len(secret_key) < MIN_SECRET_KEY_LENGTH:
        raise ConfigError(
            f"SECRET_KEY is required in production (at least {MIN_SECRET_KEY_LENGTH} characters)"
        )
    if not secret_key:
        # Development/testing only: a random per-process key (sessions reset on restart).
        secret_key = secrets.token_urlsafe(48)

    cookie_secure = _bool(env, "SESSION_COOKIE_SECURE", production)

    return {
        "APP_ENV": app_env,
        "DEBUG": False if production else _bool(env, "FLASK_DEBUG", False),
        "TESTING": app_env == "testing",
        "SECRET_KEY": secret_key,
        "SQLALCHEMY_URL": database_url(env),
        # Create tables automatically only outside production; production uses `python -m
        # app.initdb` (the one-shot `db-init` service in docker compose) so schema changes are
        # an explicit step.
        "AUTO_CREATE_SCHEMA": not production,
        # --- session cookie ---
        # The "__Host-" prefix makes browsers reject the cookie unless it is Secure, has
        # Path=/ and no Domain: it cannot be set or overwritten by a sibling subdomain.
        "SESSION_COOKIE_NAME": "__Host-securenotes" if cookie_secure else "securenotes_session",
        "SESSION_COOKIE_SECURE": cookie_secure,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "PERMANENT_SESSION_LIFETIME": timedelta(minutes=_int(env, "SESSION_LIFETIME_MINUTES", 60)),
        # --- CSRF (Flask-WTF) ---
        "WTF_CSRF_ENABLED": True,
        "WTF_CSRF_TIME_LIMIT": 3600,
        # Over HTTPS also require a same-origin Referer (defence in depth). This is why the
        # Referrer-Policy is "same-origin" and not "no-referrer" (see app/security.py).
        "WTF_CSRF_SSL_STRICT": True,
        # --- request limits ---
        "MAX_CONTENT_LENGTH": 64 * 1024,
        "MAX_FORM_MEMORY_SIZE": 64 * 1024,
        # --- reverse proxy ---
        # Number of trusted proxies in front of the app (none in docker compose; the planned
        # Kubernetes ingress, Traefik, would be 1). 0 = trust no X-Forwarded-* headers, so a
        # client cannot spoof its IP to dodge rate limits.
        "TRUSTED_PROXY_COUNT": _int(env, "TRUSTED_PROXY_COUNT", 0),
        # --- password hashing: Argon2id, OWASP Password Storage Cheat Sheet minimum
        # (m=19 MiB, t=2, p=1); keeps memory per login small in the memory-limited app container.
        "ARGON2_TIME_COST": 2,
        "ARGON2_MEMORY_COST": 19 * 1024,
        "ARGON2_PARALLELISM": 1,
        # --- rate limiting (Flask-Limiter, in-memory storage; see docs/accepted-risks.md) ---
        "RATELIMIT_STORAGE_URI": env.get("RATELIMIT_STORAGE_URI", "memory://"),
        "LOGIN_RATE_LIMIT": "5 per minute;20 per hour",
        "REGISTER_RATE_LIMIT": "10 per hour",
        "RATELIMIT_DEFAULT": "300 per minute",  # every route, per client IP
        "LOG_LEVEL": env.get("LOG_LEVEL", "INFO").upper(),
    }
