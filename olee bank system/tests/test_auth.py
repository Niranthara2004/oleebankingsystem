"""Tests for the Stage 4 Argon2id registration and login flow."""

import unittest

from app import create_app
from models.extensions import db
from models.security_log import SecurityLog
from models.user import User
from security.passwords import hash_password


class AuthenticationFoundationTests(unittest.TestCase):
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

    def test_authentication_pages_load(self):
        self.assertEqual(self.client.get("/auth/register").status_code, 200)
        self.assertEqual(self.client.get("/auth/login").status_code, 200)

    def test_registration_rejects_missing_required_fields(self):
        response = self.client.post("/auth/register", data={})
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Full name is required.", response.data)
        self.assertEqual(User.query.count(), 0)

    def register_customer(self):
        return self.client.post(
            "/auth/register",
            data={
                "full_name": "Test Customer",
                "email": "customer@example.com",
                "password": "CorrectHorseBatteryStaple!2026",
                "confirm_password": "CorrectHorseBatteryStaple!2026",
            },
        )

    def test_registration_stores_only_an_argon2id_hash(self):
        response = self.register_customer()
        self.assertEqual(response.status_code, 302)
        user = User.query.filter_by(email="customer@example.com").one()
        self.assertTrue(user.password_hash.startswith("$argon2id$"))
        self.assertNotEqual(user.password_hash, "CorrectHorseBatteryStaple!2026")
        events = SecurityLog.query.filter_by(event_type="auth.register").all()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].details, "customer@example.com")
        self.assertNotIn("CorrectHorseBatteryStaple!2026", events[0].details or "")

    def test_correct_password_authenticates_without_storing_password_in_session(self):
        self.register_customer()
        response = self.client.post(
            "/auth/login",
            data={"email": "customer@example.com", "password": "CorrectHorseBatteryStaple!2026"},
        )
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertIn("user_id", session)
            self.assertNotIn("password", session)
            self.assertNotIn("password_hash", session)
        events = SecurityLog.query.filter_by(event_type="auth.login_success").all()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].details, "customer@example.com")
        self.assertNotIn("CorrectHorseBatteryStaple!2026", events[0].details or "")

    def test_incorrect_password_is_rejected(self):
        self.register_customer()
        response = self.client.post(
            "/auth/login",
            data={"email": "customer@example.com", "password": "incorrect-password"},
        )
        self.assertEqual(response.status_code, 401)
        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_inactive_account_cannot_continue_login(self):
        db.session.add(
            User(
                full_name="Inactive User",
                email="inactive@example.com",
                password_hash=hash_password("CorrectHorseBatteryStaple!2026"),
                is_active=False,
            )
        )
        db.session.commit()

        response = self.client.post(
            "/auth/login",
            data={"email": "inactive@example.com", "password": "CorrectHorseBatteryStaple!2026"},
        )
        self.assertEqual(response.status_code, 401)
        self.assertIn(b"Invalid email or password", response.data)

    def test_malformed_hash_is_rejected_safely(self):
        db.session.add(
            User(
                full_name="Malformed Hash User",
                email="malformed@example.com",
                password_hash="not-an-argon2-hash",
            )
        )
        db.session.commit()
        response = self.client.post(
            "/auth/login",
            data={"email": "malformed@example.com", "password": "any-password"},
        )
        self.assertEqual(response.status_code, 401)

    def test_logout_clears_session(self):
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["user_role"] = "customer"

        response = self.client.post("/auth/logout")
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)
            self.assertNotIn("user_role", session)


if __name__ == "__main__":
    unittest.main()
