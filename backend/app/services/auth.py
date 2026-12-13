"""Password hashing and opaque server-side session helpers."""

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError


_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Return an Argon2id hash for a plaintext password."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password without returning verification details to callers."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def new_session_token() -> str:
    """Generate an unguessable browser session token."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """Return the database-safe digest of an opaque token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()