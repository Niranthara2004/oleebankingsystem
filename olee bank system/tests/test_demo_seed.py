"""Tests for the developer-only demo seed CLI.

Uses an isolated SQLite database. Does not connect to live MariaDB.
"""

from decimal import Decimal
import inspect
import os
import unittest

from app import create_app
from models.account import Account
from models.extensions import db
from models.security_log import SecurityLog
from models.transaction import Transaction
from models.user import User
from security.passwords import hash_password, verify_password
from services import demo_seed as demo_seed_module
from services.demo_seed import (
    DEFAULT_DEMO_PASSWORD,
    DEMO_ACCOUNTS,
    DemoSeedError,
    assert_database_is_safe,
    seed_demo_data,
)


class DemoSeedTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "DB_NAME": "olee_securebank",
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.runner = self.app.test_cli_runner()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_command_succeeds_in_isolated_test_db(self):
        result = self.runner.invoke(args=["seed-demo", "--yes"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(User.query.filter_by(role="customer").count(), 2)
        self.assertEqual(Account.query.count(), 4)

    def test_running_twice_does_not_duplicate_records(self):
        first = self.runner.invoke(args=["seed-demo", "--yes"])
        second = self.runner.invoke(args=["seed-demo", "--yes"])
        self.assertEqual(first.exit_code, 0, first.output)
        self.assertEqual(second.exit_code, 0, second.output)
        self.assertEqual(User.query.count(), 2)
        self.assertEqual(Account.query.count(), 4)
        self.assertIn("Reused demo customers", second.output)
        self.assertIn("No rows were changed", second.output)

    def test_seeded_roles_are_customer(self):
        seed_demo_data()
        roles = {user.role for user in User.query.all()}
        self.assertEqual(roles, {"customer"})

    def test_passwords_are_stored_as_argon2id_hashes(self):
        seed_demo_data()
        for user in User.query.all():
            self.assertTrue(user.password_hash.startswith("$argon2id$"))
            self.assertNotEqual(user.password_hash, DEFAULT_DEMO_PASSWORD)
            self.assertNotIn(DEFAULT_DEMO_PASSWORD, user.password_hash)
            self.assertTrue(verify_password(user.password_hash, DEFAULT_DEMO_PASSWORD))

    def test_does_not_create_an_administrator(self):
        seed_demo_data()
        self.assertEqual(User.query.filter_by(role="administrator").count(), 0)
        self.assertIsNone(User.query.filter_by(email="admin@oleesecurebank.local").one_or_none())

    def test_existing_records_are_not_overwritten(self):
        original = User(
            full_name="Keep Original Name",
            email="demo.customer1@example.local",
            password_hash=hash_password("OriginalPassword!2026"),
            role="customer",
        )
        db.session.add(original)
        db.session.flush()
        existing_account = Account(
            user_id=original.id,
            account_number="DEMOC1CURR01",
            account_type="current",
            balance=Decimal("9.99"),
        )
        db.session.add(existing_account)
        db.session.commit()

        seed_demo_data()
        user = User.query.filter_by(email="demo.customer1@example.local").one()
        self.assertEqual(user.full_name, "Keep Original Name")
        self.assertTrue(verify_password(user.password_hash, "OriginalPassword!2026"))
        self.assertFalse(verify_password(user.password_hash, DEFAULT_DEMO_PASSWORD))
        account = Account.query.filter_by(account_number="DEMOC1CURR01").one()
        self.assertEqual(account.balance, Decimal("9.99"))

    def test_output_does_not_print_secrets(self):
        result = self.runner.invoke(args=["seed-demo", "--yes"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertNotIn(DEFAULT_DEMO_PASSWORD, result.output)
        self.assertNotIn("$argon2id$", result.output)
        self.assertNotIn("BEGIN PRIVATE KEY", result.output)
        self.assertNotIn("password_hash", result.output)

    def test_refuses_unexpected_database_name(self):
        other = create_app(
            {
                "TESTING": False,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "mysql+pymysql://olee_app@127.0.0.1/otherdb",
                "DB_NAME": "otherdb",
                "MARIADB_SSL_CA": None,
            }
        )
        with other.app_context():
            with self.assertRaises(DemoSeedError):
                assert_database_is_safe(allow_unexpected=False)
            assert_database_is_safe(allow_unexpected=True)

    def test_no_http_route_exposes_the_seed(self):
        client = self.app.test_client()
        before_users = User.query.count()
        for path in ("/seed-demo", "/api/seed-demo", "/admin/seed-demo"):
            get_response = client.get(path)
            post_response = client.post(path)
            self.assertNotIn(b"Created demo customers", get_response.data)
            self.assertNotIn(b"Created demo customers", post_response.data)
            self.assertFalse(get_response.is_json)
            self.assertNotEqual(post_response.status_code, 200)
        self.assertEqual(User.query.count(), before_users)

    def test_does_not_create_transactions_or_security_logs(self):
        seed_demo_data()
        self.assertEqual(Transaction.query.count(), 0)
        self.assertEqual(SecurityLog.query.count(), 0)

    def test_seed_module_does_not_bypass_the_payment_service(self):
        source = inspect.getsource(demo_seed_module)
        self.assertNotIn("from services.transactions", source)
        self.assertNotIn("encrypt_text(", source)
        self.assertNotIn("sign_transaction(", source)
        self.assertNotIn("Transaction(", source)

    def test_confirmation_is_required_without_yes(self):
        result = self.runner.invoke(args=["seed-demo"], input="n\n")
        self.assertNotEqual(result.exit_code, 0)
        self.assertEqual(User.query.count(), 0)

    def test_demo_accounts_use_the_account_model(self):
        seed_demo_data()
        numbers = {account.account_number for account in Account.query.all()}
        expected = {spec["account_number"] for spec in DEMO_ACCOUNTS}
        self.assertEqual(numbers, expected)
        savings = Account.query.filter_by(account_number="DEMOC1SAVE01").one()
        self.assertEqual(savings.account_type, "savings")
        self.assertEqual(savings.balance, Decimal("350.00"))

    def test_environment_password_override_is_hashed(self):
        previous = os.environ.get("DEMO_SEED_PASSWORD")
        os.environ["DEMO_SEED_PASSWORD"] = "OverridePassword!2026"
        try:
            seed_demo_data()
            user = User.query.filter_by(email="demo.customer1@example.local").one()
            self.assertTrue(user.password_hash.startswith("$argon2id$"))
            self.assertTrue(verify_password(user.password_hash, "OverridePassword!2026"))
            self.assertNotIn("OverridePassword!2026", user.password_hash)
        finally:
            if previous is None:
                os.environ.pop("DEMO_SEED_PASSWORD", None)
            else:
                os.environ["DEMO_SEED_PASSWORD"] = previous
