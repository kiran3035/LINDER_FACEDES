"""Auth router - login and token management."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from lindner_auth import create_access_token, verify_password, TokenData
from lindner_config import get_settings
from lindner_logging import get_logger
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore
from app.core.security import get_current_user

logger = get_logger(__name__)
router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    role: str
    expires_in: int


class MeResponse(BaseModel):
    user_id: str
    email: str
    role: str
    display_name: str


@router.post("/auth/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    db: FirestoreAdapter = Depends(get_firestore),
) -> LoginResponse:
    """
    Authenticate with email and password.

    Returns a JWT access token valid for 8 hours.
    """
    settings = get_settings()

    # Input validation
    if not body.email or not body.password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email and password required",
        )

    # Look up user
    user_data = db.get_user_by_email(body.email.lower().strip())
    if not user_data:
        # Don't reveal whether email exists
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not user_data.get("active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled",
        )

    # Verify password
    if not verify_password(body.password, user_data.get("password_hash", "")):
        logger.warning("Failed login attempt", extra={"email": body.email})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    # Update last_login_at
    db.update("users", user_data["id"], {"last_login_at": datetime.utcnow().isoformat()})

    # Issue token
    expires = settings.jwt_access_token_expire_minutes
    token = create_access_token(
        user_id=user_data["id"],
        email=user_data["email"],
        role=user_data.get("role", "analyst"),
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        expires_minutes=expires,
    )

    logger.info("User logged in", extra={"user_id": user_data["id"], "role": user_data.get("role")})

    return LoginResponse(
        access_token=token,
        user_id=user_data["id"],
        email=user_data["email"],
        role=user_data.get("role", "analyst"),
        expires_in=expires * 60,
    )


@router.get("/auth/me", response_model=MeResponse)
async def get_me(current_user: TokenData = Depends(get_current_user)) -> MeResponse:
    """Return info about the currently authenticated user."""
    return MeResponse(
        user_id=current_user.user_id,
        email=current_user.email,
        role=current_user.role,
        display_name=current_user.email.split("@")[0],
    )


@router.post("/auth/logout")
async def logout(current_user: TokenData = Depends(get_current_user)) -> dict:
    """
    Logout endpoint. JWT tokens are stateless so we can't invalidate them
    server-side in this demo. The client should delete the token locally.

    Future: implement token blocklist in Firestore or Redis for true invalidation.
    """
    logger.info("User logged out", extra={"user_id": current_user.user_id})
    return {"message": "Logged out. Please delete your token client-side."}
