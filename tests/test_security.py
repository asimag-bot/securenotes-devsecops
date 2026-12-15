"""Security tests required by the project brief (and a few more)."""

from __future__ import annotations

from flask import Flask
from flask.testing import FlaskClient
from prometheus_client import REGISTRY
from sqlalchemy import select

from app.db import create_schema, get_db
from app.models import Note, User
from tests.conftest import (
    PASSWORD,
    create_note,
    csrf_token,
    login,
    logout,
    make_app,
    register,
    signup_and_login,
)


def _counter(name: str, labels: dict[str, str] | None = None) -> float:
    return REGISTRY.get_sample_value(name, labels or {}) or 0.0


# --- Broken access control (A01): object-level authorisation ------------------------------


def test_user_b_cannot_read_edit_or_delete_user_a_note(app: Flask) -> None:
    alice, bob = app.test_client(), app.test_client()
    signup_and_login(alice, "alice")
    note_id = create_note(alice, "Alice's secret", "launch codes")
    signup_and_login(bob, "bob")
    before = _counter("securenotes_authz_denials_total")

    assert bob.get(f"/notes/{note_id}").status_code == 404
    assert bob.get(f"/notes/{note_id}/edit").status_code == 404
    token = csrf_token(bob, "/notes/new")
    edit = bob.post(
        f"/notes/{note_id}/edit", data={"csrf_token": token, "title": "pwned", "body": "x"}
    )
    assert edit.status_code == 404
    delete = bob.post(f"/notes/{note_id}/delete", data={"csrf_token": token})
    assert delete.status_code == 404

    # Same answer as for a note that does not exist at all: no existence oracle.
    assert bob.get("/notes/999999").status_code == 404
    # Bob's list does not show it, and Alice's note is untouched.
    assert "Alice&#39;s secret" not in bob.get("/notes").get_data(as_text=True)
    with app.app_context():
        note = get_db().get(Note, note_id)
        assert note is not None
        assert (note.title, note.body) == ("Alice's secret", "launch codes")
    assert _counter("securenotes_authz_denials_total") - before == 4


def test_notes_require_login(client: FlaskClient) -> None:
    for url in ("/notes", "/notes/new", "/notes/1", "/notes/1/edit", "/notes/1/delete"):
        response = client.get(url)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/login")


# --- CSRF (A01) -----------------------------------------------------------------------------


def test_post_without_csrf_token_is_rejected(app: Flask, client: FlaskClient) -> None:
    signup_and_login(client, "carol")
    before = _counter("securenotes_csrf_failures_total")
    response = client.post("/notes/new", data={"title": "no token", "body": "x"})
    assert response.status_code == 400
    assert "could not be understood" in response.get_data(as_text=True)
    bad = client.post("/notes/new", data={"csrf_token": "forged", "title": "t"})
    assert bad.status_code == 400
    with app.app_context():
        assert get_db().scalar(select(Note).where(Note.title == "no token")) is None
    assert _counter("securenotes_csrf_failures_total") - before == 2


def test_login_and_logout_also_need_csrf(client: FlaskClient) -> None:
    register(client, "dave")
    assert client.post("/login", data={"username": "dave", "password": PASSWORD}).status_code == 400
    login(client, "dave")
    assert client.post("/logout").status_code == 400  # logout CSRF is blocked too


# --- Cryptographic failures (A04): password storage ------------------------------------------


def test_passwords_are_stored_as_argon2id_hashes(app: Flask, client: FlaskClient) -> None:
    register(client, "erin")
    with app.app_context():
        user = get_db().scalar(select(User).where(User.username == "erin"))
        assert user is not None
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash


# --- Injection (A05) --------------------------------------------------------------------------


def test_sql_injection_in_search_is_harmless(app: Flask) -> None:
    alice, bob = app.test_client(), app.test_client()
    signup_and_login(bob, "bob")
    create_note(bob, "Bob private", "only bob")
    signup_and_login(alice, "alice")
    create_note(alice, "Shopping list", "milk")

    payloads = [
        "' OR '1'='1",
        "%' OR 1=1 --",
        "'; DROP TABLE notes; --",
        '" OR ""="',
        "') UNION SELECT id, username, password_hash FROM users --",
    ]
    for payload in payloads:
        response = alice.get("/notes", query_string={"q": payload})
        assert response.status_code == 200
        page = response.get_data(as_text=True)
        assert "Bob private" not in page
        assert "Shopping list" not in page  # the payload is a literal search string
        assert "0 result(s)" in page
    # Tables still exist and the data is intact.
    with app.app_context():
        assert len(get_db().scalars(select(Note)).all()) == 2


def test_like_wildcards_are_literal(client: FlaskClient) -> None:
    signup_and_login(client, "frank")
    create_note(client, "Discount 50% off", "")
    create_note(client, "Other note", "")
    page = client.get("/notes", query_string={"q": "50%"}).get_data(as_text=True)
    assert "Discount 50% off" in page
    assert "Other note" not in page
    page = client.get("/notes", query_string={"q": "%"}).get_data(as_text=True)
    assert "Other note" not in page


def test_xss_payload_is_escaped(client: FlaskClient) -> None:
    signup_and_login(client, "grace")
    payload = '<script>alert("xss")</script>'
    note_id = create_note(client, payload, f"<img src=x onerror=alert(1)> {payload}")
    for url in (f"/notes/{note_id}", "/notes", f"/notes?q={payload}"):
        page = client.get(url).get_data(as_text=True)
        assert payload not in page
        assert "<img src=x" not in page
        assert "&lt;script&gt;" in page


# --- Security misconfiguration (A02): headers, cookies, errors --------------------------------


def test_security_headers_on_every_response(client: FlaskClient) -> None:
    for url in ("/login", "/healthz", "/does-not-exist", "/static/style.css"):
        response = client.get(url)
        headers = response.headers
        csp = headers["Content-Security-Policy"]
        assert "default-src 'none'" in csp
        assert "script-src 'self'" in csp
        assert "unsafe-inline" not in csp
        assert "frame-ancestors 'none'" in csp
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["X-Frame-Options"] == "DENY"
        assert headers["Referrer-Policy"] == "same-origin"
        assert "camera=()" in headers["Permissions-Policy"]
        assert headers["Cross-Origin-Opener-Policy"] == "same-origin"
        # No HSTS over plain HTTP.
        assert "Strict-Transport-Security" not in headers
        response.close()  # static files are streamed from disk
    assert client.get("/login").headers["Cache-Control"] == "no-store"


def test_hsts_only_over_https(client: FlaskClient) -> None:
    response = client.get("/login", base_url="https://localhost")
    assert response.headers["Strict-Transport-Security"].startswith("max-age=31536000")


def test_forwarded_proto_trusted_only_behind_configured_proxy() -> None:
    spoofed = {"X-Forwarded-Proto": "https", "X-Forwarded-For": "203.0.113.9"}
    direct = make_app().test_client()  # TRUSTED_PROXY_COUNT=0: headers ignored
    assert "Strict-Transport-Security" not in direct.get("/login", headers=spoofed).headers
    proxied = make_app({"TRUSTED_PROXY_COUNT": "1"}).test_client()
    assert "Strict-Transport-Security" in proxied.get("/login", headers=spoofed).headers


def test_production_session_cookie_flags() -> None:
    app = make_app({"APP_ENV": "production"})
    with app.app_context():
        create_schema(app.extensions["db_engine"])  # production never auto-creates tables
    client = app.test_client()
    https = {"base_url": "https://localhost"}
    token = csrf_token(client, "/register", **https)
    client.post(
        "/register",
        data={"csrf_token": token, "username": "heidi", "password": PASSWORD, "confirm": PASSWORD},
        headers={"Referer": "https://localhost/register"},
        **https,
    )
    token = csrf_token(client, "/login", **https)
    response = client.post(
        "/login",
        data={"csrf_token": token, "username": "heidi", "password": PASSWORD},
        headers={"Referer": "https://localhost/login"},
        **https,
    )
    assert response.status_code == 302
    cookie = next(c for c in response.headers.getlist("Set-Cookie") if c.startswith("__Host-"))
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=Lax" in cookie
    assert "Path=/" in cookie
    assert "Domain" not in cookie


def test_https_post_without_same_origin_referer_is_rejected() -> None:
    app = make_app()
    client = app.test_client()
    token = csrf_token(client, "/login", base_url="https://localhost")
    response = client.post(
        "/login",
        data={"csrf_token": token, "username": "x", "password": "y"},
        headers={"Referer": "https://evil.example/login"},
        base_url="https://localhost",
    )
    assert response.status_code == 400


def test_errors_do_not_leak_stack_traces() -> None:
    app = make_app()

    @app.route("/boom")
    def boom() -> str:
        raise RuntimeError("database password is hunter2")

    response = app.test_client().get("/boom")
    page = response.get_data(as_text=True)
    assert response.status_code == 500
    assert "Something went wrong" in page
    assert "Traceback" not in page
    assert "hunter2" not in page


def test_oversized_request_is_rejected(client: FlaskClient) -> None:
    signup_and_login(client, "ivan")
    token = csrf_token(client, "/notes/new")
    response = client.post(
        "/notes/new", data={"csrf_token": token, "title": "big", "body": "A" * 70_000}
    )
    assert response.status_code == 413


# --- Authentication failures (A07): rate limiting, generic errors, session revocation --------


def test_login_rate_limit_triggers(client: FlaskClient) -> None:
    register(client, "judy")
    before = _counter("securenotes_rate_limit_hits_total", {"endpoint": "auth.login"})
    statuses = [login(client, "judy", "wrong password!!").status_code for _ in range(6)]
    assert statuses[:5] == [200] * 5
    assert statuses[5] == 429
    blocked = login(client, "judy")  # even the right password is refused while limited
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
    assert "Too many requests" in blocked.get_data(as_text=True)
    after = _counter("securenotes_rate_limit_hits_total", {"endpoint": "auth.login"})
    assert after - before == 2


def test_login_error_is_generic(client: FlaskClient) -> None:
    register(client, "mallory")
    wrong_password = login(client, "mallory", "not the password").get_data(as_text=True)
    unknown_user = login(client, "nobody-here", "not the password").get_data(as_text=True)
    assert "Invalid username or password." in wrong_password
    assert "Invalid username or password." in unknown_user


def test_logout_revokes_old_session_cookie(app: Flask, client: FlaskClient) -> None:
    signup_and_login(client, "niaj")
    cookie_name = app.config["SESSION_COOKIE_NAME"]
    stolen = client.get_cookie(cookie_name)
    assert stolen is not None
    assert logout(client).status_code == 302
    # An attacker replays the cookie captured before logout: it no longer works.
    attacker = app.test_client()
    attacker.set_cookie(cookie_name, stolen.value)
    response = attacker.get("/notes")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
