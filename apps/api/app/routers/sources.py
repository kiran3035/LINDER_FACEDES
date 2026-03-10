"""Sources router - CRUD for monitored bid sources."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, HttpUrl, model_validator

from lindner_auth import TokenData
from lindner_logging import get_logger
from lindner_schemas import Source, SourceType
from lindner_storage import FirestoreAdapter

from app.core.dependencies import get_firestore
from app.core.security import get_current_user, require_admin

logger = get_logger(__name__)
router = APIRouter()

SOURCES_COLLECTION = "sources"


class SourceCreateRequest(BaseModel):
    name: str
    source_type: str
    base_url: HttpUrl
    description: str = ""
    schedule_cron: str = "0 */6 * * *"
    parser_strategy: str = "auto"
    enabled: bool = True
    trust_level: int = 5
    tags: list[str] = []
    notes: str = ""

    @model_validator(mode="before")
    @classmethod
    def _coerce_legacy_url(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        payload = dict(data)
        if not payload.get("base_url") and payload.get("url"):
            payload["base_url"] = payload["url"]
        return payload


class SourceUpdateRequest(BaseModel):
    name: str | None = None
    base_url: HttpUrl | None = None
    description: str | None = None
    schedule_cron: str | None = None
    enabled: bool | None = None
    trust_level: int | None = None
    status: str | None = None
    tags: list[str] | None = None
    notes: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _coerce_legacy_url(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        payload = dict(data)
        if not payload.get("base_url") and payload.get("url"):
            payload["base_url"] = payload["url"]
        return payload


def _serialize_source_response(source: dict[str, Any]) -> dict[str, Any]:
    payload = dict(source)
    payload["url"] = payload.get("base_url", "")
    return payload


@router.get("/sources")
async def list_sources(
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """List all configured bid sources."""
    sources = db.list_all(SOURCES_COLLECTION, order_by="name", direction="ASCENDING")
    return {"sources": [_serialize_source_response(source) for source in sources], "total": len(sources)}


@router.get("/sources/{source_id}")
async def get_source(
    source_id: str,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(get_current_user),
) -> dict:
    """Get a single source by ID."""
    data = db.get(SOURCES_COLLECTION, source_id)
    if not data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    return _serialize_source_response(data)


@router.post("/sources", status_code=status.HTTP_201_CREATED)
async def create_source(
    body: SourceCreateRequest,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_admin),
) -> dict:
    """Create a new monitored source. Admin only."""
    # Validate source type
    if body.source_type not in [t.value for t in SourceType]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid source_type. Must be one of: {[t.value for t in SourceType]}",
        )

    source_id = str(uuid.uuid4())

    source = Source(
        id=source_id,
        name=body.name,
        source_type=body.source_type,
        base_url=str(body.base_url),
        description=body.description,
        schedule_cron=body.schedule_cron,
        parser_strategy=body.parser_strategy,
        enabled=body.enabled,
        trust_level=body.trust_level,
        tags=body.tags,
        notes=body.notes,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        created_by=current_user.user_id,
    )

    db.set(SOURCES_COLLECTION, source_id, source.to_firestore())
    logger.info("Source created", extra={"source_id": source_id, "name": body.name})
    return _serialize_source_response({"id": source_id, **source.to_firestore()})


@router.patch("/sources/{source_id}")
async def update_source(
    source_id: str,
    body: SourceUpdateRequest,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_admin),
) -> dict:
    """Update a source's configuration. Admin only."""
    existing = db.get(SOURCES_COLLECTION, source_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")

    updates: dict = {"updated_at": datetime.utcnow().isoformat()}
    for field, value in body.model_dump(exclude_none=True).items():
        updates[field] = str(value) if field == "base_url" else value

    db.update(SOURCES_COLLECTION, source_id, updates)
    logger.info("Source updated", extra={"source_id": source_id})
    return _serialize_source_response(db.get(SOURCES_COLLECTION, source_id))


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(
    source_id: str,
    db: FirestoreAdapter = Depends(get_firestore),
    current_user: TokenData = Depends(require_admin),
) -> None:
    """Delete a source. Admin only."""
    existing = db.get(SOURCES_COLLECTION, source_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")

    db.delete(SOURCES_COLLECTION, source_id)
    logger.info("Source deleted", extra={"source_id": source_id})
