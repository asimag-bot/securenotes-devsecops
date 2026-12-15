"""WTForms definitions: server-side validation with explicit length limits.

Every FlaskForm carries a CSRF token automatically (Flask-WTF).
"""

from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, Regexp, ValidationError

from app.models import BODY_MAX, TITLE_MAX, USERNAME_MAX

USERNAME_RE = r"^[A-Za-z0-9_.-]+$"
PASSWORD_MIN = 12  # NIST SP 800-63B: length over composition rules
PASSWORD_MAX = 128  # bound the Argon2 input


def normalise_username(value: str | None) -> str:
    return (value or "").strip().lower()


class RegisterForm(FlaskForm):
    username = StringField(
        "Username",
        filters=[normalise_username],
        validators=[
            DataRequired(),
            Length(min=3, max=USERNAME_MAX),
            Regexp(USERNAME_RE, message="Use letters, digits, '.', '_' or '-' only."),
        ],
    )
    password = PasswordField(
        "Password", validators=[DataRequired(), Length(min=PASSWORD_MIN, max=PASSWORD_MAX)]
    )
    confirm = PasswordField(
        "Repeat password",
        validators=[DataRequired(), EqualTo("password", message="Passwords do not match.")],
    )

    def validate_password(self, field: PasswordField) -> None:
        if self.username.data and field.data and self.username.data in field.data.lower():
            raise ValidationError("The password must not contain the username.")


class LoginForm(FlaskForm):
    # Only length checks here: detailed validation errors on login would leak information.
    username = StringField(
        "Username", filters=[normalise_username], validators=[DataRequired(), Length(max=64)]
    )
    password = PasswordField("Password", validators=[DataRequired(), Length(max=PASSWORD_MAX)])


class NoteForm(FlaskForm):
    title = StringField(
        "Title",
        filters=[lambda v: (v or "").strip()],
        validators=[DataRequired(), Length(max=TITLE_MAX)],
    )
    body = TextAreaField("Note", validators=[Length(max=BODY_MAX)])


class ConfirmForm(FlaskForm):
    """Empty form used for POST-only actions (logout, delete): it only carries the CSRF token."""
