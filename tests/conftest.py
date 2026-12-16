"""Shared fixtures. Tests use in-memory SQLite and keep CSRF protection ON (tokens are read
from the rendered forms, like a browser would), so the tests exercise the real security path."""

from __future__ import annotations

import re
import secrets
from collections.abc import Iterator

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.extensions import limiter

TEST_ENV = {
    "APP_ENV": "testing",
    "DATABASE_URL": "sqlite+pysqlite:///:memory:",
    # Random per test run: no key-like literal in the code base (secret scanners stay quiet
    # for the right reason, and nothing here could ever be mistaken for a real key).
    "SECRET_KEY": secrets.token_urlsafe(48),
}
# Cheap Argon2 parameters keep the suite fast; production values are tested separately.
FAST_HASH = {"ARGON2_TIME_COST": 1, "ARGON2_MEMORY_COST": 8, "ARGON2_PARALLELISM": 1}

PASSWORD = "correct horse battery staple"
CSRF_RE = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"')


_created: list[Flask] = []


def make_app(env: dict[str, str] | None = None, **overrides: object) -> Flask:
    app = create_app({**FAST_HASH, **overrides}, env={**TEST_ENV, **(env or {})})
    with app.app_context():
        limiter.reset()  # the limiter object is shared: start every app with empty counters
    _created.append(app)
    return app


@pytest.fixture(autouse=True)
def _dispose_engines() -> Iterator[None]:
    """Close the database connections of every app a test created."""
    yield
    while _created:
        _created.pop().extensions["db_engine"].dispose()


@pytest.fixture
def app() -> Flask:
    return make_app()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


def csrf_token(client: FlaskClient, url: str, **kwargs: object) -> str:
    response = client.get(url, **kwargs)
    match = CSRF_RE.search(response.get_data(as_text=True))
    assert match, f"no CSRF token found on {url}"
    return match.group(1)


def register(
    client: FlaskClient, username: str, password: str = PASSWORD, confirm: str | None = None
):
    token = csrf_token(client, "/register")
    return client.post(
        "/register",
        data={
            "csrf_token": token,
            "username": username,
            "password": password,
            "confirm": password if confirm is None else confirm,
        },
    )


def login(client: FlaskClient, username: str, password: str = PASSWORD, **kwargs: object):
    token = csrf_token(client, "/login", **kwargs)
    return client.post(
        "/login", data={"csrf_token": token, "username": username, "password": password}, **kwargs
    )


def logout(client: FlaskClient):
    token = csrf_token(client, "/notes")
    return client.post("/logout", data={"csrf_token": token})


def signup_and_login(client: FlaskClient, username: str) -> None:
    assert register(client, username).status_code == 302
    assert login(client, username).status_code == 302


def create_note(client: FlaskClient, title: str, body: str = "") -> int:
    token = csrf_token(client, "/notes/new")
    response = client.post("/notes/new", data={"csrf_token": token, "title": title, "body": body})
    assert response.status_code == 302
    return int(response.headers["Location"].rstrip("/").split("/")[-1])
