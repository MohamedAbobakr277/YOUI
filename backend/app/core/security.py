from datetime import datetime
import hashlib
import hmac
import secrets
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Response
import jwt

from app.config.settings import Settings, get_settings
from app.models.user import ensure_utc

_password_hasher = PasswordHasher()


class InvalidTokenError(Exception):
    """Raised when a JWT is missing, malformed, expired, or has invalid claims."""


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def create_access_token(
    *,
    user_id: str,
    session_id: str,
    jti: str,
    issued_at: datetime,
    expires_at: datetime,
    settings: Settings | None = None,
) -> str:
    """Create a signed JWT bound to a specific user and server-side session."""
    active_settings = settings or get_settings()
    if not active_settings.jwt_secret_key:
        raise ValueError("JWT_SECRET_KEY is not configured.")

    payload = {
        "sub": user_id,
        "sid": session_id,
        "jti": jti,
        "iat": int(ensure_utc(issued_at).timestamp()),
        "exp": int(ensure_utc(expires_at).timestamp()),
    }
    return jwt.encode(
        payload,
        active_settings.jwt_secret_key,
        algorithm=active_settings.jwt_algorithm,
    )


def decode_access_token(token: str, settings: Settings | None = None) -> dict[str, Any]:
    """Decode and validate JWT signature, expiry, and required session claims."""
    active_settings = settings or get_settings()
    if not token or not active_settings.jwt_secret_key:
        raise InvalidTokenError("Invalid authentication token.")

    try:
        payload = jwt.decode(
            token,
            active_settings.jwt_secret_key,
            algorithms=[active_settings.jwt_algorithm],
            options={"require": ["sub", "sid", "jti", "iat", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise InvalidTokenError("Invalid or expired authentication token.") from exc

    for claim in ("sub", "sid", "jti"):
        value = payload.get(claim)
        if not isinstance(value, str) or not value.strip():
            raise InvalidTokenError(f"Missing required token claim: {claim}")

    return payload


def _derive_csrf_key(secret: str) -> bytes:
    return hashlib.sha256(f"youi-csrf-v1:{secret}".encode("utf-8")).digest()


def generate_csrf_token(session_id: str, settings: Settings | None = None) -> str:
    """Generate a signed, session-bound CSRF token (nonce.hmac_hex)."""
    active_settings = settings or get_settings()
    secret = active_settings.effective_csrf_secret
    if not secret:
        raise ValueError("CSRF_SECRET_KEY or JWT_SECRET_KEY must be configured.")

    nonce = secrets.token_urlsafe(32)
    message = f"{session_id}:{nonce}".encode("utf-8")
    signature = hmac.new(_derive_csrf_key(secret), message, hashlib.sha256).hexdigest()
    return f"{nonce}.{signature}"


def verify_csrf_token(
    *,
    cookie_token: str | None,
    header_token: str | None,
    session_id: str,
    settings: Settings | None = None,
) -> bool:
    """Validate a signed, session-bound double-submit CSRF token in constant time."""
    active_settings = settings or get_settings()
    secret = active_settings.effective_csrf_secret
    if not cookie_token or not header_token or not session_id or not secret:
        return False

    if not hmac.compare_digest(cookie_token, header_token):
        return False

    nonce, sep, provided_sig = cookie_token.partition(".")
    if sep != "." or not nonce or len(provided_sig) != 64:
        return False

    message = f"{session_id}:{nonce}".encode("utf-8")
    expected_sig = hmac.new(_derive_csrf_key(secret), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(provided_sig, expected_sig)


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    csrf_token: str,
    max_age_seconds: int,
    settings: Settings | None = None,
) -> None:
    """Attach HttpOnly JWT auth cookie and readable session-bound CSRF cookie."""
    active_settings = settings or get_settings()
    common_kwargs: dict[str, Any] = {
        "max_age": max_age_seconds,
        "path": "/",
        "secure": active_settings.cookie_secure,
        "samesite": active_settings.cookie_samesite,
    }
    if active_settings.cookie_domain:
        common_kwargs["domain"] = active_settings.cookie_domain

    response.set_cookie(
        key=active_settings.auth_cookie_name,
        value=access_token,
        httponly=True,
        **common_kwargs,
    )
    response.set_cookie(
        key=active_settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        **common_kwargs,
    )


def clear_auth_cookies(response: Response, settings: Settings | None = None) -> None:
    """Clear auth and CSRF cookies using attributes matching set_auth_cookies."""
    active_settings = settings or get_settings()
    common_kwargs: dict[str, Any] = {
        "path": "/",
        "secure": active_settings.cookie_secure,
        "samesite": active_settings.cookie_samesite,
    }
    if active_settings.cookie_domain:
        common_kwargs["domain"] = active_settings.cookie_domain

    response.delete_cookie(
        key=active_settings.auth_cookie_name,
        httponly=True,
        **common_kwargs,
    )
    response.delete_cookie(
        key=active_settings.csrf_cookie_name,
        httponly=False,
        **common_kwargs,
    )
