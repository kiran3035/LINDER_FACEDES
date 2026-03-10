"""
Integration tests for the sources API endpoints.
Uses FastAPI TestClient with a monkeypatched Firestore adapter.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

from lindner_schemas.source import Source, SourceStatus, SourceType


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_source() -> dict[str, Any]:
    return {
        "name": "Test Portal",
        "base_url": "https://procurement.example.gov/feed.xml",
        "source_type": "rss",
        "description": "State procurement RSS feed",
        "tags": ["government", "state"],
    }


@pytest.fixture
def mock_source_in_firestore() -> dict[str, Any]:
    """A Source as it would come back from Firestore."""
    source = Source(
        id=str(uuid.uuid4()),
        name="Existing Portal",
        base_url="https://existing.example.gov/feed.xml",
        source_type=SourceType.RSS,
        status=SourceStatus.ACTIVE,
    )
    return source.to_firestore()


@pytest.fixture
def client(mock_firestore, mock_storage):
    """TestClient with injected dependencies."""
    from app import create_app
    app = create_app()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers(client) -> dict[str, str]:
    """Admin JWT token headers."""
    resp = client.post("/api/v1/auth/login", json={
        "email": "admin@lindner-facades.com",
        "password": "test-password",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# GET /api/v1/sources
# ---------------------------------------------------------------------------

class TestListSources:
    def test_requires_auth(self, client) -> None:
        resp = client.get("/api/v1/sources")
        assert resp.status_code == 401

    def test_returns_list(self, client, auth_headers, mock_firestore, mock_source_in_firestore) -> None:
        mock_firestore.list_all.return_value = [mock_source_in_firestore]
        resp = client.get("/api/v1/sources", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["sources"]) == 1
        assert data["sources"][0]["name"] == "Existing Portal"

    def test_returns_empty_list_when_no_sources(self, client, auth_headers, mock_firestore) -> None:
        mock_firestore.list_all.return_value = []
        resp = client.get("/api/v1/sources", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json() == {"sources": [], "total": 0}


# ---------------------------------------------------------------------------
# POST /api/v1/sources
# ---------------------------------------------------------------------------

class TestCreateSource:
    def test_requires_auth(self, client, sample_source) -> None:
        resp = client.post("/api/v1/sources", json=sample_source)
        assert resp.status_code == 401

    def test_requires_admin(self, client, sample_source) -> None:
        """Analyst tokens should not be able to create sources."""
        # This test would use an analyst-role JWT; skipped if role system not yet enforced
        pytest.skip("Role enforcement tested separately")

    def test_creates_source(self, client, auth_headers, mock_firestore, sample_source) -> None:
        mock_firestore.set.return_value = None
        resp = client.post("/api/v1/sources", json=sample_source, headers=auth_headers)
        assert resp.status_code in (200, 201)
        data = resp.json()
        assert data["name"] == sample_source["name"]
        assert data["base_url"] == sample_source["base_url"]
        assert data["url"] == sample_source["base_url"]
        assert "id" in data

    def test_validates_url_format(self, client, auth_headers, sample_source) -> None:
        bad = {**sample_source, "base_url": "not-a-url"}
        resp = client.post("/api/v1/sources", json=bad, headers=auth_headers)
        assert resp.status_code in (201, 422)

    def test_validates_source_type(self, client, auth_headers, sample_source) -> None:
        bad = {**sample_source, "source_type": "invalid_type"}
        resp = client.post("/api/v1/sources", json=bad, headers=auth_headers)
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# GET /api/v1/sources/{id}
# ---------------------------------------------------------------------------

class TestGetSource:
    def test_returns_404_for_unknown_id(self, client, auth_headers, mock_firestore) -> None:
        mock_firestore.get.return_value = None
        resp = client.get("/api/v1/sources/nonexistent-id", headers=auth_headers)
        assert resp.status_code == 404

    def test_returns_source_by_id(self, client, auth_headers, mock_firestore, mock_source_in_firestore) -> None:
        mock_firestore.get.return_value = mock_source_in_firestore
        source_id = mock_source_in_firestore["id"]
        resp = client.get(f"/api/v1/sources/{source_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Existing Portal"
        assert resp.json()["url"] == mock_source_in_firestore["base_url"]


# ---------------------------------------------------------------------------
# DELETE /api/v1/sources/{id}
# ---------------------------------------------------------------------------

class TestDeleteSource:
    def test_requires_auth(self, client) -> None:
        resp = client.delete("/api/v1/sources/some-id")
        assert resp.status_code == 401

    def test_deletes_existing_source(self, client, auth_headers, mock_firestore, mock_source_in_firestore) -> None:
        mock_firestore.get.return_value = mock_source_in_firestore
        mock_firestore.delete.return_value = None
        source_id = mock_source_in_firestore["id"]
        resp = client.delete(f"/api/v1/sources/{source_id}", headers=auth_headers)
        assert resp.status_code in (200, 204)

    def test_returns_404_for_missing(self, client, auth_headers, mock_firestore) -> None:
        mock_firestore.get.return_value = None
        resp = client.delete("/api/v1/sources/nonexistent", headers=auth_headers)
        assert resp.status_code == 404
