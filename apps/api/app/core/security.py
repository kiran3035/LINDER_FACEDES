"""
Security utilities - JWT verification and admin-only guards.

Swap auth implementation here to migrate from JWT to Google Identity Platform:
  Replace get_current_user() with Google Identity Platform token verification.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from lindner_auth import decode_access_token, AuthError, TokenData
from lindner_config import get_settings

bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> TokenData:
    """
    FastAPI dependency: verify Bearer token and return decoded claims.

    Raises 401 if token is invalid or expired.
    """
    settings = get_settings()
    try:
        token_data = decode_access_token(
            credentials.credentials,
            secret_key=settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        return token_data
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.message,
            headers={"WWW-Authenticate": "Bearer"},
        )


async def require_admin(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """
    FastAPI dependency: require admin role.

    Raises 403 if user is not an admin.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


async def require_analyst(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """FastAPI dependency: require analyst or admin role."""
    if current_user.role not in ("admin", "analyst"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Analyst or admin access required",
        )
    return current_user
