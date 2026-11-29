"""RSA-2048 transaction signing and verification helpers."""

import json
from decimal import Decimal
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from flask import current_app

from models.transaction import Transaction


RSA_KEY_SIZE = 2048


class SignatureError(Exception):
    """A safe signing or key-management failure."""


def _resolve_path(config_name: str) -> Path:
    """Resolve a configured key path within the local application project."""
    configured_path = current_app.config.get(config_name)
    if not isinstance(configured_path, str) or not configured_path:
        raise SignatureError("Signing is not configured.")
    path = Path(configured_path)
    return path if path.is_absolute() else Path(current_app.root_path) / path


def _private_key_password() -> bytes:
    """Load the local private-key passphrase without exposing it."""
    passphrase = current_app.config.get("RSA_PRIVATE_KEY_PASSPHRASE")
    if not isinstance(passphrase, str) or not passphrase:
        raise SignatureError("Signing is not configured.")
    return passphrase.encode("utf-8")


def generate_rsa_key_pair() -> None:
    """Generate a passphrase-protected local RSA-2048 key pair without overwriting keys."""
    private_path = _resolve_path("RSA_PRIVATE_KEY_PATH")
    public_path = _resolve_path("RSA_PUBLIC_KEY_PATH")
    if private_path.exists() or public_path.exists():
        raise SignatureError("RSA key files already exist; generation was not performed.")

    private_path.parent.mkdir(parents=True, exist_ok=True)
    public_path.parent.mkdir(parents=True, exist_ok=True)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=RSA_KEY_SIZE)
    private_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(_private_key_password()),
        )
    )
    public_path.write_bytes(
        private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )


def load_private_key() -> rsa.RSAPrivateKey:
    """Load the configured protected RSA-2048 private key."""
    try:
        key = serialization.load_pem_private_key(
            _resolve_path("RSA_PRIVATE_KEY_PATH").read_bytes(),
            password=_private_key_password(),
        )
    except (OSError, TypeError, ValueError):
        raise SignatureError("Signing is not configured.") from None
    if not isinstance(key, rsa.RSAPrivateKey) or key.key_size != RSA_KEY_SIZE:
        raise SignatureError("Signing is not configured.")
    return key


def load_public_key() -> rsa.RSAPublicKey:
    """Load the configured RSA-2048 public key for signature verification."""
    try:
        key = serialization.load_pem_public_key(_resolve_path("RSA_PUBLIC_KEY_PATH").read_bytes())
    except (OSError, TypeError, ValueError):
        raise SignatureError("Signature verification is not configured.") from None
    if not isinstance(key, rsa.RSAPublicKey) or key.key_size != RSA_KEY_SIZE:
        raise SignatureError("Signature verification is not configured.")
    return key


def canonical_transaction_data(transaction: Transaction) -> bytes:
    """Build deterministic security-relevant transaction data for signing."""
    if transaction.created_at is None:
        raise SignatureError("Transaction data is incomplete.")
    data = {
        "amount": format(Decimal(transaction.amount), ".2f"),
        "created_at": transaction.created_at.strftime("%Y-%m-%dT%H:%M:%S"),
        "receiver_account_id": transaction.receiver_account_id,
        "reference": transaction.reference,
        "sender_account_id": transaction.sender_account_id,
        "status": transaction.status,
        "transaction_type": "payment",
    }
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def sign_transaction(transaction: Transaction) -> bytes:
    """Create an RSA-PSS/SHA-256 signature for a transaction on the server."""
    return load_private_key().sign(
        canonical_transaction_data(transaction),
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
        hashes.SHA256(),
    )


def verify_transaction_signature(transaction: Transaction) -> bool:
    """Return whether a stored transaction signature is valid, without raising to callers."""
    if not transaction.signature:
        return False
    try:
        load_public_key().verify(
            bytes(transaction.signature),
            canonical_transaction_data(transaction),
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
            hashes.SHA256(),
        )
        return True
    except (InvalidSignature, SignatureError, TypeError, ValueError):
        return False
