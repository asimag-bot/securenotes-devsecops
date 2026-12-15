"""Registration, login and logout behaviour."""

from __future__ import annotations

from argon2 import PasswordHasher
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import select

from app.db import get_db
from app.models import User
from tests.conftest import PASSWORD, login, logout, register, signup_and_login


def test_register_login_logout_flow(client: FlaskClient) -> None:
    response = register(client, "Alice")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    assert "Account created" in client.get("/login").get_data(as_text=True)

    response = login(client, "alice")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/notes")
    page = client.get("/notes").get_data(as_text=True)
    assert "Signed in as <strong>alice</strong>" in page  # usernames are normalised

    assert logout(client).status_code == 302
    assert client.get("/notes").status_code == 302


def test_home_redirects_depending_on_login(client: FlaskClient) -> None:
    assert client.get("/").headers["Location"].endswith("/login")
    signup_and_login(client, "bob")
    assert client.get("/").headers["Location"].endswith("/notes")
    # Logged-in users are sent away from the login and register pages.
    assert client.get("/login").status_code == 302
    assert client.get("/register").status_code == 302


def test_duplicate_username_is_refused(client: FlaskClient) -> None:
    register(client, "carol")
    response = register(client, "CAROL")
    assert response.status_code == 200
    assert "That username is not available." in response.get_data(as_text=True)


def test_registration_validation(client: FlaskClient) -> None:
    cases = {
        "short password": ("dave", "too short", None, "between 12 and 128"),
        "mismatch": ("dave", PASSWORD, "something else entirely", "Passwords do not match."),
        "username in password": ("dave", "dave-is-my-password", None, "must not contain"),
        "bad username": ("da ve<", PASSWORD, None, "letters, digits"),
        "too short username": ("da", PASSWORD, None, "between 3 and 32"),
    }
    for name, (username, password, confirm, expected) in cases.items():
        response = register(client, username, password, confirm)
        assert response.status_code == 200, name
        assert expected in response.get_data(as_text=True), name


def test_wrong_password_and_invalid_form_fail(client: FlaskClient) -> None:
    register(client, "erin")
    assert login(client, "erin", "wrong-password-123").status_code == 200
    response = login(client, "", "")
    assert response.status_code == 200
    assert "Invalid username or password." in response.get_data(as_text=True)
    assert client.get("/notes").status_code == 302


def test_outdated_hash_is_upgraded_on_login(app: Flask, client: FlaskClient) -> None:
    register(client, "frank")
    weak = PasswordHasher(time_cost=1, memory_cost=16, parallelism=1).hash(PASSWORD)
    with app.app_context():
        db = get_db()
        user = db.scalar(select(User).where(User.username == "frank"))
        user.password_hash = weak
        db.commit()
    assert login(client, "frank").status_code == 302
    with app.app_context():
        user = get_db().scalar(select(User).where(User.username == "frank"))
        assert user.password_hash != weak
        assert "m=8," in user.password_hash  # re-hashed with the current parameters


def test_deleted_user_session_is_dropped(app: Flask, client: FlaskClient) -> None:
    signup_and_login(client, "grace")
    with app.app_context():
        db = get_db()
        db.delete(db.scalar(select(User).where(User.username == "grace")))
        db.commit()
    assert client.get("/notes").status_code == 302
