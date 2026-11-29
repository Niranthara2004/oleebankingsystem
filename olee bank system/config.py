"""Environment-based configuration for Olee SecureBank."""

import os
from datetime import timedelta

from dotenv import load_dotenv
from sqlalchemy.engine import URL


# Load local development configuration before Config reads environment values.
load_dotenv()


class Config:
    """Keep environment-specific settings outside source control."""

    SECRET_KEY = os.getenv("SECRET_KEY")
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    # Stage 9A: local HTTPS for the university prototype. The certificate is self-signed.
    HTTPS_ENABLED = os.getenv("HTTPS_ENABLED", "false").lower() == "true"
    TLS_CERT_PATH = os.getenv("TLS_CERT_PATH", "certs/dev-cert.pem")
    TLS_KEY_PATH = os.getenv("TLS_KEY_PATH", "certs/dev-key.pem")
    TLS_PRIVATE_KEY_PASSPHRASE = os.getenv("TLS_PRIVATE_KEY_PASSPHRASE")

    # Cookie protections needed once credential verification is enabled in Stage 4.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Browsers should send the session cookie only over TLS when HTTPS is enabled.
    SESSION_COOKIE_SECURE = os.getenv(
        "SESSION_COOKIE_SECURE",
        "true" if HTTPS_ENABLED else "false",
    ).lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_REFRESH_EACH_REQUEST = False
    # Base64-encoded 32-byte AES-256-GCM key. Kept in .env, never the database.
    AES_GCM_KEY_BASE64 = os.getenv("AES_GCM_KEY_BASE64")
    # Separate AES-256-GCM key for encrypted database backups. Never reuse the transaction key.
    BACKUP_KEY_BASE64 = os.getenv("BACKUP_KEY_BASE64")
    RSA_PRIVATE_KEY_PATH = os.getenv("RSA_PRIVATE_KEY_PATH", "keys/rsa_private_key.pem")
    RSA_PUBLIC_KEY_PATH = os.getenv("RSA_PUBLIC_KEY_PATH", "keys/rsa_public_key.pem")
    RSA_PRIVATE_KEY_PASSPHRASE = os.getenv("RSA_PRIVATE_KEY_PASSPHRASE")

    # Stage 9B: Flask verifies MariaDB using this CA. The MariaDB private key stays on the server.
    MARIADB_SSL_CA = os.getenv("MARIADB_SSL_CA")
    MARIADB_TLS_DIR = os.getenv("MARIADB_TLS_DIR", r"C:\xampp\mysql\tls")
    MARIADB_CA_KEY_PASSPHRASE = os.getenv("MARIADB_CA_KEY_PASSPHRASE")

    # This uses the dedicated least-privilege MariaDB application account, never MySQL root.
    DB_NAME = os.getenv("DB_NAME")
    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
