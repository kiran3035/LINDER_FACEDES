"""JWT token creation and validation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pydantic import BaseModel


class TokenData(BaseModel):
    """Decoded JWT claims."""

    user_id: str
    email: str
    role: str
    exp: int


class AuthError(Exception):
    """Raised on authentication failures."""

    def __init__(self, message: str, status_code: int = 401) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def create_access_token(
    user_id: str,
    email: str,
    role: str,
    secret_key: str,
    algorithm: str = "HS256",
    expires_minutes: int = 480,
) -> str:
    """
    Create a signed JWT access token.

    Args:
        user_id: Firestore user document ID
        email: User email address
        role: User role (admin | analyst | viewer)
        secret_key: JWT signing secret
        algorithm: JWT algorithm (default HS256)
        expires_minutes: Token validity in minutes (default 8 hours)

    Returns:
        Encoded JWT string
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload: dict[str, Any] = {
        "sub": user_id,
        "email": email,
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, secret_key, algorithm=algorithm)


def decode_access_token(
    token: str,
    secret_key: str,
    algorithm: str = "HS256",
) -> TokenData:
    """
    Decode and validate a JWT access token.

    Args:
        token: Encoded JWT string
        secret_key: JWT signing secret
        algorithm: JWT algorithm

    Returns:
        TokenData with decoded claims

    Raises:
        AuthError: If token is invalid, expired, or malformed
    """
    try:
        payload = jwt.decode(token, secret_key, algorithms=[algorithm])
        return TokenData(
            user_id=payload["sub"],
            email=payload["email"],
            role=payload["role"],
            exp=payload["exp"],
        )
    except jwt.ExpiredSignatureError:
        raise AuthError("Token has expired", status_code=401)
    except jwt.InvalidTokenError as exc:
        raise AuthError(f"Invalid token: {exc}", status_code=401)
