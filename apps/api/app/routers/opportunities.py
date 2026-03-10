"""Opportunities router - list, detail, and filter bid opportunities."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from lindner_ai import generate_opportunity_brief
from lindner_auth import TokenData
from lindner_config import get_settings
from lindner_logging import get_logger
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore, get_storage
from app.core.security import get_current_user

logger = get_logger(__name__)
router = APIRouter()


def _sort_desc(items: list[dict], field: str) -> list[dict]:
    return sorted(items, key=lambda item: item.get(field) or "", reverse=True)


@router.get("/opportunities")
async def list_opportunities(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    status: str | None = Query(default=None),
    source_id: str | None = Query(default=None),
    min_score: float | None = Query(default=None, ge=0, le=100),
    max_score: float | None = Query(default=None, ge=0, le=100),
    state: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """
    List opportunities with optional filters.

    Supports filtering by status, source, score range, geography, and priority.
    Results are paginated.
    """
    filters = []

    if status:
        filters.append(("status", "==", status))
    if source_id:
        filters.append(("source_id", "==", source_id))
    if state:
        filters.append(("state", "==", state))
    if priority:
        filters.append(("match_priority", "==", priority))

    # Note: Firestore doesn't support range filters on different fields in one query.
    # For score range, filter client-side after fetching.
    query_filters = filters if filters else None
    if query_filters:
        all_results = db.list_all(
            "opportunities",
            filters=query_filters,
            limit=500,
        )
        all_results = _sort_desc(all_results, "detected_at")
    else:
        all_results = db.list_all(
            "opportunities",
            order_by="detected_at",
            direction="DESCENDING",
            limit=500,  # Cap at 500 for now; paginate in memory
        )

    # Apply score filters
    if min_score is not None:
        all_results = [r for r in all_results if (r.get("match_score") or 0) >= min_score]
    if max_score is not None:
        all_results = [r for r in all_results if (r.get("match_score") or 0) <= max_score]

    total = len(all_results)
    start = (page - 1) * page_size
    end = start + page_size
    page_results = all_results[start:end]

    return {
        "opportunities": page_results,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.get("/opportunities/{opportunity_id}")
async def get_opportunity(
    opportunity_id: str,
    db: FirestoreAdapter = Depends(get_firestore),
    storage=Depends(get_storage),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """
    Get full opportunity detail including match result, reviews, and attachment links.
    """
    opp, match = db.get_opportunity_with_match(opportunity_id)

    if not opp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Opportunity not found"
        )

    # Get analyst reviews
    reviews = db.list_all(
        "analyst_reviews",
        filters=[("opportunity_id", "==", opportunity_id)],
        limit=20,
    )
    reviews = _sort_desc(reviews, "created_at")[:20]

    # Generate signed URLs for attachments
    signed_attachments = []
    for att in opp.get("attachments", []):
        if att.get("gcs_path"):
            try:
                signed_url = storage.generate_signed_url(att["gcs_path"], expiration_minutes=60)
                signed_attachments.append({**att, "signed_url": signed_url})
            except Exception:
                signed_attachments.append(att)
        else:
            signed_attachments.append(att)

    # Get raw document for source snapshot info
    raw_doc = None
    if opp.get("raw_document_id"):
        raw_doc = db.get("raw_documents", opp["raw_document_id"])

    return {
        "opportunity": opp,
        "match": match,
        "reviews": reviews,
        "attachments": signed_attachments,
        "raw_document": {
            "id": raw_doc.get("id") if raw_doc else None,
            "gcs_path": raw_doc.get("gcs_path") if raw_doc else None,
            "fetched_at": raw_doc.get("fetched_at") if raw_doc else None,
        } if raw_doc else None,
    }


@router.get("/opportunities/{opportunity_id}/versions")
async def get_opportunity_versions(
    opportunity_id: str,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """Get the version history for an opportunity."""
    versions = db.list_all(
        "opportunity_versions",
        filters=[("opportunity_id", "==", opportunity_id)],
    )
    versions = sorted(versions, key=lambda version: version.get("version") or 0, reverse=True)
    return {"versions": versions, "total": len(versions)}


@router.get("/opportunities/{opportunity_id}/brief")
async def get_opportunity_brief(
    opportunity_id: str,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """Return a grounded executive brief for demo presentations."""
    opp, match = db.get_opportunity_with_match(opportunity_id)

    if not opp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Opportunity not found",
        )

    settings = get_settings()
    brief = await generate_opportunity_brief(
        opp,
        match,
        use_adk=settings.enable_demo_brief_agent,
        project_id=settings.gcp_project_id,
        location=settings.gcp_region,
        model=settings.demo_agent_model,
    )
    return brief.model_dump()
