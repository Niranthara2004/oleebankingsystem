"""Registration, login, and logout routes using Argon2id password protection."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError

from models.extensions import db
from models.user import User
from security.audit import log_security_event
from security.ids import record_failed_login, record_login_post
from security.passwords import hash_password, verify_password
from security.session import end_authenticated_session, start_authenticated_session
from security.validation import is_valid_email


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _registration_errors(full_name: str, email: str, password: str, confirm_password: str) -> list[str]:
    """Validate registration input before creating an Argon2id hash."""
    errors = []
    if not full_name:
        errors.append("Full name is required.")
    elif len(full_name) > 120:
        errors.append("Full name must be 120 characters or fewer.")

    if not email:
        errors.append("Email address is required.")
    elif not is_valid_email(email):
        errors.append("Enter a valid email address.")

    if not password:
        errors.append("Password is required.")
    elif len(password) > 1024:
        errors.append("Password must be 1024 characters or fewer.")
    if not confirm_password:
        errors.append("Password confirmation is required.")
    elif password and password != confirm_password:
        errors.append("Password confirmation does not match.")
    return errors


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a customer while storing only an Argon2id password hash."""
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        errors = _registration_errors(full_name, email, password, confirm_password)

        if not errors and User.query.filter_by(email=email).first() is not None:
            errors.append("Unable to register with the provided details.")

        for error in errors:
            flash(error, "error")
        if errors:
            return render_template("auth/register.html"), 400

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
            # Handle concurrent duplicate registrations without exposing database details.
            db.session.rollback()
            flash("Unable to register with the provided details.", "error")
            return render_template("auth/register.html"), 400

        log_security_event(
            event_type="auth.register",
            severity="info",
            details=email,
            user_id=user.id,
        )
        flash("Registration successful. You can now log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Verify Argon2id credentials and start an authenticated session on success."""
    if request.method == "POST":
        record_login_post()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        errors = []
        if not email:
            errors.append("Email address is required.")
        elif not is_valid_email(email):
            errors.append("Enter a valid email address.")
        if not password:
            errors.append("Password is required.")

        for error in errors:
            flash(error, "error")
        if errors:
            return render_template("auth/login.html"), 400

        user = User.query.filter_by(email=email).first()
        if user is None or not user.is_active or not verify_password(user.password_hash, password):
            # One response prevents unnecessary disclosure of valid email addresses.
            record_failed_login(email)
            log_security_event(
                event_type="auth.login_failed",
                severity="warning",
                details=email,
                user_id=user.id if user is not None else None,
            )
            flash("Invalid email or password, or the account is inactive.", "error")
            return render_template("auth/login.html"), 401

        start_authenticated_session(user)
        log_security_event(
            event_type="auth.login_success",
            severity="info",
            details=email,
            user_id=user.id,
        )
        flash("You have logged in successfully.", "success")
        return redirect(url_for("main.home"))

    return render_template("auth/login.html")


@auth_bp.post("/logout")
def logout():
    """Clear the authentication session safely."""
    user_id = session.get("user_id")
    log_security_event(
        event_type="auth.logout",
        severity="info",
        details=request.path,
        user_id=user_id if isinstance(user_id, int) else None,
    )
    end_authenticated_session()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))
