"""Atomic transfer and bill-payment processing for Stage 6."""

import re
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from models.account import Account
from models.extensions import db
from models.transaction import Transaction
from security.encryption import EncryptionError, decrypt_text, encrypt_text
from security.signatures import SignatureError, sign_transaction


ACCOUNT_NUMBER_PATTERN = re.compile(r"^[A-Z0-9]{6,20}$")
PAYMENT_REFERENCE_PATTERN = re.compile(r"^[A-Za-z0-9 .:/-]{3,100}$")


class TransactionValidationError(Exception):
    """A safe, expected rejection of a requested banking operation."""


class TransactionProcessingError(Exception):
    """An unexpected database failure while processing a banking operation."""


def normalize_account_number(value: str) -> str:
    """Validate and normalize an account number received from a form."""
    account_number = value.strip().upper()
    if not ACCOUNT_NUMBER_PATTERN.fullmatch(account_number):
        raise TransactionValidationError("Enter a valid account number.")
    return account_number


def parse_amount(value: str) -> Decimal:
    """Validate a positive monetary amount with no more than two decimal places."""
    try:
        amount = Decimal(value.strip())
    except (InvalidOperation, AttributeError):
        raise TransactionValidationError("Enter a valid monetary amount.") from None

    if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2:
        raise TransactionValidationError("Amount must be greater than zero with at most two decimal places.")
    return amount


def validate_payment_reference(value: str, field_name: str) -> str:
    """Validate an optional transfer note or required bill/payment reference."""
    reference = value.strip()
    if not PAYMENT_REFERENCE_PATTERN.fullmatch(reference):
        raise TransactionValidationError(f"Enter a valid {field_name}.")
    return reference


def get_transaction_description(transaction: Transaction) -> str:
    """Return a transaction description without exposing encrypted data or crypto errors."""
    if not transaction.description:
        return ""
    try:
        return decrypt_text(transaction.description)
    except EncryptionError:
        return "Protected transaction detail unavailable."


def process_account_payment(
    *,
    user_id: int,
    sender_account_number: str,
    receiver_account_number: str,
    amount: str,
    description: str,
) -> Transaction:
    """Atomically debit one owned account, credit another, and record the transaction."""
    sender_number = normalize_account_number(sender_account_number)
    receiver_number = normalize_account_number(receiver_account_number)
    payment_amount = parse_amount(amount)
    payment_description = validate_payment_reference(description, "payment reference")

    if sender_number == receiver_number:
        raise TransactionValidationError("The sender and receiver accounts must be different.")

    try:
        encrypted_description = encrypt_text(payment_description)
        # `FOR UPDATE` serializes balance updates on MariaDB; it is harmless in SQLite tests.
        locked_accounts = db.session.execute(
            select(Account)
            .where(Account.account_number.in_([sender_number, receiver_number]))
            .order_by(Account.id)
            .with_for_update()
        ).scalars().all()
        accounts_by_number = {account.account_number: account for account in locked_accounts}
        sender = accounts_by_number.get(sender_number)
        receiver = accounts_by_number.get(receiver_number)

        if sender is None or sender.user_id != user_id or not sender.is_active:
            raise TransactionValidationError("The selected sender account is not available.")
        if receiver is None or not receiver.is_active:
            raise TransactionValidationError("The receiver account is not available.")
        if Decimal(sender.balance) < payment_amount:
            raise TransactionValidationError("Insufficient available balance.")

        sender.balance = Decimal(sender.balance) - payment_amount
        receiver.balance = Decimal(receiver.balance) + payment_amount
        transaction = Transaction(
            reference=str(uuid4()),
            sender_account_id=sender.id,
            receiver_account_id=receiver.id,
            amount=payment_amount,
            description=encrypted_description,
            status="completed",
        )
        db.session.add(transaction)
        # Flush assigns timestamps/identifiers before canonical data is signed.
        db.session.flush()
        transaction.signature = sign_transaction(transaction)
        # One commit contains both balance changes and the transaction record.
        db.session.commit()
        return transaction
    except TransactionValidationError:
        db.session.rollback()
        raise
    except EncryptionError as error:
        db.session.rollback()
        raise TransactionProcessingError("The payment could not be processed. Please try again.") from error
    except SignatureError as error:
        db.session.rollback()
        raise TransactionProcessingError("The payment could not be processed. Please try again.") from error
    except SQLAlchemyError as error:
        db.session.rollback()
        raise TransactionProcessingError("The payment could not be processed. Please try again.") from error
    except Exception as error:
        # Preserve all-or-nothing behaviour even for an unexpected processing failure.
        db.session.rollback()
        raise TransactionProcessingError("The payment could not be processed. Please try again.") from error
