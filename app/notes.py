"""Notes: list/search, create, view, edit, delete — always scoped to the logged-in user."""

from __future__ import annotations

from typing import Any

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import or_, select, text

from app.auth import login_required
from app.db import get_db
from app.forms import ConfirmForm, NoteForm
from app.logging_setup import security_event
from app.metrics import AUTHZ_DENIALS
from app.models import Note

bp = Blueprint("notes", __name__)

SEARCH_MAX = 100
LIST_LIMIT = 200


def _escape_like(term: str) -> str:
    """Escape LIKE wildcards so a search for "50%" matches the literal text."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_own_note_or_404(note_id: int) -> Note:
    """Object-level authorisation: a note that is missing OR belongs to someone else is a 404.

    Returning 404 (not 403) does not even confirm that the note exists.
    """
    note = get_db().get(Note, note_id)
    if note is None:
        abort(404)
    if note.user_id != g.user.id:
        AUTHZ_DENIALS.inc()
        security_event("authz_denied", resource="note", note_id=note_id)
        abort(404)
    return note


@bp.route("/")
def home() -> Any:
    return redirect(url_for("notes.index" if g.user else "auth.login"))


@bp.route("/notes")
@login_required
def index() -> Any:
    query = request.args.get("q", "", type=str).strip()
    if len(query) > SEARCH_MAX:
        flash(f"Search is limited to {SEARCH_MAX} characters.", "error")
        query = query[:SEARCH_MAX]
    stmt = select(Note).where(Note.user_id == g.user.id)
    if query:
        # Bound parameter + escaped wildcards: the search text is data, never SQL.
        pattern = f"%{_escape_like(query)}%"
        stmt = stmt.where(
            or_(Note.title.ilike(pattern, escape="\\"), Note.body.ilike(pattern, escape="\\"))
        )
    notes = get_db().scalars(stmt.order_by(Note.updated_at.desc()).limit(LIST_LIMIT)).all()
    return render_template("notes/list.html", notes=notes, query=query)


@bp.route("/notes/new", methods=["GET", "POST"])
@login_required
def create() -> Any:
    form = NoteForm()
    if form.validate_on_submit():
        note = Note(user_id=g.user.id, title=form.title.data, body=form.body.data or "")
        db = get_db()
        db.add(note)
        db.commit()
        flash("Note created.", "success")
        return redirect(url_for("notes.view", note_id=note.id))
    return render_template("notes/form.html", form=form, note=None)


@bp.route("/notes/<int:note_id>")
@login_required
def view(note_id: int) -> Any:
    note = get_own_note_or_404(note_id)
    return render_template("notes/view.html", note=note, form=ConfirmForm())


@bp.route("/notes/<int:note_id>/edit", methods=["GET", "POST"])
@login_required
def edit(note_id: int) -> Any:
    note = get_own_note_or_404(note_id)
    form = NoteForm(obj=note)
    if form.validate_on_submit():
        note.title = form.title.data
        note.body = form.body.data or ""
        get_db().commit()
        flash("Note saved.", "success")
        return redirect(url_for("notes.view", note_id=note.id))
    return render_template("notes/form.html", form=form, note=note)


@bp.route("/notes/<int:note_id>/delete", methods=["GET", "POST"])
@login_required
def delete(note_id: int) -> Any:
    note = get_own_note_or_404(note_id)
    form = ConfirmForm()
    if form.validate_on_submit():
        db = get_db()
        db.delete(note)
        db.commit()
        flash("Note deleted.", "success")
        return redirect(url_for("notes.index"))
    return render_template("notes/delete.html", note=note, form=form)


@bp.route("/notes/search-by-title")
@login_required
def search_by_title() -> Any:
    # DEMO - deliberately vulnerable (SAST scenario, must never be merged): the user's input is
    # pasted straight into the SQL text, so ?title=' OR '1'='1 returns every user's notes.
    title = request.args.get("title", "")
    sql = f"SELECT id, title FROM notes WHERE user_id = {g.user.id} AND title = '{title}'"
    rows = get_db().execute(text(sql)).mappings().all()
    return {"notes": [dict(row) for row in rows]}
