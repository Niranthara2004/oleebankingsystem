"""Stage 10C security audit logging tests."""

import base64
from decimal import Decimal
import os
from pathlib import Path
import tempfile
from unittest.mock import patch
import unittest

from app import create_app
from models.account import Account
from models.extensions import db
from models.security_log import SecurityLog
from models.transaction import Transaction
from models.user import User
from security.passwords import hash_password
from security.signatures import generate_rsa_key_pair
from services.transactions import TransactionProcessingError


CUSTOMER_PASSWORD = "AuditCustomerPassword!2026"
ADMIN_PASSWORD = "AuditAdminPassword!2026"
AES_KEY = base64.b64encode(os.urandom(32)).decode("ascii")


class AuditLoggingTests(unittest.TestCase):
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
        self.other = User(
            full_name="Other Customer",
            email="other@example.com",
            password_hash=hash_password(CUSTOMER_PASSWORD),
            role="customer",
        )
        self.admin = User(
            full_name="Administrator User",
            email="admin@example.com",
            password_hash=hash_password(ADMIN_PASSWORD),
            role="administrator",
        )
        db.session.add_all([self.customer, self.other, self.admin])
        db.session.flush()
        self.customer_account = Account(
            user_id=self.customer.id, account_number="CUST100001", balance=Decimal("100.00")
        )
        self.other_account = Account(
            user_id=self.other.id, account_number="OTHER10001", balance=Decimal("30.00")
        )
        self.bill_payee = Account(
            user_id=self.other.id, account_number="BILL100001", balance=Decimal("10.00")
        )
        db.session.add_all([self.customer_account, self.other_account, self.bill_payee])
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.key_directory.cleanup()

    def login_customer(self):
        response = self.client.post(
            "/auth/login", data={"email": "customer@example.com", "password": CUSTOMER_PASSWORD}
        )
        self.assertEqual(response.status_code, 302)

    def login_admin(self):
        response = self.client.post(
            "/auth/login", data={"email": "admin@example.com", "password": ADMIN_PASSWORD}
        )
        self.assertEqual(response.status_code, 302)

    def form_token(self, url, token_name):
        self.assertEqual(self.client.get(url).status_code, 200)
        with self.client.session_transaction() as session:
            return session[token_name]

    def transfer(self, sender, receiver, amount, reference="Transfer payment"):
        token = self.form_token("/customer/transfers", "transfer_form_token")
        return self.client.post(
            "/customer/transfers",
            data={
                "form_token": token,
                "sender_account_number": sender,
                "receiver_account_number": receiver,
                "amount": amount,
                "payment_reference": reference,
            },
        )

    def pay_bill(self, sender, payee, amount, bill_reference="Electricity August 2026"):
        token = self.form_token("/customer/bills", "bill_payment_form_token")
        return self.client.post(
            "/customer/bills",
            data={
                "form_token": token,
                "sender_account_number": sender,
                "payee_account_number": payee,
                "bill_reference": bill_reference,
                "amount": amount,
            },
        )

    def events(self, event_type):
        return SecurityLog.query.filter_by(event_type=event_type).order_by(SecurityLog.id).all()

    def test_successful_registration_creates_auth_register(self):
        response = self.client.post(
            "/auth/register",
            data={
                "full_name": "New Customer",
                "email": "new@example.com",
                "password": "NewCustomerPassword!2026",
                "confirm_password": "NewCustomerPassword!2026",
            },
        )
        self.assertEqual(response.status_code, 302)
        events = self.events("auth.register")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "info")
        self.assertEqual(events[0].details, "new@example.com")
        self.assertIsNotNone(events[0].user_id)
        self.assertIsNotNone(events[0].ip_address)

    def test_successful_login_creates_auth_login_success(self):
        self.login_customer()
        events = self.events("auth.login_success")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "info")
        self.assertEqual(events[0].details, "customer@example.com")
        self.assertEqual(events[0].user_id, self.customer.id)

    def test_failed_credential_login_creates_auth_login_failed(self):
        response = self.client.post(
            "/auth/login",
            data={"email": "customer@example.com", "password": "WrongPassword!2026"},
        )
        self.assertEqual(response.status_code, 401)
        events = self.events("auth.login_failed")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "warning")
        self.assertEqual(events[0].details, "customer@example.com")
        self.assertEqual(self.events("auth.login_success"), [])

    def test_empty_login_validation_does_not_create_auth_login_failed(self):
        response = self.client.post("/auth/login", data={"email": "", "password": ""})
        self.assertEqual(response.status_code, 400)
        invalid = self.client.post(
            "/auth/login", data={"email": "not-an-email", "password": "anything"}
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(self.events("auth.login_failed"), [])

    def test_logout_creates_auth_logout_before_session_clearing(self):
        self.login_customer()
        response = self.client.post("/auth/logout")
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)
        events = self.events("auth.logout")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "info")
        self.assertEqual(events[0].user_id, self.customer.id)
        self.assertEqual(events[0].details, "/auth/logout")

    def test_forbidden_response_creates_access_denied(self):
        self.login_customer()
        response = self.client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 403)
        events = self.events("access.denied")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "warning")
        self.assertEqual(events[0].details, "/admin/dashboard")
        self.assertEqual(events[0].user_id, self.customer.id)

    def test_successful_transfer_creates_banking_transfer_success(self):
        self.login_customer()
        response = self.transfer("CUST100001", "OTHER10001", "12.50")
        self.assertEqual(response.status_code, 302)
        transaction = Transaction.query.one()
        events = self.events("banking.transfer_success")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "info")
        self.assertIn(f"reference={transaction.reference}", events[0].details)
        self.assertIn("amount=12.50", events[0].details)
        self.assertIn("sender=CUST100001", events[0].details)
        self.assertIn("receiver=OTHER10001", events[0].details)
        self.assertIn("path=/customer/transfers", events[0].details)

    def test_rejected_transfer_creates_banking_transfer_rejected(self):
        self.login_customer()
        insufficient = self.transfer("CUST100001", "OTHER10001", "100.01")
        self.assertEqual(insufficient.status_code, 302)
        invalid = self.transfer("CUST100001", "OTHER10001", "0")
        self.assertEqual(invalid.status_code, 302)
        token = self.form_token("/customer/transfers", "transfer_form_token")
        payload = {
            "form_token": token,
            "sender_account_number": "CUST100001",
            "receiver_account_number": "OTHER10001",
            "amount": "1.00",
            "payment_reference": "Replay",
        }
        self.assertEqual(self.client.post("/customer/transfers", data=payload).status_code, 302)
        self.assertEqual(self.client.post("/customer/transfers", data=payload).status_code, 302)
        rejected = self.events("banking.transfer_rejected")
        categories = [event.details.split()[0] for event in rejected]
        self.assertIn("insufficient_funds", categories)
        self.assertIn("invalid_input", categories)
        self.assertIn("expired_form_token", categories)
        self.assertTrue(all(event.severity == "warning" for event in rejected))
        self.assertEqual(Transaction.query.count(), 1)

        token = self.form_token("/customer/transfers", "transfer_form_token")
        with patch(
            "routes.customer.process_account_payment",
            side_effect=TransactionProcessingError("processing failed"),
        ):
            processing = self.client.post(
                "/customer/transfers",
                data={
                    "form_token": token,
                    "sender_account_number": "CUST100001",
                    "receiver_account_number": "OTHER10001",
                    "amount": "1.00",
                    "payment_reference": "Processing",
                },
            )
        self.assertEqual(processing.status_code, 302)
        processing_events = [
            event for event in self.events("banking.transfer_rejected") if "processing_error" in (event.details or "")
        ]
        self.assertEqual(len(processing_events), 1)
        self.assertEqual(processing_events[0].severity, "critical")

    def test_successful_bill_payment_creates_banking_bill_success(self):
        self.login_customer()
        response = self.pay_bill("CUST100001", "BILL100001", "8.00")
        self.assertEqual(response.status_code, 302)
        transaction = Transaction.query.one()
        events = self.events("banking.bill_success")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "info")
        self.assertIn(f"reference={transaction.reference}", events[0].details)
        self.assertIn("sender=CUST100001", events[0].details)
        self.assertIn("receiver=BILL100001", events[0].details)

    def test_rejected_bill_payment_creates_banking_bill_rejected(self):
        self.login_customer()
        response = self.pay_bill("CUST100001", "BILL100001", "12.25", bill_reference="!")
        self.assertEqual(response.status_code, 302)
        events = self.events("banking.bill_rejected")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "warning")
        self.assertTrue((events[0].details or "").startswith("invalid_input"))
        self.assertEqual(Transaction.query.count(), 0)

    def test_audit_details_never_contain_passwords(self):
        secret = "UniqueAuditPassword!never-store"
        self.client.post(
            "/auth/register",
            data={
                "full_name": "Secret User",
                "email": "secret@example.com",
                "password": secret,
                "confirm_password": secret,
            },
        )
        self.client.post("/auth/login", data={"email": "secret@example.com", "password": secret})
        self.client.post("/auth/login", data={"email": "secret@example.com", "password": "wrong-" + secret})
        for log in SecurityLog.query.all():
            self.assertNotIn(secret, log.details or "")
            self.assertNotIn("confirm_password", (log.details or "").lower())

    def test_audit_details_never_contain_password_hashes(self):
        self.login_customer()
        self.client.post("/auth/login", data={"email": "customer@example.com", "password": "wrong"})
        for log in SecurityLog.query.all():
            self.assertNotIn("$argon2id$", log.details or "")
            self.assertNotIn(self.customer.password_hash, log.details or "")

    def test_audit_details_never_contain_session_cookies_or_cryptographic_keys(self):
        self.login_customer()
        self.client.get("/admin/dashboard")
        self.transfer("CUST100001", "OTHER10001", "1.00")
        private_key = Path(self.app.config["RSA_PRIVATE_KEY_PATH"]).read_text(encoding="utf-8")
        for log in SecurityLog.query.all():
            details = log.details or ""
            self.assertNotIn("session", details.lower())
            self.assertNotIn("cookie", details.lower())
            self.assertNotIn("BEGIN", details)
            self.assertNotIn("PRIVATE KEY", details)
            self.assertNotIn(AES_KEY, details)
            self.assertNotIn(self.app.config["RSA_PRIVATE_KEY_PASSPHRASE"], details)
            self.assertNotIn(private_key, details)

    def test_query_strings_are_not_stored(self):
        self.login_customer()
        response = self.client.get("/admin/dashboard?token=secret-query-value")
        self.assertEqual(response.status_code, 403)
        events = self.events("access.denied")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].details, "/admin/dashboard")
        self.assertNotIn("token=", events[0].details or "")
        self.assertNotIn("secret-query-value", events[0].details or "")

    def test_decrypted_payment_descriptions_are_not_stored(self):
        unique_reference = "UniqueSecretPaymentNote 9988"
        self.login_customer()
        self.transfer("CUST100001", "OTHER10001", "4.00", reference=unique_reference)
        self.pay_bill("CUST100001", "BILL100001", "3.00", bill_reference="UniqueSecretBillNote")
        for log in SecurityLog.query.all():
            details = log.details or ""
            self.assertNotIn(unique_reference, details)
            self.assertNotIn("UniqueSecretBillNote", details)
            self.assertNotIn("Bill payment:", details)

    def test_audit_failure_does_not_fail_a_successful_banking_transaction(self):
        self.login_customer()
        with patch("security.audit._persist_security_log", side_effect=RuntimeError("audit unavailable")):
            response = self.transfer("CUST100001", "OTHER10001", "7.25")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Transaction.query.count(), 1)
        self.assertEqual(self.customer_account.balance, Decimal("92.75"))
        self.assertEqual(self.other_account.balance, Decimal("37.25"))
        self.assertEqual(self.events("banking.transfer_success"), [])

    def test_ids_alerts_remain_distinguishable_from_routine_audit_events(self):
        for _ in range(5):
            self.client.post(
                "/auth/login",
                data={"email": "target@example.com", "password": "WrongPassword!ids"},
            )
        ids_events = SecurityLog.query.filter(SecurityLog.event_type.like("ids.%")).all()
        audit_events = SecurityLog.query.filter(~SecurityLog.event_type.like("ids.%")).all()
        self.assertEqual([event.event_type for event in ids_events], ["ids.failed_login_threshold"])
        self.assertTrue(all(event.event_type.startswith("auth.") for event in audit_events))
        self.assertEqual(len(audit_events), 5)
        self.login_admin()
        response = self.client.get("/admin/activity")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"IDS alert", response.data)
        self.assertIn(b"Audit event", response.data)
        self.assertIn(b"ids.failed_login_threshold", response.data)
        self.assertIn(b"auth.login_failed", response.data)
        self.assertIn(b"auth.login_success", response.data)
        self.assertNotIn(CUSTOMER_PASSWORD.encode(), response.data)
        self.assertNotIn(ADMIN_PASSWORD.encode(), response.data)
        self.assertNotIn(b"$argon2id$", response.data)
        self.assertNotIn(b"BEGIN", response.data)


if __name__ == "__main__":
    unittest.main()
