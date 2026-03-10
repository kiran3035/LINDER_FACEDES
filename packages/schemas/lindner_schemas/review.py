"""Analyst review models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ReviewAction(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    SNOOZE = "snooze"
    ASSIGN_PRIORITY = "assign_priority"
    MARK_FALSE_POSITIVE = "mark_false_positive"
    REQUEST_MORE_INFO = "request_more_info"
    NOTE = "note"


class AnalystReview(BaseModel):
    """A human analyst action on an opportunity."""

    id: str
    opportunity_id: str
    analyst_id: str
    analyst_name: str = Field(default="")

    action: ReviewAction
    priority: str | None = Field(
        default=None,
        description="Set when action=assign_priority: critical|high|medium|low"
    )
    snooze_until: datetime | None = Field(
        default=None,
        description="Set when action=snooze"
    )

    notes: str = Field(default="", max_length=5000)
    internal_rating: int | None = Field(default=None, ge=1, le=5)

    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "AnalystReview":
        data["id"] = doc_id
        return cls(**data)
