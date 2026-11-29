"""Centralized server-side authentication and role authorization helpers."""

from functools import wraps

from flask import abort, g, redirect, session, url_for

from models.extensions import db
from models.user import User


def get_authenticated_user() -> User | None:
    """Return the active database user matching the signed session identity."""
    if "current_user" in g:
        return g.current_user

    user_id = session.get("user_id")
    session_role = session.get("user_role")
    if not isinstance(user_id, int) or not isinstance(session_role, str):
        g.current_user = None
        return None

    user = db.session.get(User, user_id)
    # The database role is authoritative. A stale or inconsistent session is rejected.
    if user is None or not user.is_active or user.role != session_role:
        session.clear()
        g.current_user = None
        return None

    g.current_user = user
    return user


def login_required(view):
    """Redirect unauthenticated users to the login page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if get_authenticated_user() is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped_view


def roles_required(*allowed_roles: str):
    """Allow a route only when the authenticated database role is permitted."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            user = get_authenticated_user()
            if user is None:
                return redirect(url_for("auth.login"))
            if user.role not in allowed_roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped_view

    return decorator
