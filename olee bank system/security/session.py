"""Session helpers used after successful secure credential verification."""

from flask import session

from models.user import User


def start_authenticated_session(user: User) -> None:
    """Replace any existing session after successful password verification."""
    session.clear()
    session["user_id"] = user.id
    # This is identity data only; no authorization/RBAC decisions are made here.
    session["user_role"] = user.role
    session.permanent = True


def end_authenticated_session() -> None:
    """Remove all authentication-related session data."""
    session.clear()
