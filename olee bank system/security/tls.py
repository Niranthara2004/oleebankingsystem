"""Local development HTTPS/TLS helpers for the university prototype.

The certificate generated here is self-signed and is intended only for the
Olee SecureBank coursework demo. It is not a publicly trusted certificate.
"""

import ipaddress
import ssl
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from flask import current_app


TLS_KEY_SIZE = 2048
CERTIFICATE_VALIDITY_DAYS = 365


class TlsError(Exception):
    """A safe TLS configuration or certificate-generation failure."""


def _resolve_path(config_name: str) -> Path:
    """Resolve a configured TLS path within the local application project."""
    configured_path = current_app.config.get(config_name)
    if not isinstance(configured_path, str) or not configured_path:
        raise TlsError("HTTPS is not configured.")
    path = Path(configured_path)
    return path if path.is_absolute() else Path(current_app.root_path) / path


def _private_key_password() -> bytes:
    """Load the local TLS private-key passphrase without exposing it."""
    passphrase = current_app.config.get("TLS_PRIVATE_KEY_PASSPHRASE")
    if not isinstance(passphrase, str) or not passphrase:
        raise TlsError("HTTPS is not configured.")
    return passphrase.encode("utf-8")


def generate_dev_tls_certificate() -> None:
    """Generate a passphrase-protected local development certificate once."""
    cert_path = _resolve_path("TLS_CERT_PATH")
    key_path = _resolve_path("TLS_KEY_PATH")
    if cert_path.exists() or key_path.exists():
        raise TlsError("TLS certificate files already exist; generation was not performed.")

    cert_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=TLS_KEY_SIZE)
    now = datetime.now(timezone.utc)
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "LK"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Olee SecureBank University Prototype"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Development self-signed certificate"),
            x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
        ]
    )
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=CERTIFICATE_VALIDITY_DAYS))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("localhost"),
                    x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
                ]
            ),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(private_key, hashes.SHA256())
    )

    key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(_private_key_password()),
        )
    )
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))


def create_server_ssl_context() -> ssl.SSLContext:
    """Load the configured development certificate without exposing the private key."""
    cert_path = _resolve_path("TLS_CERT_PATH")
    key_path = _resolve_path("TLS_KEY_PATH")
    password = _private_key_password()
    try:
        # Decrypt with cryptography so the on-disk PKCS#8 format does not have to match OpenSSL.
        private_key = serialization.load_pem_private_key(key_path.read_bytes(), password=password)
        if not isinstance(private_key, rsa.RSAPrivateKey) or private_key.key_size != TLS_KEY_SIZE:
            raise TlsError("HTTPS is not configured.")
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        try:
            context.load_cert_chain(
                certfile=str(cert_path),
                keyfile=str(key_path),
                password=password.decode("utf-8"),
            )
        except ssl.SSLError:
            unencrypted_key = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
            with tempfile.TemporaryDirectory() as temporary_directory:
                temporary_key = Path(temporary_directory) / "dev-key.pem"
                temporary_key.write_bytes(unencrypted_key)
                context.load_cert_chain(certfile=str(cert_path), keyfile=str(temporary_key))
    except TlsError:
        raise
    except (OSError, ssl.SSLError, TypeError, ValueError):
        raise TlsError("HTTPS is not configured.") from None
    return context
