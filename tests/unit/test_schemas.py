"""Unit tests for Pydantic schemas."""

from __future__ import annotations

from datetime import date

from lindner_schemas import (
    Source, SourceType, Opportunity, InterestProfile,
    User, UserRole,
)


class TestSourceSchema:
    def test_source_creates_with_defaults(self):
        source = Source(
            id="src-001",
            name="Test Source",
            source_type=SourceType.RSS,
            base_url="https://example.com/rss",
        )
        assert source.enabled is True
        assert source.trust_level == 5
        assert source.status.value == "active"

    def test_source_to_firestore_is_serializable(self, sample_source_data):
        source = Source.from_firestore("test-source-001", sample_source_data)
        data = source.to_firestore()
        assert isinstance(data, dict)
        assert data["id"] == "test-source-001"
        assert "crawl_policy" in data


class TestOpportunitySchema:
    def test_opportunity_creates_with_required_fields(self):
        opp = Opportunity(
            id="opp-001",
            source_id="src-001",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://example.com/bid/123",
            title="Curtain Wall Installation RFP",
        )
        assert opp.title == "Curtain Wall Installation RFP"
        assert opp.match_score is None  # Not yet scored

    def test_opportunity_fingerprint_serialization(self):
        opp = Opportunity(
            id="opp-001",
            source_id="src-001",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://example.com/bid/123",
            title="Test",
            due_date=date(2025, 6, 15),
            estimated_value=8_500_000.0,
        )
        data = opp.to_firestore()
        assert data["due_date"] == "2025-06-15"
        assert data["estimated_value"] == 8_500_000.0


class TestInterestProfile:
    def test_default_profile_has_facade_keywords(self):
        profile = InterestProfile()
        keywords_text = " ".join(profile.primary_keywords.keywords).lower()
        assert "facade" in keywords_text
        assert "curtain wall" in keywords_text
        assert "glazing" in keywords_text

    def test_profile_score_weights_defined(self):
        profile = InterestProfile()
        weights = profile.score_weights
        assert "keywords" in weights
        assert "geography" in weights
        assert abs(sum(weights.values()) - 1.0) < 0.01

    def test_profile_default_geographies(self):
        profile = InterestProfile()
        assert "TX" in profile.geography.include_states
        assert "CA" in profile.geography.include_states


class TestUser:
    def test_user_api_response_excludes_password(self):
        user = User(
            id="usr-001",
            email="admin@example.com",
            role=UserRole.ADMIN,
            password_hash="$2b$12$hashedpassword",
        )
        api_data = user.to_api_response()
        assert "password_hash" not in api_data
        assert api_data["email"] == "admin@example.com"

    def test_user_firestore_includes_password_hash(self):
        user = User(
            id="usr-001",
            email="admin@example.com",
            role=UserRole.ADMIN,
            password_hash="$2b$12$hashedpassword",
        )
        fs_data = user.to_firestore()
        assert "password_hash" in fs_data
