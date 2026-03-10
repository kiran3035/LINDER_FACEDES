"""Alerts router - alert history and management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from lindner_auth import TokenData
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore
from app.core.security import get_current_user

router = APIRouter()


def _sort_desc(items: list[dict], field: str) -> list[dict]:
    return sorted(items, key=lambda item: item.get(field) or "", reverse=True)


@router.get("/alerts")
async def list_alerts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    alert_type: str | None = Query(default=None),
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """List alert events in reverse chronological order."""
    filters = []
    if alert_type:
        filters.append(("alert_type", "==", alert_type))

    query_filters = filters if filters else None
    if query_filters:
        all_alerts = db.list_all("alerts", filters=query_filters, limit=200)
        all_alerts = _sort_desc(all_alerts, "created_at")
    else:
        all_alerts = db.list_all(
            "alerts",
            order_by="created_at",
            direction="DESCENDING",
            limit=200,
        )

    total = len(all_alerts)
    start = (page - 1) * page_size
    return {
        "alerts": all_alerts[start: start + page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
