"""JSON administrator API tests for the React frontend adapters."""

import json
import unittest

from app import create_app
from models.extensions import db
from models.security_log import SecurityLog
from models.user import User
from security.passwords import hash_password


CUSTOMER_PASSWORD = "CustomerPassword!2026"
ADMIN_PASSWORD = "AdministratorPassword!2026"
ADMIN_PATHS = (
    "/api/admin/dashboard",
    "/api/admin/customers",
    "/api/admin/activity",
)
ACTIVITY_FIELDS = {"event_type", "severity", "created_at", "ip_address", "details"}


class AdministratorApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.customer = User(
            full_name="Customer User",
            email="customer@example.com",
            password_hash=hash_password(CUSTOMER_PASSWORD),
            role="customer",
        )
        self.inactive_customer = User(
            full_name="Inactive Customer",
            email="inactive@example.com",
            password_hash=hash_password("InactivePassword!2026"),
            role="customer",
            is_active=False,
        )
        self.admin = User(
            full_name="Administrator User",
            email="admin@example.com",
            password_hash=hash_password(ADMIN_PASSWORD),
            role="administrator",
        )
        db.session.add_all([self.customer, self.inactive_customer, self.admin])
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def login(self, email, password):
        response = self.client.post("/auth/login", data={"email": email, "password": password})
        self.assertEqual(response.status_code, 302)

    def login_admin(self):
        self.login("admin@example.com", ADMIN_PASSWORD)

    def login_customer(self):
        self.login("customer@example.com", CUSTOMER_PASSWORD)

    def payload(self, response):
        return response.get_json()

    def assert_no_secrets(self, value):
        text = value if isinstance(value, str) else json.dumps(value, default=str)
        self.assertNotIn(CUSTOMER_PASSWORD, text)
        self.assertNotIn(ADMIN_PASSWORD, text)
        self.assertNotIn("InactivePassword!2026", text)
        self.assertNotIn("password_hash", text)
        self.assertNotIn("$argon2id$", text)
        self.assertNotIn("SECRET_KEY", text)
        self.assertNotIn("test-session-secret", text)
        self.assertNotIn("BEGIN", text)
        self.assertNotIn("PRIVATE KEY", text)
        self.assertNotIn("Traceback", text)
        self.assertNotIn("sqlalchemy", text.lower())
        self._assert_no_secret_keys(value)

    def _assert_no_secret_keys(self, value):
        if isinstance(value, dict):
            lowered = {str(key).lower() for key in value}
            self.assertTrue(
                lowered.isdisjoint(
                    {
                        "password",
                        "password_hash",
                        "signature",
                        "secret_key",
                        "session",
                        "cookie",
                    }
                )
            )
            for item in value.values():
                self._assert_no_secret_keys(item)
        elif isinstance(value, list):
            for item in value:
                self._assert_no_secret_keys(item)

    def test_unauthenticated_admin_api_returns_401(self):
        for path in ADMIN_PATHS:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 401)
            payload = self.payload(response)
            self.assertFalse(payload["authenticated"])
            self.assert_no_secrets(payload)

    def test_administrator_dashboard_returns_200(self):
        self.login_admin()
        response = self.client.get("/api/admin/dashboard")
        self.assertEqual(response.status_code, 200)
        payload = self.payload(response)
        self.assertEqual(payload["customer_count"], 2)
        self.assertEqual(payload["transaction_count"], 0)
        self.assertGreaterEqual(payload["security_log_count"], 1)
        self.assertEqual(
            set(payload.keys()),
            {"customer_count", "transaction_count", "security_log_count"},
        )
        self.assert_no_secrets(payload)

    def test_administrator_customers_returns_200(self):
        self.login_admin()
        response = self.client.get("/api/admin/customers")
        self.assertEqual(response.status_code, 200)
        payload = self.payload(response)
        customers = payload["customers"]
        self.assertEqual(len(customers), 2)
        emails = [item["email"] for item in customers]
        self.assertEqual(emails, ["customer@example.com", "inactive@example.com"])
        self.assertEqual(customers[0]["id"], self.customer.id)
        self.assertEqual(customers[0]["status"], "active")
        self.assertEqual(customers[1]["status"], "inactive")
        self.assertEqual(set(customers[0].keys()), {"id", "email", "status"})
        self.assertNotIn("admin@example.com", json.dumps(payload))
        self.assert_no_secrets(payload)

    def test_administrator_activity_returns_200(self):
        self.login_admin()
        response = self.client.get("/api/admin/activity")
        self.assertEqual(response.status_code, 200)
        payload = self.payload(response)
        self.assertIn("events", payload)
        self.assertGreaterEqual(len(payload["events"]), 1)
        event = payload["events"][0]
        self.assertEqual(set(event.keys()), ACTIVITY_FIELDS)
        self.assertIn(event["severity"], {"info", "warning", "critical"})
        self.assert_no_secrets(payload)

    def test_customer_accessing_admin_dashboard_returns_403(self):
        self.login_customer()
        response = self.client.get("/api/admin/dashboard")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            self.payload(response)["error"],
            "You do not have permission to access this resource.",
        )

    def test_customer_accessing_admin_customers_returns_403(self):
        self.login_customer()
        response = self.client.get("/api/admin/customers")
        self.assertEqual(response.status_code, 403)
        self.assert_no_secrets(self.payload(response))

    def test_customer_accessing_admin_activity_returns_403(self):
        self.login_customer()
        response = self.client.get("/api/admin/activity")
        self.assertEqual(response.status_code, 403)
        self.assert_no_secrets(self.payload(response))

    def test_wrong_role_access_produces_ids_and_access_denied(self):
        self.login_customer()
        for path in ADMIN_PATHS:
            self.assertEqual(self.client.get(path).status_code, 403)
        denied = SecurityLog.query.filter_by(event_type="access.denied").order_by(SecurityLog.id).all()
        self.assertEqual(len(denied), 3)
        self.assertEqual([event.details for event in denied], list(ADMIN_PATHS))
        self.assertTrue(all(event.severity == "warning" for event in denied))
        ids_events = SecurityLog.query.filter(SecurityLog.event_type.like("ids.%")).all()
        self.assertEqual(len(ids_events), 1)
        self.assertEqual(ids_events[0].event_type, "ids.forbidden_access_threshold")

    def test_password_hashes_absent_from_json(self):
        self.login_admin()
        for path in ADMIN_PATHS:
            payload = self.payload(self.client.get(path))
            serialized = json.dumps(payload)
            self.assertNotIn(self.customer.password_hash, serialized)
            self.assertNotIn(self.admin.password_hash, serialized)
            self.assertNotIn("$argon2id$", serialized)
            self.assert_no_secrets(payload)

    def test_sensitive_key_material_absent_from_json(self):
        self.login_admin()
        for path in ADMIN_PATHS:
            payload = self.payload(self.client.get(path))
            serialized = json.dumps(payload)
            self.assertNotIn("AES_GCM_KEY_BASE64", serialized)
            self.assertNotIn("RSA_PRIVATE_KEY", serialized)
            self.assertNotIn("MARIADB", serialized)
            self.assertNotIn("session", serialized.lower())
            self.assertNotIn("cookie", serialized.lower())
            self.assert_no_secrets(payload)

    def test_activity_json_contains_only_safe_activity_fields(self):
        self.login_admin()
        payload = self.payload(self.client.get("/api/admin/activity"))
        for event in payload["events"]:
            self.assertEqual(set(event.keys()), ACTIVITY_FIELDS)
            self.assertNotIn("user_id", event)
            self.assertNotIn("id", event)

    def test_no_decrypted_secret_material_exposed(self):
        self.login_admin()
        payload = self.payload(self.client.get("/api/admin/activity"))
        serialized = json.dumps(payload)
        self.assertNotIn("v1.", serialized)
        self.assertNotIn(CUSTOMER_PASSWORD, serialized)
        self.assertNotIn(self.customer.password_hash, serialized)

    def test_html_admin_routes_remain_available(self):
        self.login_admin()
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/admin/customers").status_code, 200)
        self.assertEqual(self.client.get("/admin/activity").status_code, 200)


if __name__ == "__main__":
    unittest.main()
