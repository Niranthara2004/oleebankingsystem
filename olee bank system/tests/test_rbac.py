"""Server-side RBAC tests for customer and administrator routes."""

import unittest

from app import create_app
from models.extensions import db
from models.user import User
from security.passwords import hash_password


class RbacTests(unittest.TestCase):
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
        db.session.add_all(
            [
                User(
                    full_name="Customer User",
                    email="customer@example.com",
                    password_hash=hash_password("CustomerPassword!2026"),
                    role="customer",
                ),
                User(
                    full_name="Administrator User",
                    email="admin@example.com",
                    password_hash=hash_password("AdministratorPassword!2026"),
                    role="administrator",
                ),
            ]
        )
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def login(self, email, password):
        return self.client.post("/auth/login", data={"email": email, "password": password})

    def test_unauthenticated_users_are_redirected_from_protected_routes(self):
        self.assertEqual(self.client.get("/customer/dashboard").status_code, 302)
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 302)

    def test_customer_can_access_customer_routes_but_not_admin_urls(self):
        self.login("customer@example.com", "CustomerPassword!2026")
        self.assertEqual(self.client.get("/customer/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/customer/accounts").status_code, 200)
        # Directly requesting an admin URL remains a server-side 403.
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)
        self.assertEqual(self.client.get("/admin/customers").status_code, 403)

    def test_administrator_can_access_admin_routes_but_not_customer_routes(self):
        self.login("admin@example.com", "AdministratorPassword!2026")
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/admin/customers").status_code, 200)
        self.assertEqual(self.client.get("/admin/activity").status_code, 200)
        self.assertEqual(self.client.get("/customer/dashboard").status_code, 403)

    def test_session_role_inconsistency_is_not_authorized(self):
        self.login("customer@example.com", "CustomerPassword!2026")
        with self.client.session_transaction() as session:
            session["user_role"] = "administrator"
        # The server database role disagrees, so the session is invalidated.
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 302)


if __name__ == "__main__":
    unittest.main()
