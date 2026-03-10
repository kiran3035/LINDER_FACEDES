"""Settings router - interest profile and system configuration."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends

from lindner_auth import TokenData
from lindner_logging import get_logger
from lindner_schemas import InterestProfile
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore
from app.core.security import get_current_user, require_admin

logger = get_logger(__name__)
router = APIRouter()


@router.get("/settings/profile")
async def get_interest_profile(
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """Get the active Lindner Facades interest profile."""
    profile_data = db.get_interest_profile()
    if not profile_data:
        # Return default profile if none configured
        default_profile = InterestProfile()
        return default_profile.to_firestore()
    return profile_data


@router.put("/settings/profile")
async def update_interest_profile(
    body: InterestProfile,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_admin),
) -> dict:
    """Update the interest profile. Admin only."""
    body.updated_at = datetime.utcnow()
    body.updated_by = current_user.user_id

    profile_data = body.to_firestore()
    db.save_interest_profile(profile_data)

    logger.info("Interest profile updated", extra={"updated_by": current_user.email})
    return profile_data


@router.post("/settings/profile/reset")
async def reset_interest_profile(
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_admin),
) -> dict:
    """Reset interest profile to Lindner Facades defaults. Admin only."""
    default_profile = InterestProfile()
    default_profile.updated_by = current_user.user_id
    default_profile.updated_at = datetime.utcnow()

    profile_data = default_profile.to_firestore()
    db.save_interest_profile(profile_data)

    logger.info("Interest profile reset to defaults")
    return profile_data


@router.get("/settings/stats")
async def get_system_stats(
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """Get system-wide statistics for the dashboard summary."""
    total_sources = db.count("sources")
    active_sources = db.count("sources", [("enabled", "==", True)])
    total_opportunities = db.count("opportunities")
    new_opportunities = db.count("opportunities", [("status", "==", "new")])
    high_priority = db.count(
        "opportunities",
        [("match_priority", "in", ["critical", "high"])]
    )
    total_crawl_runs = db.count("crawl_runs")

    return {
        "sources": {
            "total": total_sources,
            "active": active_sources,
        },
        "opportunities": {
            "total": total_opportunities,
            "new": new_opportunities,
            "high_priority": high_priority,
        },
        "crawl_runs": {
            "total": total_crawl_runs,
        },
    }
