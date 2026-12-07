"""Interoperability with bcryptjs."""

import bcrypt
from django.conf import settings


def hash_password(raw: str) -> str:
    """Use the bcryptjs 72-byte input convention, including multi-byte text."""
    return bcrypt.hashpw(
        raw.encode()[:72], bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    ).decode()


def verify_password(raw: str, encoded: str | None) -> bool:
    """OAuth and invalid digests never authenticate with a password."""
    if not encoded or not encoded.startswith(("$2a$", "$2b$")):
        return False
    try:
        return bcrypt.checkpw(raw.encode()[:72], encoded.encode())
    except ValueError:
        return False
