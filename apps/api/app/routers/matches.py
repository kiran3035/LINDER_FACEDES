"""Matches router - scored/matched opportunities queue."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from lindner_auth import TokenData
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore
from app.core.security import get_current_user

router = APIRouter()


@router.get("/matches")
async def list_matches(
    min_score: float = Query(default=40.0, ge=0, le=100),
    priority: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """
    List matched opportunities above score threshold.

    Default: show opportunities with score >= 40 (MEDIUM or higher).
    """
    # Get opportunities with match scores
    opps = db.list_all(
        "opportunities",
        filters=[("match_score", ">=", min_score)],
        order_by="match_score",
        direction="DESCENDING",
        limit=200,
    )

    if priority:
        opps = [o for o in opps if o.get("match_priority") == priority]

    total = len(opps)
    start = (page - 1) * page_size
    page_results = opps[start: start + page_size]

    # Enrich with match details
    enriched = []
    for opp in page_results:
        match = db.get("matches", opp["id"])
        enriched.append({
            "opportunity": opp,
            "match": match,
        })

    return {
        "matches": enriched,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/matches/summary")
async def get_match_summary(
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """Summary statistics for the matched opportunities queue."""
    critical = db.count("opportunities", [("match_priority", "==", "critical")])
    high = db.count("opportunities", [("match_priority", "==", "high")])
    medium = db.count("opportunities", [("match_priority", "==", "medium")])
    total_new = db.count("opportunities", [("status", "==", "new")])
    total_active = db.count("opportunities", [("status", "==", "active")])

    return {
        "by_priority": {
            "critical": critical,
            "high": high,
            "medium": medium,
        },
        "new_opportunities": total_new,
        "active_opportunities": total_active,
    }
