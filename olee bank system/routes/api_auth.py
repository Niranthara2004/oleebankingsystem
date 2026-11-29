"""Additive JSON authentication adapters for the React frontend.

HTML routes in routes/auth.py remain unchanged. These endpoints reuse the same
Argon2id helpers, session helpers, IDS counters, and audit events.
"""

from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from models.extensions import db
from models.user import User
from routes.auth import _registration_errors
from security.audit import log_security_event
from security.ids import record_failed_login, record_login_post
from security.passwords import hash_password, verify_password
from security.rbac import get_authenticated_user
from security.session import end_authenticated_session, start_authenticated_session
from security.validation import is_valid_email


api_auth_bp = Blueprint("api_auth", __name__, url_prefix="/api")

GENERIC_LOGIN_FAILURE = "Invalid email or password, or the account is inactive."
GENERIC_SERVER_ERROR = "The request could not be completed."
DUPLICATE_REGISTRATION = "Unable to register with the provided details."


def _form_text(name: str) -> str:
    return request.form.get(name, "")


def _public_user(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
    }


def _error(message: str, status: int):
    return jsonify({"error": message}), status


def _validation_errors(errors: list[str], status: int = 400):
    return jsonify({"error": errors[0], "errors": errors}), status


@api_auth_bp.post("/auth/register")
def register():
    """Create a customer using the existing Argon2id registration rules."""
    full_name = _form_text("full_name").strip()
    email = _form_text("email").strip().lower()
    password = _form_text("password")
    confirm_password = _form_text("confirm_password")
    errors = _registration_errors(full_name, email, password, confirm_password)

    if not errors and User.query.filter_by(email=email).first() is not None:
        errors.append(DUPLICATE_REGISTRATION)

    if errors:
        return _validation_errors(errors)

    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role="customer",
    )
    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _validation_errors([DUPLICATE_REGISTRATION])
    except SQLAlchemyError:
        db.session.rollback()
        return _error(GENERIC_SERVER_ERROR, 500)

    log_security_event(
        event_type="auth.register",
        severity="info",
        details=email,
        user_id=user.id,
    )
    return jsonify({"message": "Registration successful. You can now log in."}), 201


@api_auth_bp.post("/auth/login")
def login():
    """Verify credentials with Argon2id and start the existing Flask session."""
    record_login_post()
    email = _form_text("email").strip().lower()
    password = _form_text("password")
    errors = []
    if not email:
        errors.append("Email address is required.")
    elif not is_valid_email(email):
        errors.append("Enter a valid email address.")
    if not password:
        errors.append("Password is required.")
    if errors:
        return _validation_errors(errors)

    user = User.query.filter_by(email=email).first()
    if user is None or not user.is_active or not verify_password(user.password_hash, password):
        record_failed_login(email)
        log_security_event(
            event_type="auth.login_failed",
            severity="warning",
            details=email,
            user_id=user.id if user is not None else None,
        )
        return _error(GENERIC_LOGIN_FAILURE, 401)

    start_authenticated_session(user)
    log_security_event(
        event_type="auth.login_success",
        severity="info",
        details=email,
        user_id=user.id,
    )
    return jsonify({"authenticated": True, "user": _public_user(user)}), 200


@api_auth_bp.post("/auth/logout")
def logout():
    """Clear the authentication session using the existing logout helper."""
    user_id = session.get("user_id")
    log_security_event(
        event_type="auth.logout",
        severity="info",
        details=request.path,
        user_id=user_id if isinstance(user_id, int) else None,
    )
    end_authenticated_session()
    return jsonify({"authenticated": False}), 200


@api_auth_bp.get("/session")
def current_session():
    """Return safe session identity for UI navigation only."""
    user = get_authenticated_user()
    if user is None:
        return jsonify({"authenticated": False, "error": "Authentication required."}), 401
    return jsonify({"authenticated": True, "user": _public_user(user)}), 200
