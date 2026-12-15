"""Flask extensions shared by the blueprints (created once, bound in create_app)."""

from __future__ import annotations

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf import CSRFProtect

csrf = CSRFProtect()

# Key = client IP. Behind Traefik the real IP comes from X-Forwarded-For, which is only
# trusted when TRUSTED_PROXY_COUNT > 0 (werkzeug ProxyFix in app/__init__.py).
# Storage is in-memory: each gunicorn worker / pod counts separately (documented limitation).
limiter = Limiter(key_func=get_remote_address, strategy="fixed-window", headers_enabled=True)
