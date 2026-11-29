"""Customer banking routes protected by server-side RBAC."""

from sqlalchemy import or_
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from models.account import Account
from models.transaction import Transaction
from routes.frontend import send_react_index
from security.audit import log_security_event
from security.form_tokens import consume_form_token, issue_form_token
from security.rbac import roles_required
from services.transactions import (
    TransactionProcessingError,
    TransactionValidationError,
    get_transaction_description,
    process_account_payment,
    validate_payment_reference,
)


customer_bp = Blueprint("customer", __name__, url_prefix="/customer")


def _banking_rejection_category(error: TransactionValidationError) -> str:
    if str(error) == "Insufficient available balance.":
        return "insufficient_funds"
    return "invalid_input"


def _log_banking_success(event_type: str, transaction: Transaction) -> None:
    details = (
        f"reference={transaction.reference} amount={transaction.amount} "
        f"sender={transaction.sender_account.account_number} "
        f"receiver={transaction.receiver_account.account_number} "
        f"path={request.path}"
    )
    log_security_event(
        event_type=event_type,
        severity="info",
        details=details,
        user_id=g.current_user.id,
    )


def _log_banking_rejected(event_type: str, category: str, *, critical: bool = False) -> None:
    log_security_event(
        event_type=event_type,
        severity="critical" if critical else "warning",
        details=f"{category} path={request.path}",
        user_id=g.current_user.id,
    )


@customer_bp.get("/dashboard")
@roles_required("customer")
def dashboard():
    """Serve the React dashboard after RBAC. Live figures come from the JSON API."""
    if current_app.config.get("TESTING"):
        return render_template("customer/dashboard.html", user=g.current_user)
    return send_react_index()


@customer_bp.get("/accounts")
@roles_required("customer")
def accounts():
    """Show only the current customer's accounts."""
    if current_app.config.get("TESTING"):
        user_accounts = Account.query.filter_by(user_id=g.current_user.id).all()
        return render_template("customer/accounts.html", accounts=user_accounts)
    return send_react_index()


@customer_bp.route("/transfers", methods=["GET", "POST"])
@roles_required("customer")
def transfers():
    """Create a validated transfer from one of the current user's accounts."""
    user_accounts = Account.query.filter_by(user_id=g.current_user.id, is_active=True).all()
    if request.method == "POST":
        if not consume_form_token("transfer", request.form.get("form_token", "")):
            _log_banking_rejected("banking.transfer_rejected", "expired_form_token")
            flash("This transfer form has expired or was already submitted. Please try again.", "error")
            return redirect(url_for("customer.transfers"))
        try:
            transaction = process_account_payment(
                user_id=g.current_user.id,
                sender_account_number=request.form.get("sender_account_number", ""),
                receiver_account_number=request.form.get("receiver_account_number", ""),
                amount=request.form.get("amount", ""),
                description=request.form.get("payment_reference", ""),
            )
        except TransactionValidationError as error:
            _log_banking_rejected("banking.transfer_rejected", _banking_rejection_category(error))
            flash(str(error), "error")
            return redirect(url_for("customer.transfers"))
        except TransactionProcessingError:
            _log_banking_rejected("banking.transfer_rejected", "processing_error", critical=True)
            flash("The transfer could not be processed. Please try again.", "error")
            return redirect(url_for("customer.transfers"))

        _log_banking_success("banking.transfer_success", transaction)
        flash(f"Transfer completed. Reference: {transaction.reference}", "success")
        return redirect(url_for("customer.transactions"))

    return render_template(
        "customer/transfers.html",
        accounts=user_accounts,
        form_token=issue_form_token("transfer"),
    )


@customer_bp.route("/bills", methods=["GET", "POST"])
@roles_required("customer")
def bills():
    """Pay a prototype bill using the same protected transaction service."""
    user_accounts = Account.query.filter_by(user_id=g.current_user.id, is_active=True).all()
    if request.method == "POST":
        if not consume_form_token("bill_payment", request.form.get("form_token", "")):
            _log_banking_rejected("banking.bill_rejected", "expired_form_token")
            flash("This payment form has expired or was already submitted. Please try again.", "error")
            return redirect(url_for("customer.bills"))
        try:
            bill_reference = validate_payment_reference(
                request.form.get("bill_reference", ""), "bill/payee reference"
            )
            transaction = process_account_payment(
                user_id=g.current_user.id,
                sender_account_number=request.form.get("sender_account_number", ""),
                receiver_account_number=request.form.get("payee_account_number", ""),
                amount=request.form.get("amount", ""),
                description=f"Bill payment: {bill_reference}",
            )
        except TransactionValidationError as error:
            _log_banking_rejected("banking.bill_rejected", _banking_rejection_category(error))
            flash(str(error), "error")
            return redirect(url_for("customer.bills"))
        except TransactionProcessingError:
            _log_banking_rejected("banking.bill_rejected", "processing_error", critical=True)
            flash("The bill payment could not be processed. Please try again.", "error")
            return redirect(url_for("customer.bills"))

        _log_banking_success("banking.bill_success", transaction)
        flash(f"Bill payment completed. Reference: {transaction.reference}", "success")
        return redirect(url_for("customer.transactions"))

    return render_template(
        "customer/bills.html",
        accounts=user_accounts,
        form_token=issue_form_token("bill_payment"),
    )


@customer_bp.get("/transactions")
@roles_required("customer")
def transactions():
    """Show only transactions involving an account owned by the current customer."""
    account_ids = [account.id for account in Account.query.filter_by(user_id=g.current_user.id).all()]
    if not account_ids:
        history = []
    else:
        history = (
            Transaction.query.filter(
                or_(
                    Transaction.sender_account_id.in_(account_ids),
                    Transaction.receiver_account_id.in_(account_ids),
                )
            )
            .order_by(Transaction.created_at.desc())
            .all()
        )
    transaction_rows = [
        {"transaction": transaction, "description": get_transaction_description(transaction)}
        for transaction in history
    ]
    return render_template("customer/transactions.html", transaction_rows=transaction_rows)
