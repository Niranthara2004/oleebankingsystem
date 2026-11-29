"""AES-256-GCM encryption for selected sensitive Olee SecureBank data."""

import base64
import binascii
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from flask import current_app


NONCE_LENGTH = 12
ENVELOPE_VERSION = "v1"
TRANSACTION_DESCRIPTION_AAD = b"olee-securebank:transaction-description:v1"


class EncryptionError(Exception):
    """A safe encryption or decryption failure."""


def _load_key() -> bytes:
    """Load and validate the Base64-encoded AES-256 key from application config."""
    encoded_key = current_app.config.get("AES_GCM_KEY_BASE64")
    if not isinstance(encoded_key, str):
        raise EncryptionError("Encryption is not configured.")
    try:
        key = base64.b64decode(encoded_key, validate=True)
    except (binascii.Error, ValueError):
        raise EncryptionError("Encryption is not configured.") from None
    if len(key) != 32:
        raise EncryptionError("Encryption is not configured.")
    return key


def encrypt_text(plaintext: str, *, associated_data: bytes = TRANSACTION_DESCRIPTION_AAD) -> str:
    """Encrypt text using AES-256-GCM and return a self-contained database envelope."""
    if not isinstance(plaintext, str):
        raise EncryptionError("Encryption input is invalid.")
    nonce = os.urandom(NONCE_LENGTH)
    # AESGCM.encrypt appends the 128-bit authentication tag to the ciphertext.
    ciphertext_and_tag = AESGCM(_load_key()).encrypt(nonce, plaintext.encode("utf-8"), associated_data)
    return ".".join(
        (
            ENVELOPE_VERSION,
            base64.b64encode(nonce).decode("ascii"),
            base64.b64encode(ciphertext_and_tag).decode("ascii"),
        )
    )


def decrypt_text(envelope: str, *, associated_data: bytes = TRANSACTION_DESCRIPTION_AAD) -> str:
    """Verify and decrypt an AES-256-GCM database envelope."""
    try:
        version, encoded_nonce, encoded_ciphertext = envelope.split(".")
        if version != ENVELOPE_VERSION:
            raise ValueError
        nonce = base64.b64decode(encoded_nonce, validate=True)
        ciphertext_and_tag = base64.b64decode(encoded_ciphertext, validate=True)
        if len(nonce) != NONCE_LENGTH:
            raise ValueError
        plaintext = AESGCM(_load_key()).decrypt(nonce, ciphertext_and_tag, associated_data)
        return plaintext.decode("utf-8")
    except (AttributeError, ValueError, UnicodeDecodeError, binascii.Error, InvalidTag):
        # Do not disclose whether the envelope, tag, or key configuration was invalid.
        raise EncryptionError("Protected data could not be decrypted.") from None
