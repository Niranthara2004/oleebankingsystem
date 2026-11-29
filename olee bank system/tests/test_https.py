"""Stage 9A tests for local HTTPS configuration and certificate handling."""

from pathlib import Path
import ssl
import tempfile
import unittest

from app import create_app
from models.extensions import db
from security.tls import TlsError, create_server_ssl_context, generate_dev_tls_certificate


class HttpsTests(unittest.TestCase):
    def setUp(self):
        self.cert_directory = tempfile.TemporaryDirectory()
        cert_directory = Path(self.cert_directory.name)
        self.cert_path = cert_directory / "dev-cert.pem"
        self.key_path = cert_directory / "dev-key.pem"
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "HTTPS_ENABLED": True,
                "TLS_CERT_PATH": str(self.cert_path),
                "TLS_KEY_PATH": str(self.key_path),
                "TLS_PRIVATE_KEY_PASSPHRASE": "test-tls-private-key-passphrase",
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        generate_dev_tls_certificate()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.cert_directory.cleanup()

    def test_https_enabled_sets_the_secure_session_cookie(self):
        self.assertTrue(self.app.config["HTTPS_ENABLED"])
        self.assertTrue(self.app.config["SESSION_COOKIE_SECURE"])
        response = self.client.post(
            "/auth/login",
            data={"email": "nobody@example.com", "password": "incorrect-password"},
        )
        self.assertEqual(response.status_code, 401)
        set_cookie = ";".join(response.headers.getlist("Set-Cookie"))
        self.assertIn("Secure", set_cookie)
        self.assertIn("HttpOnly", set_cookie)
        self.assertTrue(self.app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(self.app.config["SESSION_COOKIE_SAMESITE"], "Lax")

    def test_tls_private_key_is_not_exposed_through_routes(self):
        private_key = self.key_path.read_bytes()
        for path in ("/", "/auth/login", "/auth/register"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertNotIn(private_key, response.data)
            self.assertNotIn(b"BEGIN ENCRYPTED PRIVATE KEY", response.data)
            self.assertNotIn(b"BEGIN PRIVATE KEY", response.data)

    def test_ssl_context_loads_the_development_certificate(self):
        context = create_server_ssl_context()
        self.assertIsInstance(context, ssl.SSLContext)
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertTrue(self.cert_path.read_text(encoding="ascii").startswith("-----BEGIN CERTIFICATE-----"))
        self.assertTrue(self.key_path.read_text(encoding="ascii").startswith("-----BEGIN ENCRYPTED PRIVATE KEY-----"))

    def test_certificate_generation_does_not_overwrite_existing_files(self):
        with self.assertRaises(TlsError):
            generate_dev_tls_certificate()
