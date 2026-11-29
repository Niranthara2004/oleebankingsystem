"""Tests that Flask serves the React production build without exposing secrets."""

import unittest

from app import create_app
from models.extensions import db


class FrontendSpaTests(unittest.TestCase):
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

    def assert_react_shell(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="root"', response.data)
        self.assertIn(b"/assets/", response.data)
        self.assertNotIn(b"The Flask application is running.", response.data)
        self.assertNotIn(b"BEGIN PRIVATE KEY", response.data)
        self.assertNotIn(b"password_hash", response.data)

    def test_root_serves_react_instead_of_jinja_homepage(self):
        response = self.client.get("/")
        self.assert_react_shell(response)
        self.assertIn(b"Olee SecureBank", response.data)

    def test_react_login_register_and_403_routes_serve_the_spa(self):
        for path in ("/login", "/register", "/403"):
            with self.subTest(path=path):
                self.assert_react_shell(self.client.get(path))

    def test_vite_assets_are_served_from_frontend_dist(self):
        homepage = self.client.get("/")
        self.assertEqual(homepage.status_code, 200)
        text = homepage.get_data(as_text=True)
        self.assertIn("/assets/", text)
        start = text.index('src="') + 5
        end = text.index('"', start)
        asset_path = text[start:end]
        self.assertTrue(asset_path.startswith("/assets/"))
        asset = self.client.get(asset_path)
        self.assertEqual(asset.status_code, 200)
        self.assertGreater(len(asset.data), 0)

    def test_database_test_remains_a_flask_html_route(self):
        response = self.client.get("/database-test")
        self.assertIn(response.status_code, {200, 503})
        self.assertIn(b"Database connection test", response.data)
        self.assertNotIn(b'id="root"', response.data)

    def test_html_auth_routes_remain_available(self):
        login = self.client.get("/auth/login")
        self.assertEqual(login.status_code, 200)
        self.assertIn(b"Enter your account credentials to continue.", login.data)
        self.assertNotIn(b'id="root"', login.data)
        register = self.client.get("/auth/register")
        self.assertEqual(register.status_code, 200)
        self.assertNotIn(b'id="root"', register.data)

    def test_api_session_is_not_replaced_by_the_spa(self):
        response = self.client.get("/api/session")
        self.assertEqual(response.status_code, 401)
        payload = response.get_json()
        self.assertFalse(payload["authenticated"])

    def test_sensitive_paths_are_not_served_as_the_spa(self):
        for path in (
            "/backups/demo.sql.enc",
            "/keys/private.pem",
            "/certs/dev-key.pem",
            "/.env",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 404)
                self.assertNotIn(b'id="root"', response.data)

    def test_unauthenticated_html_customer_route_is_not_replaced_by_spa(self):
        response = self.client.get("/customer/dashboard")
        self.assertEqual(response.status_code, 302)


if __name__ == "__main__":
    unittest.main()
