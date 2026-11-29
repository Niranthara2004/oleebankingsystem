"""Stage 9B tests for verified MariaDB TLS client configuration."""

import inspect
import ssl
from pathlib import Path
import tempfile
import unittest

from app import create_app
from security.mariadb_tls import generate_mariadb_tls_material


class MariaDbTlsTests(unittest.TestCase):
    def setUp(self):
        self.tls_directory = tempfile.TemporaryDirectory()
        self.directory = Path(self.tls_directory.name)
        generate_mariadb_tls_material(self.directory, "test-mariadb-ca-passphrase")
        self.ca_path = str(self.directory / "ca.pem")

    def tearDown(self):
        self.tls_directory.cleanup()

    def test_sqlite_tests_do_not_receive_mariadb_ssl_options(self):
        app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "MARIADB_SSL_CA": self.ca_path,
            }
        )
        engine_options = app.config.get("SQLALCHEMY_ENGINE_OPTIONS") or {}
        connect_args = engine_options.get("connect_args") or {}
        self.assertNotIn("ssl", connect_args)

    def test_mysql_client_uses_verified_ssl_context(self):
        app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "mysql+pymysql://olee_app@127.0.0.1/olee_securebank",
                "MARIADB_SSL_CA": self.ca_path,
            }
        )
        context = app.config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"]["ssl"]
        self.assertIsInstance(context, ssl.SSLContext)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertNotEqual(context.verify_mode, ssl.CERT_NONE)

    def test_helper_source_does_not_disable_verification(self):
        source = inspect.getsource(__import__("security.mariadb_tls", fromlist=["*"]))
        self.assertNotIn("CERT_NONE", source)
        self.assertIn("CERT_REQUIRED", source)
        self.assertIn("check_hostname = True", source)
