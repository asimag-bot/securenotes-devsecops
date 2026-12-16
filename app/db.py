"""Database setup: SQLAlchemy 2.x engine, one session per request, schema creation."""

from __future__ import annotations

import logging
import time

from flask import Flask, current_app, g
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

log = logging.getLogger(__name__)

# Arbitrary constant: the PostgreSQL advisory-lock key that serialises schema creation when
# several containers or processes start at the same time.
SCHEMA_LOCK_KEY = 7_240_001


class Base(DeclarativeBase):
    pass


def make_engine(url: URL) -> Engine:
    if url.get_backend_name() == "sqlite":
        # In-memory SQLite (tests): share one connection so every session sees the same DB.
        if url.database in (None, "", ":memory:"):
            return create_engine(
                url, poolclass=StaticPool, connect_args={"check_same_thread": False}
            )
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(
        url,
        pool_pre_ping=True,  # drop dead connections after a DB restart
        pool_size=5,
        max_overflow=5,
        pool_recycle=1800,
        connect_args={"connect_timeout": 5},
    )


def init_app(app: Flask) -> None:
    engine = make_engine(app.config["SQLALCHEMY_URL"])
    app.extensions["db_engine"] = engine
    app.extensions["db_sessionmaker"] = sessionmaker(bind=engine, expire_on_commit=False)

    @app.teardown_appcontext
    def _close_session(exc: BaseException | None) -> None:
        session: Session | None = g.pop("db_session", None)
        if session is not None:
            if exc is not None:
                session.rollback()
            session.close()

    if app.config.get("AUTO_CREATE_SCHEMA"):
        create_schema(engine)


def get_db() -> Session:
    """Return the SQLAlchemy session bound to the current request."""
    if "db_session" not in g:
        g.db_session = current_app.extensions["db_sessionmaker"]()
    return g.db_session


def ping(engine: Engine) -> None:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))


def create_schema(engine: Engine) -> None:
    from app import models  # noqa: F401  (registers the tables on Base.metadata)

    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            # Transaction-scoped lock: released automatically at COMMIT.
            conn.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": SCHEMA_LOCK_KEY})
        Base.metadata.create_all(conn)


def wait_for_db(engine: Engine, timeout_s: float = 60.0, interval_s: float = 2.0) -> None:
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            ping(engine)
            return
        except Exception as exc:
            if time.monotonic() >= deadline:
                raise
            log.warning("database not ready yet: %s", type(exc).__name__)
            time.sleep(interval_s)
