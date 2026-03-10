"""Crawls router - trigger crawl jobs and view crawl history."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from lindner_auth import TokenData
from lindner_config import get_settings
from lindner_logging import get_logger
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore
from app.core.security import require_admin, get_current_user

logger = get_logger(__name__)
router = APIRouter()


def _sort_desc(items: list[dict], field: str) -> list[dict]:
    return sorted(items, key=lambda item: item.get(field) or "", reverse=True)


class TriggerCrawlRequest(BaseModel):
    source_id: str | None = None  # None = crawl all active sources


@router.post("/crawls/trigger", status_code=status.HTTP_202_ACCEPTED)
async def trigger_crawl(
    body: TriggerCrawlRequest,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_admin),
) -> dict:
    """
    Trigger a crawl job for one or all active sources.

    Publishes a message to the crawl Pub/Sub topic, which the worker
    will consume. This is non-blocking (returns 202 immediately).
    """
    settings = get_settings()

    message = {
        "trigger": "api",
        "triggered_by": current_user.user_id,
        "job": "crawl_all" if not body.source_id else "crawl_source",
        "source_id": body.source_id,
    }

    try:
        from google.cloud import pubsub_v1

        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(
            settings.gcp_project_id,
            settings.crawl_requests_topic,
        )
        data = json.dumps(message).encode("utf-8")
        future = publisher.publish(topic_path, data, source="api")
        message_id = future.result(timeout=5.0)

        logger.info(
            "Crawl triggered via Pub/Sub",
            extra={"source_id": body.source_id, "message_id": message_id}
        )
        return {
            "status": "accepted",
            "message": "Crawl job queued",
            "pubsub_message_id": message_id,
        }

    except Exception as exc:
        logger.warning(
            "Pub/Sub not available; logging trigger",
            extra={"error": str(exc), "message": message}
        )
        # In local dev, just acknowledge
        return {
            "status": "accepted",
            "message": "Crawl trigger logged (Pub/Sub not configured in dev mode)",
        }


@router.get("/crawls")
async def list_crawl_runs(
    source_id: str | None = None,
    limit: int = 50,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """List recent crawl runs."""
    filters = []
    if source_id:
        filters.append(("source_id", "==", source_id))

    query_filters = filters if filters else None
    if query_filters:
        runs = db.list_all("crawl_runs", filters=query_filters, limit=limit)
        runs = _sort_desc(runs, "started_at")[:limit]
    else:
        runs = db.list_all(
            "crawl_runs",
            order_by="started_at",
            direction="DESCENDING",
            limit=limit,
        )
    return {"crawl_runs": runs, "total": len(runs)}


@router.get("/crawls/{run_id}")
async def get_crawl_run(
    run_id: str,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """Get detail for a specific crawl run."""
    run = db.get("crawl_runs", run_id)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Crawl run not found")
    return run
