"""
Fingerprinting and change detection for bid opportunities.

Strategy:
  Content fingerprint: SHA256 of normalized key fields (URL + title + bid_number)
  Used to detect new, updated, duplicate, or expired opportunities.
"""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Any

from lindner_logging import get_logger
from lindner_schemas import Opportunity

logger = get_logger(__name__)


class ChangeType(str, Enum):
    NEW = "new"           # Never seen before
    UPDATED = "updated"   # Seen before but content changed
    DUPLICATE = "duplicate"  # Identical to previous crawl
    EXPIRED = "expired"   # Was active, now gone


def _normalize_text(text: str) -> str:
    """Normalize text for consistent hashing."""
    import re
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)
    return text


class Fingerprinter:
    """
    Generates stable content fingerprints for deduplication.

    The fingerprint is computed from fields that uniquely identify
    an opportunity without being sensitive to formatting changes.
    """

    @staticmethod
    def compute(opportunity: Opportunity) -> str:
        """
        Compute a content fingerprint for an opportunity.

        Uses: source_id + source_url + title + bid_number (if available)
        Falls back to source_url + title for sources without bid numbers.
        """
        key_parts = [
            opportunity.source_id,
            _normalize_text(opportunity.source_url),
        ]

        if opportunity.bid_number:
            key_parts.append(_normalize_text(opportunity.bid_number))
        else:
            key_parts.append(_normalize_text(opportunity.title[:200]))

        fingerprint_str = "|".join(key_parts)
        return hashlib.sha256(fingerprint_str.encode()).hexdigest()

    @staticmethod
    def compute_page_hash(content: bytes) -> str:
        """Compute hash of raw page content for change detection."""
        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def compute_fields_hash(fields: dict[str, Any]) -> str:
        """Compute hash of specific fields (for detecting which fields changed)."""
        serialized = json.dumps(fields, sort_keys=True, default=str)
        return hashlib.sha256(serialized.encode()).hexdigest()


class ChangeDetector:
    """
    Detects the type of change for a newly crawled opportunity.

    Compares the new opportunity fingerprint against what's in storage.
    """

    def detect(
        self,
        new_opportunity: Opportunity,
        existing_opportunity: dict[str, Any] | None,
    ) -> ChangeType:
        """
        Determine the change type for this opportunity.

        Args:
            new_opportunity: Freshly parsed opportunity
            existing_opportunity: Existing Firestore document (or None if new)

        Returns:
            ChangeType enum value
        """
        if existing_opportunity is None:
            logger.debug(
                "New opportunity detected",
                extra={"fingerprint": new_opportunity.content_fingerprint}
            )
            return ChangeType.NEW

        existing_fingerprint = existing_opportunity.get("content_fingerprint", "")

        if new_opportunity.content_fingerprint == existing_fingerprint:
            return ChangeType.DUPLICATE

        # Content changed
        logger.debug(
            "Updated opportunity detected",
            extra={
                "old_fingerprint": existing_fingerprint,
                "new_fingerprint": new_opportunity.content_fingerprint,
            }
        )
        return ChangeType.UPDATED

    def find_changed_fields(
        self,
        new_data: dict[str, Any],
        old_data: dict[str, Any],
        watched_fields: list[str] | None = None,
    ) -> list[str]:
        """
        Return list of field names that changed between two opportunity dicts.

        Args:
            new_data: New opportunity dict
            old_data: Old opportunity dict
            watched_fields: If provided, only check these fields

        Returns:
            List of field names that changed
        """
        fields_to_check = watched_fields or [
            "title", "issuer", "due_date", "estimated_value",
            "description", "scope_text", "status", "location_raw",
        ]

        changed = []
        for field in fields_to_check:
            old_val = old_data.get(field)
            new_val = new_data.get(field)
            if old_val != new_val:
                changed.append(field)

        return changed
