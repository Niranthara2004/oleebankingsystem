"""Stage 6 tests for customer banking operations and transaction safety."""

import base64
from decimal import Decimal
import os
from pathlib import Path
import tempfile
import unittest

from app import create_app
from models.account import Account
from models.extensions import db
from models.transaction import Transaction
from models.user import User
from security.passwords import hash_password
from security.signatures import generate_rsa_key_pair
from services.transactions import get_transaction_description


class BankingTests(unittest.TestCase):
    def setUp(self):
        self.key_directory = tempfile.TemporaryDirectory()
        key_directory = Path(self.key_directory.name)
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-session-secret", "SQLALCHEMY_DATABASE_URI": "sqlite://", "AES_GCM_KEY_BASE64": base64.b64encode(os.urandom(32)).decode("ascii"), "RSA_PRIVATE_KEY_PATH": str(key_directory / "private.pem"), "RSA_PUBLIC_KEY_PATH": str(key_directory / "public.pem"), "RSA_PRIVATE_KEY_PASSPHRASE": "test-private-key-passphrase"})
        self.context = self.app.app_context()
        self.context.push()
        generate_rsa_key_pair()
        db.create_all()

        self.customer = User(full_name="Customer User", email="customer@example.com", password_hash=hash_password("CustomerPassword!2026"), role="customer")
        self.other_customer = User(full_name="Other Customer", email="other@example.com", password_hash=hash_password("OtherPassword!2026"), role="customer")
        db.session.add_all([self.customer, self.other_customer])
        db.session.flush()
        self.customer_account = Account(user_id=self.customer.id, account_number="CUST100001", balance=Decimal("100.00"))
        self.other_account = Account(user_id=self.other_customer.id, account_number="OTHER10001", balance=Decimal("30.00"))
        self.bill_payee = Account(user_id=self.other_customer.id, account_number="BILL100001", balance=Decimal("10.00"))
        db.session.add_all([self.customer_account, self.other_account, self.bill_payee])
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.key_directory.cleanup()

    def login_customer(self):
        response = self.client.post("/auth/login", data={"email": "customer@example.com", "password": "CustomerPassword!2026"})
        self.assertEqual(response.status_code, 302)

    def form_token(self, url, token_name):
        self.assertEqual(self.client.get(url).status_code, 200)
        with self.client.session_transaction() as session:
            return session[token_name]

    def transfer(self, sender, receiver, amount, reference="Transfer payment"):
        token = self.form_token("/customer/transfers", "transfer_form_token")
        return self.client.post("/customer/transfers", data={"form_token": token, "sender_account_number": sender, "receiver_account_number": receiver, "amount": amount, "payment_reference": reference})

    def test_customer_can_view_only_their_own_account(self):
        self.login_customer()
        response = self.client.get("/customer/accounts")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"CUST100001", response.data)
        self.assertNotIn(b"OTHER10001", response.data)

    def test_valid_transfer_updates_balances_and_creates_completed_record(self):
        self.login_customer()
        response = self.transfer("CUST100001", "OTHER10001", "25.50")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.customer_account.balance, Decimal("74.50"))
        self.assertEqual(self.other_account.balance, Decimal("55.50"))
        transaction = Transaction.query.one()
        self.assertEqual(transaction.status, "completed")
        self.assertEqual(transaction.amount, Decimal("25.50"))
        self.assertTrue(transaction.reference)

    def test_replaying_a_form_token_cannot_create_a_second_transfer(self):
        self.login_customer()
        token = self.form_token("/customer/transfers", "transfer_form_token")
        payload = {"form_token": token, "sender_account_number": "CUST100001", "receiver_account_number": "OTHER10001", "amount": "10.00", "payment_reference": "One-time transfer"}
        self.assertEqual(self.client.post("/customer/transfers", data=payload).status_code, 302)
        self.assertEqual(self.client.post("/customer/transfers", data=payload).status_code, 302)
        self.assertEqual(Transaction.query.count(), 1)
        self.assertEqual(self.customer_account.balance, Decimal("90.00"))

    def test_insufficient_balance_is_rejected_without_partial_changes(self):
        self.login_customer()
        response = self.transfer("CUST100001", "OTHER10001", "100.01")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.customer_account.balance, Decimal("100.00"))
        self.assertEqual(self.other_account.balance, Decimal("30.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_zero_and_negative_amounts_are_rejected(self):
        self.login_customer()
        for amount in ("0", "-5"):
            response = self.transfer("CUST100001", "OTHER10001", amount)
            self.assertEqual(response.status_code, 302)
        self.assertEqual(self.customer_account.balance, Decimal("100.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_nonexistent_receiver_is_rejected(self):
        self.login_customer()
        response = self.transfer("CUST100001", "MISSING001", "5.00")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.customer_account.balance, Decimal("100.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_sender_cannot_transfer_to_same_account(self):
        self.login_customer()
        response = self.transfer("CUST100001", "CUST100001", "5.00")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.customer_account.balance, Decimal("100.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_customer_cannot_use_another_users_account_as_sender(self):
        self.login_customer()
        response = self.transfer("OTHER10001", "BILL100001", "5.00")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.other_account.balance, Decimal("30.00"))
        self.assertEqual(self.bill_payee.balance, Decimal("10.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_transaction_history_excludes_other_customers_transactions(self):
        db.session.add(Transaction(reference="other-customer-transaction", sender_account_id=self.other_account.id, receiver_account_id=self.bill_payee.id, amount=Decimal("5.00"), status="completed"))
        db.session.commit()
        self.login_customer()
        response = self.client.get("/customer/transactions")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"other-customer-transaction", response.data)

    def test_bill_payment_validates_and_updates_balances(self):
        self.login_customer()
        token = self.form_token("/customer/bills", "bill_payment_form_token")
        response = self.client.post("/customer/bills", data={"form_token": token, "sender_account_number": "CUST100001", "payee_account_number": "BILL100001", "bill_reference": "Electricity August 2026", "amount": "12.25"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.customer_account.balance, Decimal("87.75"))
        self.assertEqual(self.bill_payee.balance, Decimal("22.25"))
        transaction = Transaction.query.one()
        self.assertNotEqual(transaction.description, "Bill payment: Electricity August 2026")
        self.assertTrue(transaction.description.startswith("v1."))
        self.assertEqual(get_transaction_description(transaction), "Bill payment: Electricity August 2026")

    def test_bill_payment_rejects_invalid_reference_without_changes(self):
        self.login_customer()
        token = self.form_token("/customer/bills", "bill_payment_form_token")
        response = self.client.post("/customer/bills", data={"form_token": token, "sender_account_number": "CUST100001", "payee_account_number": "BILL100001", "bill_reference": "!", "amount": "12.25"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.customer_account.balance, Decimal("100.00"))
        self.assertEqual(Transaction.query.count(), 0)


if __name__ == "__main__":
    unittest.main()
