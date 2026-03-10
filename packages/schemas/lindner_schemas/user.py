"""User model for admin authentication."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class UserRole(str, Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class User(BaseModel):
    """Platform user. Passwords are always stored as bcrypt hashes."""

    id: str
    email: str = Field(description="User email address (login identifier)")
    display_name: str = Field(default="")
    role: UserRole = Field(default=UserRole.ANALYST)

    # Never expose this in API responses
    password_hash: str = Field(description="bcrypt hash of password", exclude=True)

    # Alert preferences
    email_notifications: bool = Field(default=True)
    digest_recipient: bool = Field(default=True)
    urgent_alerts: bool = Field(default=True)

    active: bool = Field(default=True)
    last_login_at: datetime | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True

    def to_firestore(self) -> dict[str, Any]:
        """Include password_hash for storage (excluded from API serialization)."""
        data = self.model_dump(
            mode="json",
            exclude_none=False,
            exclude={"password_hash"},
        )
        data["password_hash"] = self.password_hash
        return data

    def to_api_response(self) -> dict[str, Any]:
        """Exclude sensitive fields for API responses."""
        return self.model_dump(mode="json", exclude={"password_hash"})

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "User":
        data["id"] = doc_id
        return cls(**data)
