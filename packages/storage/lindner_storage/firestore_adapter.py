"""
Firestore adapter - wraps google-cloud-firestore with typed helpers.

Collections layout:
  sources/              - Source registry
  crawl_runs/           - Crawl run audit trail
  raw_documents/        - Fetched page metadata (content in GCS)
  opportunities/        - Normalized bid opportunities
  opportunity_versions/ - Immutable opportunity history
  matches/              - Match/scoring results
  analyst_reviews/      - Human review actions
  alerts/               - Alert event log
  users/                - Admin users
  settings/             - System settings (interest_profile doc)
"""

from __future__ import annotations

import os
from typing import Any

from google.cloud import firestore

from lindner_logging import get_logger

logger = get_logger(__name__)

# Collection names as constants (easy to rename for migration)
SOURCES = "sources"
CRAWL_RUNS = "crawl_runs"
RAW_DOCUMENTS = "raw_documents"
OPPORTUNITIES = "opportunities"
OPPORTUNITY_VERSIONS = "opportunity_versions"
MATCHES = "matches"
ANALYST_REVIEWS = "analyst_reviews"
ALERTS = "alerts"
USERS = "users"
SETTINGS = "settings"


class FirestoreAdapter:
    """
    Typed wrapper around google-cloud-firestore.

    Supports local Firestore emulator via FIRESTORE_EMULATOR_HOST env var.
    Future migration: swap implementation for SQLAlchemy/PostgreSQL adapter
    with the same interface.
    """

    def __init__(self, project_id: str | None = None) -> None:
        emulator_host = os.environ.get("FIRESTORE_EMULATOR_HOST")
        if emulator_host:
            logger.info("Using Firestore emulator", extra={"host": emulator_host})

        self._client = firestore.Client(project=project_id)
        logger.info("Firestore adapter initialized", extra={"project": project_id})

    # -------------------------------------------------------------------------
    # Generic CRUD helpers
    # -------------------------------------------------------------------------

    def get(self, collection: str, doc_id: str) -> dict[str, Any] | None:
        """Get a single document by ID. Returns None if not found."""
        ref = self._client.collection(collection).document(doc_id)
        doc = ref.get()
        return doc.to_dict() if doc.exists else None

    def set(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        """Create or overwrite a document."""
        self._client.collection(collection).document(doc_id).set(data)

    def update(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        """Partial update a document (only provided fields)."""
        self._client.collection(collection).document(doc_id).update(data)

    def delete(self, collection: str, doc_id: str) -> None:
        """Delete a document."""
        self._client.collection(collection).document(doc_id).delete()

    def list_all(
        self,
        collection: str,
        filters: list[tuple] | None = None,
        order_by: str | None = None,
        direction: str = "DESCENDING",
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Query a collection with optional filters and ordering.

        Args:
            collection: Collection name
            filters: List of (field, op, value) tuples e.g. [("status", "==", "active")]
            order_by: Field name to sort by
            direction: "ASCENDING" or "DESCENDING"
            limit: Maximum number of results

        Returns:
            List of document dicts with "id" field injected
        """
        query: Any = self._client.collection(collection)

        if filters:
            for field, op, value in filters:
                query = query.where(filter=firestore.FieldFilter(field, op, value))

        if order_by:
            dir_ = (
                firestore.Query.DESCENDING
                if direction == "DESCENDING"
                else firestore.Query.ASCENDING
            )
            query = query.order_by(order_by, direction=dir_)

        if limit:
            query = query.limit(limit)

        results = []
        for doc in query.stream():
            data = doc.to_dict() or {}
            data["id"] = doc.id
            results.append(data)
        return results

    def count(self, collection: str, filters: list[tuple] | None = None) -> int:
        """Count documents in a collection matching filters."""
        query: Any = self._client.collection(collection)
        if filters:
            for field, op, value in filters:
                query = query.where(filter=firestore.FieldFilter(field, op, value))
        count_result = query.count().get()
        return count_result[0][0].value

    def add(self, collection: str, data: dict[str, Any]) -> str:
        """Add a document with auto-generated ID. Returns the new doc ID."""
        _, ref = self._client.collection(collection).add(data)
        return ref.id

    def batch_set(self, collection: str, docs: list[tuple[str, dict[str, Any]]]) -> None:
        """Batch write multiple documents. docs is list of (doc_id, data) tuples."""
        batch = self._client.batch()
        col = self._client.collection(collection)
        for doc_id, data in docs:
            batch.set(col.document(doc_id), data)
        batch.commit()

    # -------------------------------------------------------------------------
    # Domain-specific helpers
    # -------------------------------------------------------------------------

    def get_interest_profile(self) -> dict[str, Any] | None:
        """Get the active interest profile from settings."""
        return self.get(SETTINGS, "interest_profile")

    def save_interest_profile(self, profile_data: dict[str, Any]) -> None:
        """Save/update the interest profile."""
        self.set(SETTINGS, "interest_profile", profile_data)

    def get_active_sources(self) -> list[dict[str, Any]]:
        """Get all enabled, active sources."""
        return self.list_all(
            SOURCES,
            filters=[
                ("enabled", "==", True),
                ("status", "in", ["active", "error"]),
            ]
        )

    def get_opportunity_with_match(
        self, opportunity_id: str
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """Get an opportunity and its latest match result in parallel."""
        opp = self.get(OPPORTUNITIES, opportunity_id)
        match = self.get(MATCHES, opportunity_id)
        return opp, match

    def fingerprint_exists(self, fingerprint: str) -> bool:
        """Check if an opportunity with this content fingerprint already exists."""
        results = self.list_all(
            OPPORTUNITIES,
            filters=[("content_fingerprint", "==", fingerprint)],
            limit=1,
        )
        return len(results) > 0

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        """Look up a user by email address."""
        results = self.list_all(
            USERS,
            filters=[("email", "==", email)],
            limit=1,
        )
        return results[0] if results else None
