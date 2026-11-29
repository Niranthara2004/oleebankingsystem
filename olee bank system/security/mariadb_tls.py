"""Verified MariaDB TLS helpers for the local university prototype.

Browser → Flask HTTPS (Stage 9A) is separate from Flask → MariaDB TLS (Stage 9B).
These certificates are dedicated to MariaDB and must not reuse the Flask or Apache keys.
"""

import ipaddress
import ssl
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


TLS_KEY_SIZE = 2048
CA_VALIDITY_DAYS = 1825
SERVER_VALIDITY_DAYS = 365

CA_CERT_NAME = "ca.pem"
CA_KEY_NAME = "ca-key.pem"
SERVER_CERT_NAME = "server-cert.pem"
SERVER_KEY_NAME = "server-key.pem"


class MariaDbTlsError(Exception):
    """A safe MariaDB TLS configuration or certificate-generation failure."""


def _build_name(common_name: str, organizational_unit: str) -> x509.Name:
    return x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "LK"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Olee SecureBank University Prototype"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, organizational_unit),
            x509.NameAttribute(NameOID.COMMON_NAME, common_name),
        ]
    )


def generate_mariadb_tls_material(directory: Path, ca_key_passphrase: str) -> None:
    """Generate a local MariaDB CA and server certificate once."""
    if not ca_key_passphrase:
        raise MariaDbTlsError("MariaDB TLS is not configured.")
    directory = Path(directory)
    ca_cert_path = directory / CA_CERT_NAME
    ca_key_path = directory / CA_KEY_NAME
    server_cert_path = directory / SERVER_CERT_NAME
    server_key_path = directory / SERVER_KEY_NAME
    if any(path.exists() for path in (ca_cert_path, ca_key_path, server_cert_path, server_key_path)):
        raise MariaDbTlsError("MariaDB TLS certificate files already exist; generation was not performed.")

    directory.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=TLS_KEY_SIZE)
    ca_name = _build_name("Olee SecureBank MariaDB Local CA", "MariaDB development CA")
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=CA_VALIDITY_DAYS))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .sign(ca_key, hashes.SHA256())
    )

    server_key = rsa.generate_private_key(public_exponent=65537, key_size=TLS_KEY_SIZE)
    server_name = _build_name("localhost", "MariaDB development server")
    server_cert = (
        x509.CertificateBuilder()
        .subject_name(server_name)
        .issuer_name(ca_name)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=SERVER_VALIDITY_DAYS))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("localhost"),
                    x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
                ]
            ),
            critical=False,
        )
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
        .sign(ca_key, hashes.SHA256())
    )

    ca_key_path.write_bytes(
        ca_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(ca_key_passphrase.encode("utf-8")),
        )
    )
    # mysqld must load this key at service start, so it is not passphrase-encrypted.
    server_key_path.write_bytes(
        server_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    ca_cert_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    server_cert_path.write_bytes(server_cert.public_bytes(serialization.Encoding.PEM))


def create_mariadb_client_ssl_context(ca_path: str) -> ssl.SSLContext:
    """Create a verified TLS client context using the dedicated MariaDB CA."""
    if not isinstance(ca_path, str) or not ca_path:
        raise MariaDbTlsError("MariaDB TLS is not configured.")
    certificate_authority = Path(ca_path)
    if not certificate_authority.is_file():
        raise MariaDbTlsError("MariaDB TLS is not configured.")
    context = ssl.create_default_context(cafile=str(certificate_authority))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.verify_mode = ssl.CERT_REQUIRED
    context.check_hostname = True
    if context.verify_mode != ssl.CERT_REQUIRED or not context.check_hostname:
        raise MariaDbTlsError("MariaDB TLS is not configured.")
    return context


def is_sqlite_uri(uri: object) -> bool:
    """Return whether the configured SQLAlchemy URI is SQLite."""
    driver = getattr(uri, "drivername", None)
    return str(driver or uri).startswith("sqlite")
