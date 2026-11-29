"""Developer-only demo customers and accounts for the local university prototype.

This module is not an HTTP route and does not change authentication, RBAC,
payments, encryption, signatures, IDS, or audit behaviour. It never inserts
transaction or security-log rows. Live transfers and bills during a demonstration
must go through process_account_payment() so AES-256-GCM and RSA signatures are
created by the existing payment path.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import os

from flask import current_app

from models.account import Account
from models.extensions import db
from models.user import User
from security.mariadb_tls import is_sqlite_uri
from security.passwords import hash_password
from security.validation import is_valid_email


EXPECTED_DATABASE_NAME = "olee_securebank"
# Documented in database/README.md. Hashed with Argon2id before storage. Never logged.
DEFAULT_DEMO_PASSWORD = "DemoCustomer!2026"
DEMO_PASSWORD_ENV = "DEMO_SEED_PASSWORD"

DEMO_CUSTOMERS = (
    {
        "email": "demo.customer1@example.local",
        "full_name": "Demo Customer One",
    },
    {
        "email": "demo.customer2@example.local",
        "full_name": "Demo Customer Two",
    },
)

DEMO_ACCOUNTS = (
    {
        "email": "demo.customer1@example.local",
        "account_number": "DEMOC1CURR01",
        "account_type": "current",
        "balance": Decimal("1500.00"),
    },
    {
        "email": "demo.customer1@example.local",
        "account_number": "DEMOC1SAVE01",
        "account_type": "savings",
        "balance": Decimal("350.00"),
    },
    {
        "email": "demo.customer2@example.local",
        "account_number": "DEMOC2CURR01",
        "account_type": "current",
        "balance": Decimal("250.00"),
    },
    {
        "email": "demo.customer2@example.local",
        "account_number": "DEMOBILL001",
        "account_type": "current",
        "balance": Decimal("25.00"),
    },
)


class DemoSeedError(Exception):
    """A safe refusal to seed demo data."""


@dataclass
class DemoSeedResult:
    created_user_emails: list[str] = field(default_factory=list)
    reused_user_emails: list[str] = field(default_factory=list)
    created_account_numbers: list[str] = field(default_factory=list)
    reused_account_numbers: list[str] = field(default_factory=list)

    @property
    def created_anything(self) -> bool:
        return bool(self.created_user_emails or self.created_account_numbers)


def demo_password() -> str:
    """Return the documented demo password, or DEMO_SEED_PASSWORD when set."""
    override = os.getenv(DEMO_PASSWORD_ENV, "").strip()
    if override:
        return override
    return DEFAULT_DEMO_PASSWORD


def assert_database_is_safe(*, allow_unexpected: bool = False) -> None:
    """Refuse to seed anything other than the local demo database unless overridden."""
    if current_app.config.get("TESTING"):
        return
    uri = current_app.config.get("SQLALCHEMY_DATABASE_URI")
    if is_sqlite_uri(uri):
        return
    name = current_app.config.get("DB_NAME")
    if name == EXPECTED_DATABASE_NAME:
        return
    if allow_unexpected:
        return
    raise DemoSeedError(
        f"Refusing to seed database {name!r}. Expected {EXPECTED_DATABASE_NAME!r}. "
        "Pass --allow-unexpected-database only for a controlled local override."
    )


def _ensure_customer(spec: dict, password: str, result: DemoSeedResult) -> User:
    email = spec["email"].strip().lower()
    if not is_valid_email(email):
        raise DemoSeedError("A demo customer email is invalid.")
    existing = User.query.filter_by(email=email).one_or_none()
    if existing is not None:
        if existing.role != "customer":
            raise DemoSeedError(f"Existing user {email} is not a customer and will not be modified.")
        result.reused_user_emails.append(email)
        return existing
    user = User(
        full_name=spec["full_name"],
        email=email,
        password_hash=hash_password(password),
        role="customer",
        is_active=True,
    )
    db.session.add(user)
    db.session.flush()
    result.created_user_emails.append(email)
    return user


def _ensure_account(spec: dict, owner: User, result: DemoSeedResult) -> None:
    number = spec["account_number"].strip().upper()
    existing = Account.query.filter_by(account_number=number).one_or_none()
    if existing is not None:
        if existing.user_id != owner.id:
            raise DemoSeedError(f"Account {number} already belongs to another user and will not be modified.")
        result.reused_account_numbers.append(number)
        return
    account = Account(
        user_id=owner.id,
        account_number=number,
        account_type=spec["account_type"],
        balance=spec["balance"],
        is_active=True,
    )
    db.session.add(account)
    result.created_account_numbers.append(number)


def seed_demo_data(*, allow_unexpected_database: bool = False) -> DemoSeedResult:
    """Create missing demo customers and accounts. Existing rows are left unchanged."""
    assert_database_is_safe(allow_unexpected=allow_unexpected_database)
    password = demo_password()
    if not password or len(password) > 1024:
        raise DemoSeedError("The demo password is not usable.")

    result = DemoSeedResult()
    owners: dict[str, User] = {}
    for spec in DEMO_CUSTOMERS:
        owners[spec["email"]] = _ensure_customer(spec, password, result)
    for spec in DEMO_ACCOUNTS:
        _ensure_account(spec, owners[spec["email"]], result)
    db.session.commit()
    return result
