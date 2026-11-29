"""Argon2id password hashing and verification helpers."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.low_level import Type


# Parameters follow the OWASP Argon2id minimum profile: 19 MiB memory, two passes,
# one parallel lane. The library generates a fresh random salt for every hash.
password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=19_456,
    parallelism=1,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)


def hash_password(password: str) -> str:
    """Create an Argon2id hash. Call only when persisting a new password."""
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Safely verify a password against an Argon2id hash."""
    try:
        return password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerificationError):
        # Treat malformed hashes and mismatches as an unsuccessful authentication.
        return False
