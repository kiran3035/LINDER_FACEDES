"""
Integration tests for the opportunities API endpoints.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from fastapi.testclient import TestClient

from lindner_schemas.opportunity import Opportunity, OpportunityStatus


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_opportunity(**overrides) -> dict[str, Any]:
    opp = Opportunity(
        id=str(uuid.uuid4()),
        source_id="source-001",
        raw_document_id="raw-001",
        crawl_run_id="run-001",
        source_url="https://example.gov/rfp-001",
        source_name="Test Source",
        title="Curtain Wall System for Justice Center",
        bid_number="RFP-2026-0042",
        issuer="Dept. of General Services",
        location_raw="Riverside, California",
        state="CA",
        estimated_value=2_400_000.0,
        due_date=(datetime.now(timezone.utc) + timedelta(days=30)).date(),
        status=OpportunityStatus.NEW,
        match_score=78.5,
    )
    data = opp.to_firestore()
    data.update(overrides)
    return data


@pytest.fixture
def sample_opportunity() -> dict[str, Any]:
    return _make_opportunity()


@pytest.fixture
def client(mock_firestore, mock_storage):
    from app import create_app
    app = create_app()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers(client) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={
        "email": "admin@lindner-facades.com",
        "password": "test-password",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# GET /api/v1/opportunities
# ---------------------------------------------------------------------------

class TestListOpportunities:
    def test_requires_auth(self, client) -> None:
        resp = client.get("/api/v1/opportunities")
        assert resp.status_code == 401

    def test_returns_list(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.list_all.return_value = [sample_opportunity]
        resp = client.get("/api/v1/opportunities", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, dict)
        assert len(data["opportunities"]) >= 1
        assert data["total"] >= 1

    def test_filters_by_status(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.list_all.return_value = [sample_opportunity]
        resp = client.get("/api/v1/opportunities?status=new", headers=auth_headers)
        assert resp.status_code == 200

    def test_filters_by_source_id(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.list_all.return_value = [sample_opportunity]
        resp = client.get("/api/v1/opportunities?source_id=source-001", headers=auth_headers)
        assert resp.status_code == 200

    def test_filters_by_min_score(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.list_all.return_value = [sample_opportunity]
        resp = client.get("/api/v1/opportunities?min_score=50", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        for item in data["opportunities"]:
            assert item["match_score"] >= 50

    def test_empty_result(self, client, auth_headers, mock_firestore) -> None:
        mock_firestore.list_all.return_value = []
        resp = client.get("/api/v1/opportunities", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["opportunities"] == []
        assert data["total"] == 0


# ---------------------------------------------------------------------------
# GET /api/v1/opportunities/{id}
# ---------------------------------------------------------------------------

class TestGetOpportunity:
    def test_returns_404_for_missing(self, client, auth_headers, mock_firestore) -> None:
        mock_firestore.get_opportunity_with_match.return_value = (None, None)
        resp = client.get("/api/v1/opportunities/does-not-exist", headers=auth_headers)
        assert resp.status_code == 404

    def test_returns_opportunity(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.get_opportunity_with_match.return_value = (sample_opportunity, None)
        mock_firestore.list_all.return_value = []
        opp_id = sample_opportunity["id"]
        resp = client.get(f"/api/v1/opportunities/{opp_id}", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["opportunity"]["bid_number"] == "RFP-2026-0042"
        assert data["opportunity"]["title"] == "Curtain Wall System for Justice Center"
        assert data["reviews"] == []

    def test_includes_match_score(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        match = {"overall_score": 78.5, "priority": "high"}
        mock_firestore.get_opportunity_with_match.return_value = (sample_opportunity, match)
        mock_firestore.list_all.return_value = []
        opp_id = sample_opportunity["id"]
        resp = client.get(f"/api/v1/opportunities/{opp_id}", headers=auth_headers)
        data = resp.json()
        assert data["opportunity"]["match_score"] == 78.5
        assert data["match"]["overall_score"] == 78.5


# ---------------------------------------------------------------------------
# POST /api/v1/opportunities/{id}/review
# ---------------------------------------------------------------------------

class TestReviewOpportunity:
    def test_requires_auth(self, client, sample_opportunity) -> None:
        opp_id = sample_opportunity["id"]
        resp = client.post(f"/api/v1/opportunities/{opp_id}/review", json={
            "action": "approve",
        })
        assert resp.status_code == 401

    def test_approve_action(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.get.return_value = sample_opportunity
        mock_firestore.set.return_value = None
        opp_id = sample_opportunity["id"]
        resp = client.post(
            f"/api/v1/opportunities/{opp_id}/review",
            json={"action": "approve", "notes": "Good fit for our Southeast region"},
            headers=auth_headers,
        )
        assert resp.status_code in (200, 201)

    def test_reject_action(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.get.return_value = sample_opportunity
        mock_firestore.set.return_value = None
        opp_id = sample_opportunity["id"]
        resp = client.post(
            f"/api/v1/opportunities/{opp_id}/review",
            json={"action": "reject", "notes": "Too small for our capacity"},
            headers=auth_headers,
        )
        assert resp.status_code in (200, 201)

    def test_invalid_action(self, client, auth_headers, mock_firestore, sample_opportunity) -> None:
        mock_firestore.get.return_value = sample_opportunity
        opp_id = sample_opportunity["id"]
        resp = client.post(
            f"/api/v1/opportunities/{opp_id}/review",
            json={"action": "invalid_action"},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_review_on_missing_opportunity(self, client, auth_headers, mock_firestore) -> None:
        mock_firestore.get.return_value = None
        resp = client.post(
            "/api/v1/opportunities/nonexistent/review",
            json={"action": "approve"},
            headers=auth_headers,
        )
        assert resp.status_code == 404
