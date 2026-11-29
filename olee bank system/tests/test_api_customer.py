"""JSON customer banking API tests for the React frontend adapters."""

import base64
from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
import unittest

from app import create_app
from models.account import Account
from models.extensions import db
from models.security_log import SecurityLog
from models.transaction import Transaction
from models.user import User
from security.passwords import hash_password
from security.signatures import generate_rsa_key_pair
from services.transactions import get_transaction_description


CUSTOMER_PASSWORD = "CustomerPassword!2026"
ADMIN_PASSWORD = "AdministratorPassword!2026"
OTHER_PASSWORD = "OtherPassword!2026"
AES_KEY = base64.b64encode(os.urandom(32)).decode("ascii")


class CustomerBankingApiTests(unittest.TestCase):
    def setUp(self):
        self.key_directory = tempfile.TemporaryDirectory()
        key_directory = Path(self.key_directory.name)
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "AES_GCM_KEY_BASE64": AES_KEY,
                "RSA_PRIVATE_KEY_PATH": str(key_directory / "private.pem"),
                "RSA_PUBLIC_KEY_PATH": str(key_directory / "public.pem"),
                "RSA_PRIVATE_KEY_PASSPHRASE": "test-private-key-passphrase",
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        generate_rsa_key_pair()
        db.create_all()

        self.customer = User(
            full_name="Customer User",
            email="customer@example.com",
            password_hash=hash_password(CUSTOMER_PASSWORD),
            role="customer",
        )
        self.other_customer = User(
            full_name="Other Customer",
            email="other@example.com",
            password_hash=hash_password(OTHER_PASSWORD),
            role="customer",
        )
        self.admin = User(
            full_name="Administrator User",
            email="admin@example.com",
            password_hash=hash_password(ADMIN_PASSWORD),
            role="administrator",
        )
        db.session.add_all([self.customer, self.other_customer, self.admin])
        db.session.flush()
        self.customer_account = Account(
            user_id=self.customer.id, account_number="CUST100001", balance=Decimal("100.00")
        )
        self.other_account = Account(
            user_id=self.other_customer.id, account_number="OTHER10001", balance=Decimal("30.00")
        )
        self.bill_payee = Account(
            user_id=self.other_customer.id, account_number="BILL100001", balance=Decimal("10.00")
        )
        db.session.add_all([self.customer_account, self.other_account, self.bill_payee])
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.key_directory.cleanup()

    def login(self, email="customer@example.com", password=CUSTOMER_PASSWORD):
        response = self.client.post("/auth/login", data={"email": email, "password": password})
        self.assertEqual(response.status_code, 302)

    def login_admin(self):
        self.login("admin@example.com", ADMIN_PASSWORD)

    def payload(self, response):
        return response.get_json()

    def assert_no_secrets(self, value):
        text = value if isinstance(value, str) else json.dumps(value, default=str)
        self.assertNotIn(CUSTOMER_PASSWORD, text)
        self.assertNotIn(ADMIN_PASSWORD, text)
        self.assertNotIn("password_hash", text)
        self.assertNotIn("$argon2id$", text)
        self.assertNotIn("SECRET_KEY", text)
        self.assertNotIn("test-session-secret", text)
        self.assertNotIn(AES_KEY, text)
        self.assertNotIn("BEGIN", text)
        self.assertNotIn("PRIVATE KEY", text)
        self.assertNotIn("Traceback", text)
        self.assertNotIn("sqlalchemy", text.lower())
        self._assert_no_secret_keys(value)

    def _assert_no_secret_keys(self, value):
        if isinstance(value, dict):
            lowered = {str(key).lower() for key in value}
            self.assertTrue(lowered.isdisjoint({"password", "password_hash", "signature"}))
            for item in value.values():
                self._assert_no_secret_keys(item)
        elif isinstance(value, list):
            for item in value:
                self._assert_no_secret_keys(item)

    def transfer_token(self):
        response = self.client.get("/api/customer/transfers")
        self.assertEqual(response.status_code, 200)
        payload = self.payload(response)
        self.assert_no_secrets(payload)
        return payload["form_token"]

    def bill_token(self):
        response = self.client.get("/api/customer/bills")
        self.assertEqual(response.status_code, 200)
        return self.payload(response)["form_token"]

    def transfer(self, sender, receiver, amount, reference="Transfer payment", token=None):
        if token is None:
            token = self.transfer_token()
        return self.client.post(
            "/api/customer/transfers",
            data={
                "form_token": token,
                "sender_account_number": sender,
                "receiver_account_number": receiver,
                "amount": amount,
                "payment_reference": reference,
            },
        )

    def pay_bill(self, sender, payee, amount, bill_reference="Electricity August 2026", token=None):
        if token is None:
            token = self.bill_token()
        return self.client.post(
            "/api/customer/bills",
            data={
                "form_token": token,
                "sender_account_number": sender,
                "payee_account_number": payee,
                "bill_reference": bill_reference,
                "amount": amount,
            },
        )

    def test_unauthenticated_customer_api_access_returns_401(self):
        for path in (
            "/api/customer/dashboard",
            "/api/customer/accounts",
            "/api/customer/transfers",
            "/api/customer/bills",
            "/api/customer/transactions",
        ):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 401)
            payload = self.payload(response)
            self.assertFalse(payload["authenticated"])
            self.assert_no_secrets(payload)

    def test_customer_account_visibility(self):
        self.login()
        response = self.client.get("/api/customer/accounts")
        self.assertEqual(response.status_code, 200)
        payload = self.payload(response)
        numbers = [account["account_number"] for account in payload["accounts"]]
        self.assertEqual(numbers, ["CUST100001"])
        self.assertEqual(payload["accounts"][0]["balance"], "100.00")
        self.assertEqual(payload["accounts"][0]["status"], "active")
        self.assertNotIn("id", payload["accounts"][0])
        self.assertNotIn("user_id", payload["accounts"][0])
        self.assert_no_secrets(payload)

    def test_customer_cannot_access_another_users_account(self):
        self.login()
        payload = self.payload(self.client.get("/api/customer/accounts"))
        serialized = json.dumps(payload)
        self.assertNotIn("OTHER10001", serialized)
        self.assertNotIn("BILL100001", serialized)
        dashboard = self.payload(self.client.get("/api/customer/dashboard"))
        self.assertNotIn("OTHER10001", json.dumps(dashboard))

    def test_customer_transaction_history_privacy(self):
        db.session.add(
            Transaction(
                reference="other-customer-transaction",
                sender_account_id=self.other_account.id,
                receiver_account_id=self.bill_payee.id,
                amount=Decimal("5.00"),
                status="completed",
            )
        )
        db.session.commit()
        self.login()
        payload = self.payload(self.client.get("/api/customer/transactions"))
        self.assertEqual(payload["transactions"], [])
        self.assertNotIn("other-customer-transaction", json.dumps(payload))

    def test_successful_transfer(self):
        self.login()
        response = self.transfer("CUST100001", "OTHER10001", "25.50")
        self.assertEqual(response.status_code, 200)
        payload = self.payload(response)
        self.assertIn("Transfer completed", payload["message"])
        self.assertEqual(payload["transaction"]["amount"], "25.50")
        self.assertEqual(payload["transaction"]["status"], "completed")
        self.assertEqual(payload["transaction"]["sender_account_number"], "CUST100001")
        self.assertEqual(payload["transaction"]["receiver_account_number"], "OTHER10001")
        self.assertNotIn("description", payload["transaction"])
        self.assert_no_secrets(payload)
        self.assertEqual(self.customer_account.balance, Decimal("74.50"))
        self.assertEqual(self.other_account.balance, Decimal("55.50"))
        self.assertEqual(Transaction.query.count(), 1)

    def test_successful_bill_payment(self):
        self.login()
        response = self.pay_bill("CUST100001", "BILL100001", "12.25")
        self.assertEqual(response.status_code, 200)
        payload = self.payload(response)
        self.assertIn("Bill payment completed", payload["message"])
        self.assert_no_secrets(payload)
        self.assertEqual(self.customer_account.balance, Decimal("87.75"))
        self.assertEqual(self.bill_payee.balance, Decimal("22.25"))
        transaction = Transaction.query.one()
        self.assertEqual(get_transaction_description(transaction), "Bill payment: Electricity August 2026")
        self.assertEqual(SecurityLog.query.filter_by(event_type="banking.bill_success").count(), 1)

    def test_insufficient_funds(self):
        self.login()
        response = self.transfer("CUST100001", "OTHER10001", "100.01")
        self.assertEqual(response.status_code, 400)
        payload = self.payload(response)
        self.assertEqual(payload["category"], "insufficient_funds")
        self.assertEqual(payload["error"], "Insufficient available balance.")
        self.assert_no_secrets(payload)
        self.assertEqual(self.customer_account.balance, Decimal("100.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_invalid_amount(self):
        self.login()
        for amount in ("0", "-5", "abc"):
            response = self.transfer("CUST100001", "OTHER10001", amount)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(self.payload(response)["category"], "invalid_input")
        self.assertEqual(self.customer_account.balance, Decimal("100.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_self_transfer(self):
        self.login()
        response = self.transfer("CUST100001", "CUST100001", "5.00")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.payload(response)["category"], "invalid_input")
        self.assertEqual(Transaction.query.count(), 0)

    def test_invalid_receiver(self):
        self.login()
        response = self.transfer("CUST100001", "MISSING001", "5.00")
        self.assertEqual(response.status_code, 400)
        payload = self.payload(response)
        self.assertEqual(payload["category"], "invalid_input")
        self.assertEqual(payload["error"], "The receiver account is not available.")
        self.assertEqual(Transaction.query.count(), 0)

    def test_unauthorized_sender(self):
        self.login()
        response = self.transfer("OTHER10001", "BILL100001", "5.00")
        self.assertEqual(response.status_code, 400)
        payload = self.payload(response)
        self.assertEqual(payload["error"], "The selected sender account is not available.")
        self.assertEqual(self.other_account.balance, Decimal("30.00"))
        self.assertEqual(self.bill_payee.balance, Decimal("10.00"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_invalid_expired_form_token(self):
        self.login()
        response = self.transfer("CUST100001", "OTHER10001", "5.00", token="not-a-real-token")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.payload(response)["category"], "expired_form_token")
        self.assertEqual(Transaction.query.count(), 0)

    def test_duplicate_form_token_submission(self):
        self.login()
        token = self.transfer_token()
        first = self.transfer("CUST100001", "OTHER10001", "10.00", token=token)
        second = self.transfer("CUST100001", "OTHER10001", "10.00", token=token)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(self.payload(second)["category"], "expired_form_token")
        self.assertEqual(Transaction.query.count(), 1)
        self.assertEqual(self.customer_account.balance, Decimal("90.00"))

    def test_json_body_does_not_create_a_transfer(self):
        self.login()
        token = self.transfer_token()
        response = self.client.post(
            "/api/customer/transfers",
            json={
                "form_token": token,
                "sender_account_number": "CUST100001",
                "receiver_account_number": "OTHER10001",
                "amount": "5.00",
                "payment_reference": "JSON body",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.payload(response)["category"], "expired_form_token")
        self.assertEqual(Transaction.query.count(), 0)

    def test_successful_api_banking_operation_produces_existing_audit_event(self):
        self.login()
        response = self.transfer("CUST100001", "OTHER10001", "12.50")
        self.assertEqual(response.status_code, 200)
        transaction = Transaction.query.one()
        events = SecurityLog.query.filter_by(event_type="banking.transfer_success").all()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "info")
        self.assertIn(f"reference={transaction.reference}", events[0].details)
        self.assertIn("path=/api/customer/transfers", events[0].details)
        self.assertNotIn(CUSTOMER_PASSWORD, events[0].details or "")

    def test_rejected_api_banking_operation_produces_existing_audit_event(self):
        self.login()
        response = self.transfer("CUST100001", "OTHER10001", "100.01")
        self.assertEqual(response.status_code, 400)
        events = SecurityLog.query.filter_by(event_type="banking.transfer_rejected").all()
        self.assertEqual(len(events), 1)
        self.assertTrue(events[0].details.startswith("insufficient_funds"))
        self.assertEqual(events[0].severity, "warning")

    def test_transaction_description_remains_encrypted_at_rest(self):
        self.login()
        self.transfer("CUST100001", "OTHER10001", "8.00", reference="Private family support")
        transaction = Transaction.query.one()
        self.assertNotEqual(transaction.description, "Private family support")
        self.assertTrue(transaction.description.startswith("v1."))
        history = self.payload(self.client.get("/api/customer/transactions"))
        self.assertEqual(history["transactions"][0]["description"], "Private family support")
        self.assertNotIn(transaction.description, json.dumps(history))
        self.assert_no_secrets(history)

    def test_rsa_signature_is_still_created(self):
        self.login()
        payload = self.payload(self.transfer("CUST100001", "OTHER10001", "4.00"))
        transaction = Transaction.query.one()
        self.assertIsNotNone(transaction.signature)
        self.assertGreater(len(transaction.signature), 0)
        self.assertNotIn("signature", payload["transaction"])

    def test_wrong_role_access_returns_403(self):
        self.login_admin()
        response = self.client.get("/api/customer/accounts")
        self.assertEqual(response.status_code, 403)
        payload = self.payload(response)
        self.assertEqual(payload["error"], "You do not have permission to access this resource.")
        self.assert_no_secrets(payload)
        denied = SecurityLog.query.filter_by(event_type="access.denied").all()
        self.assertEqual(len(denied), 1)
        self.assertEqual(denied[0].details, "/api/customer/accounts")

    def test_dashboard_returns_backend_summary_without_other_accounts(self):
        self.login()
        payload = self.payload(self.client.get("/api/customer/dashboard"))
        self.assertEqual(payload["customer"]["full_name"], "Customer User")
        self.assertEqual(payload["summary"]["account_count"], 1)
        self.assertEqual(payload["summary"]["total_balance"], "100.00")
        self.assertEqual(len(payload["accounts"]), 1)
        self.assertEqual(payload["recent_transactions"], [])
        self.assert_no_secrets(payload)

    def test_html_customer_routes_remain_available(self):
        self.login()
        self.assertEqual(self.client.get("/customer/accounts").status_code, 200)
        form_page = self.client.get("/customer/transfers")
        self.assertEqual(form_page.status_code, 200)
        with self.client.session_transaction() as session:
            token = session["transfer_form_token"]
        html_transfer = self.client.post(
            "/customer/transfers",
            data={
                "form_token": token,
                "sender_account_number": "CUST100001",
                "receiver_account_number": "OTHER10001",
                "amount": "1.00",
                "payment_reference": "HTML still works",
            },
        )
        self.assertEqual(html_transfer.status_code, 302)


if __name__ == "__main__":
    unittest.main()
