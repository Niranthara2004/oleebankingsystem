"""Additive JSON customer banking adapters for the React frontend.

HTML routes in routes/customer.py remain unchanged. These endpoints reuse the
existing RBAC decorator, form tokens, process_account_payment(), AES-GCM
decryption helper, and banking audit events.
"""

from decimal import Decimal

from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from models.account import Account
from models.transaction import Transaction
from routes.customer import (
    _banking_rejection_category,
    _log_banking_rejected,
    _log_banking_success,
)
from security.form_tokens import consume_form_token, issue_form_token
from security.rbac import get_authenticated_user, roles_required
from services.transactions import (
    TransactionProcessingError,
    TransactionValidationError,
    get_transaction_description,
    process_account_payment,
    validate_payment_reference,
)


api_customer_bp = Blueprint("api_customer", __name__, url_prefix="/api/customer")

EXPIRED_FORM_TOKEN_MESSAGE = "This form has expired or was already submitted. Please try again."
TRANSFER_PROCESSING_MESSAGE = "The transfer could not be processed. Please try again."
BILL_PROCESSING_MESSAGE = "The bill payment could not be processed. Please try again."
GENERIC_SERVER_ERROR = "The request could not be completed."


@api_customer_bp.before_request
def require_authenticated_session():
    """Return JSON 401 for API calls before HTML login redirects apply."""
    if get_authenticated_user() is None:
        return jsonify({"authenticated": False, "error": "Authentication required."}), 401
    return None


def _form_text(name: str) -> str:
    return request.form.get(name, "")


def _error(message: str, status: int, category: str):
    return jsonify({"error": message, "category": category}), status


def _money(value) -> str:
    return f"{Decimal(value):.2f}"


def _public_account(account: Account) -> dict:
    return {
        "account_number": account.account_number,
        "account_type": account.account_type,
        "balance": _money(account.balance),
        "status": "active" if account.is_active else "inactive",
    }


def _owned_accounts():
    return (
        Account.query.filter_by(user_id=g.current_user.id)
        .order_by(Account.account_number)
        .all()
    )


def _active_accounts():
    return (
        Account.query.filter_by(user_id=g.current_user.id, is_active=True)
        .order_by(Account.account_number)
        .all()
    )


def _customer_history(account_ids: list[int]):
    if not account_ids:
        return []
    return (
        Transaction.query.filter(
            or_(
                Transaction.sender_account_id.in_(account_ids),
                Transaction.receiver_account_id.in_(account_ids),
            )
        )
        .order_by(Transaction.created_at.desc())
        .all()
    )


def _transaction_type(transaction: Transaction, owned_ids: set[int], description: str) -> str:
    if description.startswith("Bill payment:"):
        return "bill_payment"
    if transaction.sender_account_id in owned_ids:
        return "transfer"
    return "incoming"


def _public_transaction(transaction: Transaction, owned_ids: set[int]) -> dict:
    description = get_transaction_description(transaction)
    return {
        "reference": transaction.reference,
        "description": description,
        "amount": _money(transaction.amount),
        "status": transaction.status,
        "created_at": transaction.created_at.isoformat(timespec="seconds"),
        "sender_account_number": transaction.sender_account.account_number,
        "receiver_account_number": transaction.receiver_account.account_number,
        "type": _transaction_type(transaction, owned_ids, description),
    }


def _safe_transaction_receipt(transaction: Transaction) -> dict:
    return {
        "reference": transaction.reference,
        "amount": _money(transaction.amount),
        "status": transaction.status,
        "sender_account_number": transaction.sender_account.account_number,
        "receiver_account_number": transaction.receiver_account.account_number,
    }


@api_customer_bp.get("/dashboard")
@roles_required("customer")
def dashboard():
    """Return the signed-in customer's accounts and a short activity summary."""
    accounts = _owned_accounts()
    owned_ids = {account.id for account in accounts}
    history = [_public_transaction(item, owned_ids) for item in _customer_history(list(owned_ids))[:5]]
    total_balance = sum((Decimal(account.balance) for account in accounts), Decimal("0.00"))
    return jsonify(
        {
            "customer": {
                "full_name": g.current_user.full_name,
                "email": g.current_user.email,
            },
            "accounts": [_public_account(account) for account in accounts],
            "recent_transactions": history,
            "summary": {
                "account_count": len(accounts),
                "total_balance": _money(total_balance),
            },
        }
    )


@api_customer_bp.get("/accounts")
@roles_required("customer")
def accounts():
    """Return only accounts owned by the authenticated customer."""
    return jsonify({"accounts": [_public_account(account) for account in _owned_accounts()]})


@api_customer_bp.get("/transfers")
@roles_required("customer")
def transfer_form():
    """Issue the existing one-time transfer token and list active sender accounts."""
    return jsonify(
        {
            "accounts": [_public_account(account) for account in _active_accounts()],
            "form_token": issue_form_token("transfer"),
        }
    )


@api_customer_bp.post("/transfers")
@roles_required("customer")
def create_transfer():
    """Consume the transfer form token and reuse process_account_payment()."""
    if not consume_form_token("transfer", _form_text("form_token")):
        _log_banking_rejected("banking.transfer_rejected", "expired_form_token")
        return _error(EXPIRED_FORM_TOKEN_MESSAGE, 400, "expired_form_token")
    try:
        transaction = process_account_payment(
            user_id=g.current_user.id,
            sender_account_number=_form_text("sender_account_number"),
            receiver_account_number=_form_text("receiver_account_number"),
            amount=_form_text("amount"),
            description=_form_text("payment_reference"),
        )
    except TransactionValidationError as error:
        _log_banking_rejected("banking.transfer_rejected", _banking_rejection_category(error))
        return _error(str(error), 400, _banking_rejection_category(error))
    except TransactionProcessingError:
        _log_banking_rejected("banking.transfer_rejected", "processing_error", critical=True)
        return _error(TRANSFER_PROCESSING_MESSAGE, 500, "processing_error")

    _log_banking_success("banking.transfer_success", transaction)
    return jsonify(
        {
            "message": f"Transfer completed. Reference: {transaction.reference}",
            "transaction": _safe_transaction_receipt(transaction),
        }
    )


@api_customer_bp.get("/bills")
@roles_required("customer")
def bill_form():
    """Issue the existing one-time bill-payment token and list active payer accounts."""
    return jsonify(
        {
            "accounts": [_public_account(account) for account in _active_accounts()],
            "form_token": issue_form_token("bill_payment"),
        }
    )


@api_customer_bp.post("/bills")
@roles_required("customer")
def create_bill_payment():
    """Consume the bill form token and reuse process_account_payment()."""
    if not consume_form_token("bill_payment", _form_text("form_token")):
        _log_banking_rejected("banking.bill_rejected", "expired_form_token")
        return _error(EXPIRED_FORM_TOKEN_MESSAGE, 400, "expired_form_token")
    try:
        bill_reference = validate_payment_reference(_form_text("bill_reference"), "bill/payee reference")
        transaction = process_account_payment(
            user_id=g.current_user.id,
            sender_account_number=_form_text("sender_account_number"),
            receiver_account_number=_form_text("payee_account_number"),
            amount=_form_text("amount"),
            description=f"Bill payment: {bill_reference}",
        )
    except TransactionValidationError as error:
        _log_banking_rejected("banking.bill_rejected", _banking_rejection_category(error))
        return _error(str(error), 400, _banking_rejection_category(error))
    except TransactionProcessingError:
        _log_banking_rejected("banking.bill_rejected", "processing_error", critical=True)
        return _error(BILL_PROCESSING_MESSAGE, 500, "processing_error")

    _log_banking_success("banking.bill_success", transaction)
    return jsonify(
        {
            "message": f"Bill payment completed. Reference: {transaction.reference}",
            "transaction": _safe_transaction_receipt(transaction),
        }
    )


@api_customer_bp.get("/transactions")
@roles_required("customer")
def transactions():
    """Return decrypted history for accounts owned by the authenticated customer."""
    accounts = _owned_accounts()
    owned_ids = {account.id for account in accounts}
    history = [_public_transaction(item, owned_ids) for item in _customer_history(list(owned_ids))]
    return jsonify({"transactions": history})
