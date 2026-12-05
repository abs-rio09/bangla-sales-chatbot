"""Encrypt secrets (Facebook page tokens) before saving them in the database.

Set TOKEN_KEY in .env. Make one with:
  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
Keep it safe: without it, saved tokens can't be read (add the page token again).
Without TOKEN_KEY (local testing only) tokens are saved as plain text.
"""
import logging

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings

log = logging.getLogger(__name__)
_PREFIX = "enc1:"


def _fernet() -> Fernet | None:
    return Fernet(settings.token_key.encode()) if settings.token_key else None


def encrypt(value: str | None) -> str | None:
    if not value:
        return value
    f = _fernet()
    return _PREFIX + f.encrypt(value.encode()).decode() if f else value


def decrypt(stored: str | None) -> str | None:
    if not stored or not stored.startswith(_PREFIX):
        return stored  # empty, or saved as plain text
    f = _fernet()
    if f is None:
        log.error("A token is encrypted but TOKEN_KEY is not set")
        return None
    try:
        return f.decrypt(stored[len(_PREFIX):].encode()).decode()
    except InvalidToken:
        log.error("Could not decrypt a token: TOKEN_KEY changed?")
        return None
