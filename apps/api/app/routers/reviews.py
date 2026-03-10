"""Reviews router - analyst actions on opportunities."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from lindner_auth import TokenData
from lindner_logging import get_logger
from lindner_schemas import ReviewAction
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore
from app.core.security import require_analyst

logger = get_logger(__name__)
router = APIRouter()


def _sort_desc(items: list[dict], field: str) -> list[dict]:
    return sorted(items, key=lambda item: item.get(field) or "", reverse=True)


class ReviewRequest(BaseModel):
    action: str
    notes: str = ""
    priority: str | None = None
    snooze_until: datetime | None = None
    internal_rating: int | None = None


@router.post("/opportunities/{opportunity_id}/review", status_code=status.HTTP_201_CREATED)
async def submit_review(
    opportunity_id: str,
    body: ReviewRequest,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_analyst),
) -> dict:
    """
    Submit an analyst review action on an opportunity.

    Actions: approve | reject | snooze | assign_priority | mark_false_positive | note
    """
    # Validate action
    valid_actions = [a.value for a in ReviewAction]
    if body.action not in valid_actions:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid action. Must be one of: {valid_actions}",
        )

    # Verify opportunity exists
    opp = db.get("opportunities", opportunity_id)
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")

    review_id = str(uuid.uuid4())
    review = {
        "id": review_id,
        "opportunity_id": opportunity_id,
        "analyst_id": current_user.user_id,
        "analyst_name": current_user.email,
        "action": body.action,
        "notes": body.notes,
        "priority": body.priority,
        "snooze_until": body.snooze_until.isoformat() if body.snooze_until else None,
        "internal_rating": body.internal_rating,
        "created_at": datetime.utcnow().isoformat(),
    }

    db.set("analyst_reviews", review_id, review)

    # Update opportunity status based on action
    status_updates: dict = {"updated_at": datetime.utcnow().isoformat()}
    if body.action == "approve":
        status_updates["status"] = "under_review"
    elif body.action == "reject":
        status_updates["status"] = "closed"
    elif body.action == "mark_false_positive":
        status_updates["status"] = "closed"
    elif body.action == "assign_priority" and body.priority:
        status_updates["match_priority"] = body.priority
    elif body.action == "snooze":
        status_updates["status"] = "active"  # Keep active but snoozed

    if status_updates:
        db.update("opportunities", opportunity_id, status_updates)

    logger.info(
        "Review submitted",
        extra={
            "review_id": review_id,
            "opportunity_id": opportunity_id,
            "action": body.action,
            "analyst": current_user.email,
        }
    )

    return review


@router.get("/opportunities/{opportunity_id}/reviews")
async def get_reviews(
    opportunity_id: str,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_analyst),
) -> dict:
    """Get all analyst reviews for an opportunity."""
    reviews = db.list_all(
        "analyst_reviews",
        filters=[("opportunity_id", "==", opportunity_id)],
    )
    reviews = _sort_desc(reviews, "created_at")
    return {"reviews": reviews, "total": len(reviews)}
