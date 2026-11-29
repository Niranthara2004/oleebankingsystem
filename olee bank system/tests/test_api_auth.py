"""JSON authentication API tests for the React frontend adapters."""

import unittest

from app import create_app
from models.extensions import db
from models.security_log import SecurityLog
from models.user import User
from security.passwords import hash_password


PASSWORD = "CorrectHorseBatteryStaple!2026"
REGISTER_PAYLOAD = {
    "full_name": "Test Customer",
    "email": "customer@example.com",
    "password": PASSWORD,
    "confirm_password": PASSWORD,
}


class AuthenticationApiTests(unittest.TestCase):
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
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def register(self, **overrides):
        payload = dict(REGISTER_PAYLOAD)
        payload.update(overrides)
        return self.client.post("/api/auth/register", data=payload)

    def login(self, email="customer@example.com", password=PASSWORD):
        return self.client.post("/api/auth/login", data={"email": email, "password": password})

    def assert_no_secrets(self, payload):
        text = str(payload)
        self.assertNotIn(PASSWORD, text)
        self.assertNotIn("password_hash", text)
        self.assertNotIn("$argon2id$", text)
        self.assertNotIn("SECRET_KEY", text)

    def test_registration_success(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertEqual(payload["message"], "Registration successful. You can now log in.")
        self.assert_no_secrets(payload)
        user = User.query.filter_by(email="customer@example.com").one()
        self.assertEqual(user.role, "customer")
        self.assertEqual(SecurityLog.query.filter_by(event_type="auth.register").count(), 1)

    def test_registration_validation_failure(self):
        response = self.register(full_name="", email="", password="", confirm_password="")
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertIn("errors", payload)
        self.assertEqual(User.query.count(), 0)
        self.assertEqual(SecurityLog.query.filter_by(event_type="auth.register").count(), 0)

    def test_duplicate_email_is_rejected(self):
        self.assertEqual(self.register().status_code, 201)
        response = self.register()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error"], "Unable to register with the provided details.")
        self.assertEqual(User.query.count(), 1)

    def test_password_is_stored_as_argon2id_hash(self):
        self.register()
        user = User.query.filter_by(email="customer@example.com").one()
        self.assertTrue(user.password_hash.startswith("$argon2id$"))
        self.assertNotEqual(user.password_hash, PASSWORD)

    def test_role_is_not_accepted_during_registration(self):
        response = self.register(role="administrator")
        self.assertEqual(response.status_code, 201)
        user = User.query.filter_by(email="customer@example.com").one()
        self.assertEqual(user.role, "customer")

    def test_login_success(self):
        self.register()
        response = self.login()
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["authenticated"])
        self.assertEqual(payload["user"]["email"], "customer@example.com")
        self.assertEqual(payload["user"]["role"], "customer")
        self.assert_no_secrets(payload)
        with self.client.session_transaction() as browser_session:
            self.assertIn("user_id", browser_session)
            self.assertEqual(browser_session["user_role"], "customer")
            self.assertNotIn("password", browser_session)
            self.assertNotIn("password_hash", browser_session)
        self.assertEqual(SecurityLog.query.filter_by(event_type="auth.login_success").count(), 1)

    def test_incorrect_password_returns_generic_401(self):
        self.register()
        response = self.login(password="incorrect-password")
        self.assertEqual(response.status_code, 401)
        payload = response.get_json()
        self.assertEqual(payload["error"], "Invalid email or password, or the account is inactive.")
        self.assert_no_secrets(payload)
        with self.client.session_transaction() as browser_session:
            self.assertNotIn("user_id", browser_session)
        self.assertEqual(SecurityLog.query.filter_by(event_type="auth.login_failed").count(), 1)

    def test_inactive_account_returns_generic_401(self):
        db.session.add(
            User(
                full_name="Inactive User",
                email="inactive@example.com",
                password_hash=hash_password(PASSWORD),
                is_active=False,
            )
        )
        db.session.commit()
        response = self.login(email="inactive@example.com")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.get_json()["error"],
            "Invalid email or password, or the account is inactive.",
        )
        with self.client.session_transaction() as browser_session:
            self.assertNotIn("user_id", browser_session)

    def test_empty_login_fields_are_validation_not_credential_failure(self):
        response = self.client.post("/api/auth/login", data={"email": "", "password": ""})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(SecurityLog.query.filter_by(event_type="auth.login_failed").count(), 0)

    def test_session_endpoint_authenticated(self):
        self.register()
        self.login()
        response = self.client.get("/api/session")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["authenticated"])
        self.assertEqual(set(payload["user"].keys()), {"id", "full_name", "email", "role"})
        self.assert_no_secrets(payload)

    def test_session_endpoint_unauthenticated_returns_401(self):
        response = self.client.get("/api/session")
        self.assertEqual(response.status_code, 401)
        payload = response.get_json()
        self.assertFalse(payload["authenticated"])
        self.assert_no_secrets(payload)

    def test_logout_clears_the_session(self):
        self.register()
        self.login()
        response = self.client.post("/api/auth/logout")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["authenticated"])
        with self.client.session_transaction() as browser_session:
            self.assertNotIn("user_id", browser_session)
            self.assertNotIn("user_role", browser_session)
        self.assertEqual(self.client.get("/api/session").status_code, 401)
        self.assertEqual(SecurityLog.query.filter_by(event_type="auth.logout").count(), 1)

    def test_unknown_email_returns_generic_401(self):
        response = self.login(email="missing@example.com")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.get_json()["error"],
            "Invalid email or password, or the account is inactive.",
        )
        self.assertEqual(SecurityLog.query.filter_by(event_type="auth.login_failed").count(), 1)

    def test_failed_api_login_reuses_ids_failed_login_choke_point(self):
        for _ in range(5):
            self.assertEqual(self.login(email="missing@example.com", password="wrong").status_code, 401)
        alerts = SecurityLog.query.filter_by(event_type="ids.failed_login_threshold").all()
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].severity, "warning")
        for log in SecurityLog.query.all():
            self.assertNotIn("wrong", log.details or "")
            self.assertNotIn(PASSWORD, log.details or "")

    def test_administrator_login_returns_navigation_role_only(self):
        db.session.add(
            User(
                full_name="Administrator User",
                email="admin@example.com",
                password_hash=hash_password(PASSWORD),
                role="administrator",
            )
        )
        db.session.commit()
        response = self.login(email="admin@example.com")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["user"]["role"], "administrator")
        self.assertEqual(set(payload["user"].keys()), {"id", "full_name", "email", "role"})
        self.assert_no_secrets(payload)

    def test_json_request_body_does_not_authenticate(self):
        self.register()
        response = self.client.post(
            "/api/auth/login",
            json={"email": "customer@example.com", "password": PASSWORD},
        )
        self.assertEqual(response.status_code, 400)
        with self.client.session_transaction() as browser_session:
            self.assertNotIn("user_id", browser_session)

    def test_html_authentication_routes_remain_available(self):
        self.assertEqual(self.client.get("/auth/register").status_code, 200)
        self.assertEqual(self.client.get("/auth/login").status_code, 200)
        html_register = self.client.post("/auth/register", data=REGISTER_PAYLOAD)
        self.assertEqual(html_register.status_code, 302)
        html_login = self.client.post(
            "/auth/login",
            data={"email": "customer@example.com", "password": PASSWORD},
        )
        self.assertEqual(html_login.status_code, 302)


if __name__ == "__main__":
    unittest.main()
