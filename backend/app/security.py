"""Password hashing and JWT creation/verification.

Pure functions: no FastAPI, no database. This is the only module that uses the
hashing and JWT libraries, so swapping either library only changes this file.
"""

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings

# ---- Passwords ---------------------------------------------------------------
# Argon2: a deliberately slow, salted hash. Slow makes guessing passwords from a
# stolen database expensive; the random salt means two users with the same
# password get different hashes.
_password_hash = PasswordHash.recommended()

# Used when a login email doesn't exist, so the response takes as long as a real
# password check. Otherwise response timing would reveal which emails exist.
_DUMMY_HASH = _password_hash.hash("dummy-password-for-timing")


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str | None) -> bool:
    """True if `password` matches the hash. Pass None for an unknown user."""
    if hashed_password is None:
        _password_hash.verify(password, _DUMMY_HASH)
        return False
    return _password_hash.verify(password, hashed_password)


# ---- JWT access tokens -------------------------------------------------------
# Re-exported so callers can catch token errors without importing `jwt` directly.
InvalidTokenError = jwt.InvalidTokenError


def create_access_token(user_id: int) -> str:
    """Signed token proving "this request is from user <user_id>" until it expires.

    The payload is only signed, not encrypted: anyone can read it, so it holds
    just the user id. Role and other details are loaded fresh from the database
    on each request, so changes take effect immediately.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # "subject": who the token is about (JWT spec wants a string)
        "type": "access",     # leaves room for refresh tokens later
        "iat": now,           # issued at
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    """Return the user id inside a valid token.

    Raises InvalidTokenError if the signature is wrong, the token has expired,
    or the payload isn't what we issued.
    """
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        # Only accept the algorithm we sign with. Never let the token's own
        # header choose the algorithm (a classic JWT attack).
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "exp", "iat"]},
    )
    if payload.get("type") != "access":
        raise InvalidTokenError("Not an access token")
    try:
        return int(payload["sub"])
    except ValueError:
        raise InvalidTokenError("Invalid subject")
