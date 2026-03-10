"""Unit tests for deduplication and fingerprinting."""

from __future__ import annotations

import pytest
from lindner_schemas import Opportunity
from lindner_dedupe import Fingerprinter, ChangeDetector, ChangeType


@pytest.fixture
def base_opportunity():
    return Opportunity(
        id="opp-001",
        source_id="src-001",
        raw_document_id="doc-001",
        crawl_run_id="run-001",
        source_url="https://example.com/bid/123",
        title="Curtain Wall Installation",
        bid_number="RFP-2024-001",
    )


class TestFingerprinter:
    def test_same_opportunity_same_fingerprint(self, base_opportunity):
        fp = Fingerprinter()
        h1 = fp.compute(base_opportunity)
        h2 = fp.compute(base_opportunity)
        assert h1 == h2

    def test_different_url_different_fingerprint(self, base_opportunity):
        fp = Fingerprinter()
        opp1 = base_opportunity.model_copy()
        opp2 = base_opportunity.model_copy()
        opp2.source_url = "https://example.com/bid/456"
        opp2.id = "opp-002"
        assert fp.compute(opp1) != fp.compute(opp2)

    def test_different_bid_number_different_fingerprint(self, base_opportunity):
        fp = Fingerprinter()
        opp1 = base_opportunity.model_copy()
        opp2 = base_opportunity.model_copy()
        opp2.bid_number = "RFP-2024-999"
        assert fp.compute(opp1) != fp.compute(opp2)

    def test_page_hash_is_sha256(self):
        fp = Fingerprinter()
        content = b"test content"
        hash_val = fp.compute_page_hash(content)
        assert len(hash_val) == 64  # SHA256 hex is 64 chars
        assert all(c in "0123456789abcdef" for c in hash_val)


class TestChangeDetector:
    def test_detects_new_opportunity(self, base_opportunity):
        detector = ChangeDetector()
        base_opportunity.content_fingerprint = "somehash"
        change = detector.detect(base_opportunity, existing_opportunity=None)
        assert change == ChangeType.NEW

    def test_detects_duplicate(self, base_opportunity):
        detector = ChangeDetector()
        fp = Fingerprinter()
        base_opportunity.content_fingerprint = fp.compute(base_opportunity)

        existing = {"content_fingerprint": base_opportunity.content_fingerprint}
        change = detector.detect(base_opportunity, existing_opportunity=existing)
        assert change == ChangeType.DUPLICATE

    def test_detects_updated(self, base_opportunity):
        detector = ChangeDetector()
        base_opportunity.content_fingerprint = "newhash"
        existing = {"content_fingerprint": "oldhash"}
        change = detector.detect(base_opportunity, existing_opportunity=existing)
        assert change == ChangeType.UPDATED

    def test_find_changed_fields(self):
        detector = ChangeDetector()
        old = {"title": "Old Title", "due_date": "2025-01-01", "issuer": "Same Issuer"}
        new = {"title": "New Title", "due_date": "2025-06-15", "issuer": "Same Issuer"}
        changed = detector.find_changed_fields(new, old)
        assert "title" in changed
        assert "due_date" in changed
        assert "issuer" not in changed
