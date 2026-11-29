"""Stage 10B application-level IDS tests."""

import base64
from decimal import Decimal
import os
from pathlib import Path
import tempfile
import unittest

from app import create_app
from models.account import Account
from models.extensions import db
from models.security_log import SecurityLog
from models.user import User
from security.passwords import hash_password
from security.signatures import generate_rsa_key_pair


class IdsTests(unittest.TestCase):
    def setUp(self):
        self.key_directory = tempfile.TemporaryDirectory()
        key_directory = Path(self.key_directory.name)
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "AES_GCM_KEY_BASE64": base64.b64encode(os.urandom(32)).decode("ascii"),
                "RSA_PRIVATE_KEY_PATH": str(key_directory / "private.pem"),
                "RSA_PUBLIC_KEY_PATH": str(key_directory / "public.pem"),
                "RSA_PRIVATE_KEY_PASSPHRASE": "test-private-key-passphrase",
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        generate_rsa_key_pair()
        db.create_all()
        self.client = self.app.test_client()
        self.password = "IdsProbePassword!2026"
        db.session.add_all(
            [
                User(
                    full_name="Customer User",
                    email="customer@example.com",
                    password_hash=hash_password(self.password),
                    role="customer",
                ),
                User(
                    full_name="Administrator User",
                    email="admin@example.com",
                    password_hash=hash_password(self.password),
                    role="administrator",
                ),
            ]
        )
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.key_directory.cleanup()

    def failed_login(self, email="target@example.com", password="WrongPassword!ids"):
        return self.client.post("/auth/login", data={"email": email, "password": password})

    def ids_events(self, event_type=None):
        query = SecurityLog.query.filter(SecurityLog.event_type.like("ids.%"))
        if event_type is not None:
            query = query.filter_by(event_type=event_type)
        return query.order_by(SecurityLog.id).all()

    def test_one_failed_login_does_not_create_an_alert(self):
        self.assertEqual(self.failed_login().status_code, 401)
        self.assertEqual(len(self.ids_events()), 0)

    def test_five_failed_logins_create_one_warning_alert(self):
        for _ in range(5):
            self.assertEqual(self.failed_login().status_code, 401)
        alerts = self.ids_events("ids.failed_login_threshold")
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].severity, "warning")
        self.assertEqual(self.failed_login().status_code, 401)
        self.assertEqual(len(self.ids_events("ids.failed_login_threshold")), 1)

    def test_ten_failed_logins_create_a_critical_alert(self):
        for _ in range(10):
            self.assertEqual(self.failed_login().status_code, 401)
        alerts = self.ids_events("ids.failed_login_threshold")
        severities = [alert.severity for alert in alerts]
        self.assertEqual(severities, ["warning", "critical"])
        self.assertEqual(self.failed_login().status_code, 401)
        self.assertEqual([alert.severity for alert in self.ids_events("ids.failed_login_threshold")], ["warning", "critical"])

    def test_password_never_appears_in_ids_details(self):
        secret = "UniqueIdsSecretPassword!never-store"
        for _ in range(5):
            self.failed_login(password=secret)
        for log in SecurityLog.query.all():
            self.assertNotIn(secret, log.details or "")
            self.assertNotIn("password=", (log.details or "").lower())

    def test_one_forbidden_request_does_not_create_an_alert(self):
        self.client.post("/auth/login", data={"email": "customer@example.com", "password": self.password})
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)
        self.assertEqual(len(self.ids_events("ids.forbidden_access_threshold")), 0)

    def test_three_unauthorized_admin_requests_create_one_alert(self):
        self.client.post("/auth/login", data={"email": "customer@example.com", "password": self.password})
        for _ in range(3):
            self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)
        alerts = self.ids_events("ids.forbidden_access_threshold")
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].severity, "warning")
        self.assertEqual(self.client.get("/admin/customers").status_code, 403)
        self.assertEqual(len(self.ids_events("ids.forbidden_access_threshold")), 1)

    def test_twenty_login_posts_create_an_auth_burst_alert(self):
        for _ in range(20):
            self.client.post("/auth/login", data={})
        alerts = self.ids_events("ids.auth_burst")
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].severity, "warning")
        self.client.post("/auth/login", data={})
        self.assertEqual(len(self.ids_events("ids.auth_burst")), 1)
        self.assertEqual(len(self.ids_events("ids.failed_login_threshold")), 0)

    def test_suspicious_non_password_input_creates_an_alert(self):
        response = self.client.get("/?q=<script>alert(1)</script>")
        self.assertEqual(response.status_code, 200)
        alerts = self.ids_events("ids.suspicious_input")
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].severity, "warning")
        self.assertIn("path /", alerts[0].details)
        self.assertNotIn("q=<script>", alerts[0].details)
        self.assertNotIn("<script>alert(1)</script>", alerts[0].details)

    def test_password_fields_are_excluded_from_suspicious_input_inspection(self):
        response = self.failed_login(password="<script>alert(1)</script>")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(len(self.ids_events("ids.suspicious_input")), 0)

    def test_normal_banking_transactions_do_not_create_ids_alerts(self):
        customer = User.query.filter_by(email="customer@example.com").one()
        other = User(
            full_name="Other Customer",
            email="other@example.com",
            password_hash=hash_password(self.password),
            role="customer",
        )
        db.session.add(other)
        db.session.flush()
        db.session.add_all(
            [
                Account(user_id=customer.id, account_number="CUST100001", balance=Decimal("100.00")),
                Account(user_id=other.id, account_number="OTHER10001", balance=Decimal("30.00")),
            ]
        )
        db.session.commit()
        self.client.post("/auth/login", data={"email": "customer@example.com", "password": self.password})
        self.assertEqual(self.client.get("/customer/transfers").status_code, 200)
        with self.client.session_transaction() as session:
            token = session["transfer_form_token"]
        response = self.client.post(
            "/customer/transfers",
            data={
                "form_token": token,
                "sender_account_number": "CUST100001",
                "receiver_account_number": "OTHER10001",
                "amount": "10.00",
                "payment_reference": "Transfer payment",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(self.ids_events()), 0)

    def test_administrator_can_see_ids_alerts_on_activity_page(self):
        for _ in range(5):
            self.failed_login()
        self.client.post("/auth/login", data={"email": "admin@example.com", "password": self.password})
        response = self.client.get("/admin/activity")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"ids.failed_login_threshold", response.data)
        self.assertIn(b"IDS alert", response.data)
        self.assertIn(b"warning", response.data)
