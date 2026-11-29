"""Administrator-only prototype routes protected by server-side RBAC."""

from flask import Blueprint, render_template

from models.security_log import SecurityLog
from models.transaction import Transaction
from models.user import User
from security.rbac import roles_required


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/dashboard")
@roles_required("administrator")
def dashboard():
    """Show high-level administrator information without sensitive credentials."""
    return render_template(
        "admin/dashboard.html",
        customer_count=User.query.filter_by(role="customer").count(),
        transaction_count=Transaction.query.count(),
        security_log_count=SecurityLog.query.count(),
    )


@admin_bp.get("/customers")
@roles_required("administrator")
def customers():
    """Show minimal customer-management information; no hashes are exposed."""
    customer_list = User.query.filter_by(role="customer").order_by(User.id).all()
    return render_template("admin/customers.html", customers=customer_list)


@admin_bp.get("/activity")
@roles_required("administrator")
def activity():
    """Show recent transactions and security-log events for demonstration."""
    recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(20).all()
    recent_security_logs = SecurityLog.query.order_by(SecurityLog.created_at.desc()).limit(20).all()
    return render_template(
        "admin/activity.html",
        transactions=recent_transactions,
        security_logs=recent_security_logs,
    )
