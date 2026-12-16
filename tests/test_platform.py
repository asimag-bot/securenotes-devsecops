"""Configuration, health probes, logging, metrics and database initialisation."""

from __future__ import annotations

import json
import logging
import secrets
import sys
from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import create_engine, inspect

from app import db as db_module
from app import initdb
from app.config import ConfigError, load_config
from app.logging_setup import SECURITY_LOGGER, JsonFormatter
from tests.conftest import PASSWORD, login, make_app, register

PROD = {"APP_ENV": "production", "SECRET_KEY": "s" * 40, "DATABASE_URL": "sqlite://"}

# --- configuration ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({"APP_ENV": "production", "DATABASE_URL": "sqlite://"}, "SECRET_KEY is required"),
        ({**PROD, "SECRET_KEY": "short"}, "SECRET_KEY is required"),
        ({**PROD, "FLASK_DEBUG": "1"}, "Debug mode must not be enabled"),
        ({**PROD, "APP_ENV": "staging"}, "APP_ENV must be one of"),
        ({"APP_ENV": "development"}, "Set DB_HOST"),
        (
            {"APP_ENV": "development", "DB_HOST": "db"},
            r"DB_PASSWORD \(or DB_PASSWORD_FILE\) is required",
        ),
        ({**PROD, "TRUSTED_PROXY_COUNT": "one"}, "must be an integer"),
    ],
)
def test_unsafe_configuration_is_refused(env: dict[str, str], message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load_config(env)


def test_production_defaults_are_secure() -> None:
    cfg = load_config(PROD)
    assert cfg["DEBUG"] is False
    assert cfg["SESSION_COOKIE_SECURE"] is True
    assert cfg["SESSION_COOKIE_NAME"] == "__Host-securenotes"
    assert cfg["SESSION_COOKIE_HTTPONLY"] is True
    assert cfg["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert cfg["AUTO_CREATE_SCHEMA"] is False
    assert cfg["TRUSTED_PROXY_COUNT"] == 0
    assert (cfg["ARGON2_MEMORY_COST"], cfg["ARGON2_TIME_COST"]) == (19 * 1024, 2)


def test_app_env_defaults_to_production() -> None:
    with pytest.raises(ConfigError, match="SECRET_KEY"):
        load_config({"DATABASE_URL": "sqlite://"})


def test_development_config_generates_key_and_allows_http_cookies() -> None:
    cfg = load_config({"APP_ENV": "development", "DATABASE_URL": "sqlite://"})
    assert len(cfg["SECRET_KEY"]) >= 32
    assert cfg["SESSION_COOKIE_SECURE"] is False
    assert cfg["SESSION_COOKIE_NAME"] == "securenotes_session"


def test_db_parts_build_url_without_leaking_password() -> None:
    cfg = load_config(
        {**PROD, "DB_HOST": "postgres", "DB_PASSWORD": "p@ss:w/rd", "DB_NAME": "notes"}
    )
    url = cfg["SQLALCHEMY_URL"]
    assert url.drivername == "postgresql+psycopg"
    assert (url.host, url.port, url.database, url.password) == (
        "postgres",
        5432,
        "notes",
        "p@ss:w/rd",
    )
    assert "p@ss" not in str(url)  # SQLAlchemy masks the password in str()


# --- health probes ----------------------------------------------------------------------------


def test_healthz_and_readyz(client: FlaskClient) -> None:
    assert client.get("/healthz").get_json() == {"status": "ok"}
    assert client.get("/readyz").get_json() == {"status": "ready"}


def test_readyz_reports_database_outage(app: Flask, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(_engine: object) -> None:
        raise ConnectionError("db down at 10.0.0.5")

    monkeypatch.setattr("app.health.ping", broken)
    response = app.test_client().get("/readyz")
    assert response.status_code == 503
    assert response.get_json() == {"status": "unavailable"}  # no internal details


# --- logging ----------------------------------------------------------------------------------


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def test_security_events_are_structured_and_never_contain_passwords(app: Flask) -> None:
    client, other = app.test_client(), app.test_client()
    handler = ListHandler()
    logging.getLogger(SECURITY_LOGGER).addHandler(handler)
    try:
        register(client, "alice")
        login(client, "alice", "wrong password value")
        login(client, "alice", PASSWORD)
        login(other, "typed-my-password-here", "x")
    finally:
        logging.getLogger(SECURITY_LOGGER).removeHandler(handler)

    lines = [json.loads(JsonFormatter().format(r)) for r in handler.records]
    events = [line["event"] for line in lines]
    assert events == ["user_registered", "login_failure", "login_success", "login_failure"]
    failure = lines[1]
    assert failure["level"] == "WARNING"
    assert failure["username"] == "alice"
    assert failure["ip"] == "127.0.0.1"
    assert failure["request_id"]
    unknown = lines[3]
    assert unknown["username"] is None  # unknown usernames are not logged (could be a password)
    assert unknown["username_known"] is False
    dump = json.dumps(lines)
    assert PASSWORD not in dump
    assert "wrong password value" not in dump
    assert "typed-my-password-here" not in dump


def test_json_formatter_escapes_newlines_and_includes_exceptions() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.LogRecord(
            "x", logging.ERROR, __file__, 1, "forged\nline", None, sys.exc_info()
        )
    output = JsonFormatter().format(record)
    assert "\n" not in output.split('"exc"')[0]  # a newline in the message cannot forge a line
    parsed = json.loads(output)
    assert parsed["msg"] == "forged\nline"
    assert "ValueError: boom" in parsed["exc"]


# --- metrics ----------------------------------------------------------------------------------


def test_metrics_are_not_exposed_on_the_app_port(client: FlaskClient) -> None:
    assert client.get("/metrics").status_code == 404


def test_request_metrics_use_endpoint_labels(app: Flask, client: FlaskClient) -> None:
    client.get("/login")
    registry = app.extensions["metrics"].registry
    value = registry.get_sample_value(
        "flask_http_request_duration_seconds_count",
        {"method": "GET", "endpoint": "auth.login", "status": "200"},
    )
    assert value == 1.0


def test_gunicorn_multiprocess_metrics(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from prometheus_flask_exporter.multiprocess import GunicornPrometheusMetrics

    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", str(tmp_path))
    app = make_app()
    assert isinstance(app.extensions["metrics"], GunicornPrometheusMetrics)
    assert app.test_client().get("/metrics").status_code == 404


# --- database initialisation -----------------------------------------------------------------


def test_initdb_creates_schema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "notes.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.delenv("DB_HOST", raising=False)
    assert initdb.main() == 0
    engine = create_engine(f"sqlite:///{db_file}")
    tables = inspect(engine).get_table_names()
    engine.dispose()
    assert {"users", "notes"} <= set(tables)
    assert initdb.main() == 0  # idempotent


def test_initdb_without_config_fails_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("DATABASE_URL", "DB_HOST"):
        monkeypatch.delenv(var, raising=False)
    assert initdb.main() == 2


def test_wait_for_db_gives_up(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def always_down(_engine: object) -> None:
        calls.append(1)
        raise ConnectionError("down")

    monkeypatch.setattr(db_module, "ping", always_down)
    monkeypatch.setattr(db_module.time, "sleep", lambda _s: None)
    with pytest.raises(ConnectionError):
        db_module.wait_for_db(object(), timeout_s=0.05, interval_s=0.01)  # type: ignore[arg-type]
    assert calls


def test_wait_for_db_retries_until_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    attempts = iter([ConnectionError("down"), None])

    def flaky(_engine: object) -> None:
        outcome = next(attempts)
        if outcome:
            raise outcome

    monkeypatch.setattr(db_module, "ping", flaky)
    monkeypatch.setattr(db_module.time, "sleep", lambda _s: None)
    db_module.wait_for_db(object(), timeout_s=5)  # type: ignore[arg-type]


def test_sqlite_file_engine(tmp_path: Path) -> None:
    app = make_app({"DATABASE_URL": f"sqlite:///{tmp_path / 'dev.db'}"})
    assert app.test_client().get("/readyz").status_code == 200


def test_rejected_requests_are_logged_with_request_id(client: FlaskClient) -> None:
    handler = ListHandler()
    logging.getLogger(SECURITY_LOGGER).addHandler(handler)
    try:
        response = client.post("/login", data={"username": "x", "password": "y"})  # no CSRF token
    finally:
        logging.getLogger(SECURITY_LOGGER).removeHandler(handler)
    assert response.status_code == 400
    (record,) = handler.records
    assert record.event == "csrf_rejected"
    assert record.request_id
    assert response.headers["X-Request-ID"] == record.request_id


# --- secrets from files (Docker / Kubernetes secret mounts) ---------------------------------


def test_secrets_can_come_from_files(tmp_path: Path) -> None:
    key_file = tmp_path / "secret_key"
    key_file.write_text("k" * 40 + "\n", encoding="utf-8")
    pw_file = tmp_path / "db_password"
    pw_file.write_text("from-a-file\n", encoding="utf-8")
    cfg = load_config(
        {
            "APP_ENV": "production",
            "SECRET_KEY_FILE": str(key_file),
            "SECRET_KEY": secrets.token_urlsafe(32),  # ignored: the *_FILE variable wins
            "DB_HOST": "db",
            "DB_PASSWORD_FILE": str(pw_file),
        }
    )
    assert cfg["SECRET_KEY"] == "k" * 40  # trailing newline stripped
    assert cfg["SQLALCHEMY_URL"].password == "from-a-file"


def test_unreadable_secret_file_is_a_config_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="Cannot read SECRET_KEY_FILE"):
        load_config({**PROD, "SECRET_KEY_FILE": str(tmp_path / "missing")})


# --- container healthcheck ----------------------------------------------------------------------


def test_container_healthcheck(monkeypatch: pytest.MonkeyPatch) -> None:
    from app import healthcheck

    class FakeConnection:
        status = 200
        fail = False

        def __init__(self, host: str, port: int, timeout: float) -> None:
            assert (host, port) == ("127.0.0.1", 8080)

        def request(self, method: str, path: str) -> None:
            assert (method, path) == ("GET", "/healthz")
            if FakeConnection.fail:
                raise ConnectionRefusedError

        def getresponse(self) -> FakeConnection:
            return self

        def close(self) -> None:
            pass

    monkeypatch.delenv("PORT", raising=False)
    monkeypatch.setattr(healthcheck.http.client, "HTTPConnection", FakeConnection)
    assert healthcheck.main() == 0
    FakeConnection.status = 503
    assert healthcheck.main() == 1
    FakeConnection.fail = True
    assert healthcheck.main() == 1
