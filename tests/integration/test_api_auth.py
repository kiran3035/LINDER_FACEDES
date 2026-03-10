"""Integration tests for auth API endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from lindner_auth import hash_password


@pytest.fixture
def app():
    """Create test FastAPI app."""
    from app import create_app
    return create_app()


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def mock_db(monkeypatch):
    """Mock Firestore adapter for testing."""
    from unittest.mock import MagicMock

    mock = MagicMock()
    mock.get_user_by_email.return_value = {
        "id": "usr-test-001",
        "email": "admin@test.com",
        "role": "admin",
        "password_hash": hash_password("testpassword123"),
        "active": True,
    }
    mock.update.return_value = None

    monkeypatch.setattr("app.core.dependencies._firestore", mock)
    return mock


class TestAuthLogin:
    def test_health_check(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_login_returns_token(self, client, mock_db):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@test.com", "password": "testpassword123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["role"] == "admin"

    def test_login_wrong_password_returns_401(self, client, mock_db):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@test.com", "password": "wrongpassword"},
        )
        assert resp.status_code == 401

    def test_login_missing_fields_returns_422(self, client):
        resp = client.post("/api/v1/auth/login", json={"email": "admin@test.com"})
        assert resp.status_code in [401, 422]

    def test_get_me_without_token_returns_403(self, client):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code in [401, 403]
