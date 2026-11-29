"""Additive JSON administrator adapters for the React frontend.

HTML routes in routes/admin.py remain unchanged. These endpoints reuse the
existing RBAC decorator and the same dashboard, customer, and activity queries.
"""

from flask import Blueprint, jsonify

from models.security_log import SecurityLog
from models.transaction import Transaction
from models.user import User
from security.rbac import get_authenticated_user, roles_required


api_admin_bp = Blueprint("api_admin", __name__, url_prefix="/api/admin")


@api_admin_bp.before_request
def require_authenticated_session():
    """Return JSON 401 for API calls before HTML login redirects apply."""
    if get_authenticated_user() is None:
        return jsonify({"authenticated": False, "error": "Authentication required."}), 401
    return None


def _public_customer(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "status": "active" if user.is_active else "inactive",
    }


def _public_activity_event(log: SecurityLog) -> dict:
    created_at = log.created_at.isoformat(timespec="seconds") if log.created_at else None
    return {
        "event_type": log.event_type,
        "severity": log.severity,
        "created_at": created_at,
        "ip_address": log.ip_address,
        "details": log.details or "",
    }


@api_admin_bp.get("/dashboard")
@roles_required("administrator")
def dashboard():
    """Return the same safe aggregates as the HTML administrator dashboard."""
    return jsonify(
        {
            "customer_count": User.query.filter_by(role="customer").count(),
            "transaction_count": Transaction.query.count(),
            "security_log_count": SecurityLog.query.count(),
        }
    )


@api_admin_bp.get("/customers")
@roles_required("administrator")
def customers():
    """Return read-only customer-management fields; hashes are never included."""
    customer_list = User.query.filter_by(role="customer").order_by(User.id).all()
    return jsonify({"customers": [_public_customer(user) for user in customer_list]})


@api_admin_bp.get("/activity")
@roles_required("administrator")
def activity():
    """Return recent security-log events using the existing activity query."""
    recent_security_logs = SecurityLog.query.order_by(SecurityLog.created_at.desc()).limit(20).all()
    return jsonify({"events": [_public_activity_event(log) for log in recent_security_logs]})
