"""Registration, login and logout."""

from __future__ import annotations

import logging
from collections.abc import Callable
from functools import wraps
from typing import Any

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    session,
    url_for,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import get_db
from app.extensions import limiter
from app.forms import ConfirmForm, LoginForm, RegisterForm
from app.logging_setup import security_event
from app.metrics import LOGIN_FAILURES, LOGIN_SUCCESSES
from app.models import User
from app.security import passwords

bp = Blueprint("auth", __name__)

GENERIC_LOGIN_ERROR = "Invalid username or password."


def load_logged_in_user() -> None:
    """Runs before every request: resolve the session cookie to a user (or None)."""
    g.user = None
    user_id = session.get("uid")
    if user_id is None:
        return
    user = get_db().get(User, user_id)
    if user is None or session.get("ver") != user.session_version:
        # Unknown user or a session issued before the last logout: drop it.
        session.clear()
        return
    g.user = user


def login_required[F: Callable[..., Any]](view: F) -> F:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped  # type: ignore[return-value]


def _login_limit() -> str:
    return current_app.config["LOGIN_RATE_LIMIT"]


def _register_limit() -> str:
    return current_app.config["REGISTER_RATE_LIMIT"]


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit(_register_limit, methods=["POST"])
def register() -> Any:
    if g.user is not None:
        return redirect(url_for("notes.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        db = get_db()
        user = User(username=form.username.data, password_hash=passwords().hash(form.password.data))
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            form.username.errors.append("That username is not available.")
        else:
            security_event("user_registered", new_user_id=user.id)
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit(_login_limit, methods=["POST"])
def login() -> Any:
    if g.user is not None:
        return redirect(url_for("notes.index"))
    form = LoginForm()
    if form.validate_on_submit():
        db = get_db()
        user = db.scalar(select(User).where(User.username == form.username.data))
        ok = passwords().verify(user.password_hash if user else None, form.password.data)
        if user is not None and ok:
            if passwords().needs_rehash(user.password_hash):
                user.password_hash = passwords().hash(form.password.data)
                db.commit()
            # Fresh session on login (prevents session fixation).
            session.clear()
            session["uid"] = user.id
            session["ver"] = user.session_version
            session.permanent = True
            g.user = user
            LOGIN_SUCCESSES.inc()
            security_event("login_success", username=user.username)
            return redirect(url_for("notes.index"))
        LOGIN_FAILURES.inc()
        # Log the username only when it is a real account: a value typed into the username
        # field that matches no account could be a mistyped password.
        security_event(
            "login_failure",
            logging.WARNING,
            username=user.username if user else None,
            username_known=user is not None,
        )
        flash(GENERIC_LOGIN_ERROR, "error")
    elif form.is_submitted() and form.errors:
        LOGIN_FAILURES.inc()
        security_event("login_failure", logging.WARNING, reason="invalid_form")
        flash(GENERIC_LOGIN_ERROR, "error")
    return render_template("auth/login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout() -> Any:
    form = ConfirmForm()
    if form.validate_on_submit():
        user = g.user
        user.session_version += 1  # revoke every session cookie issued so far
        get_db().commit()
        security_event("logout", username=user.username)
        session.clear()
        flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
