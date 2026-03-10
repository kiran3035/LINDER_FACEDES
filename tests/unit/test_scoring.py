"""Unit tests for the scoring engine."""

from __future__ import annotations

import pytest
from datetime import date, timedelta

from lindner_schemas import Opportunity, InterestProfile, MatchPriority
from lindner_scoring import ScoringEngine
from lindner_scoring.hard_filters import HardFilterStage
from lindner_scoring.soft_scorer import SoftScorer


@pytest.fixture
def profile():
    return InterestProfile()


@pytest.fixture
def facade_opportunity():
    """A high-relevance curtain wall opportunity in Texas."""
    return Opportunity(
        id="opp-facade-001",
        source_id="src-001",
        raw_document_id="doc-001",
        crawl_run_id="run-001",
        source_url="https://example.com/bid/001",
        title="High-Performance Curtain Wall System Installation - Austin City Hall",
        issuer="City of Austin",
        issuer_type="public",
        state="TX",
        country="US",
        project_type="government",
        description=(
            "Installation of aluminum curtain wall facade system with high-performance "
            "glazing for the new Austin City Hall. The building envelope includes "
            "unitized curtain wall panels, spider glazing at the entrance, and "
            "terracotta cladding on the upper floors."
        ),
        due_date=date.today() + timedelta(days=30),
        estimated_value=9_500_000.0,
    )


@pytest.fixture
def irrelevant_opportunity():
    """A low-relevance residential roofing opportunity."""
    return Opportunity(
        id="opp-roof-001",
        source_id="src-002",
        raw_document_id="doc-002",
        crawl_run_id="run-001",
        source_url="https://example.com/bid/002",
        title="Single Family Residential Roofing Replacement",
        issuer="Homeowner Association",
        state="TX",
        country="US",
        project_type="residential",
        description="Replace roof shingles on single-family residential properties.",
        due_date=date.today() + timedelta(days=15),
        estimated_value=50_000.0,
    )


class TestHardFilters:
    def test_passes_valid_facade_opportunity(self, facade_opportunity, profile):
        stage = HardFilterStage()
        result = stage.evaluate(facade_opportunity, profile, source_trust_level=7)
        assert result.passed is True
        assert len(result.failed_filters) == 0

    def test_fails_expired_opportunity(self, facade_opportunity, profile):
        facade_opportunity.due_date = date.today() - timedelta(days=1)
        stage = HardFilterStage()
        result = stage.evaluate(facade_opportunity, profile)
        assert result.passed is False
        assert "due_date_invalid" in result.failed_filters

    def test_fails_excluded_project_type(self, profile):
        opp = Opportunity(
            id="opp-sfr",
            source_id="src",
            raw_document_id="doc",
            crawl_run_id="run",
            source_url="https://example.com",
            title="Single Family Residential",
            project_type="single-family",
        )
        stage = HardFilterStage()
        result = stage.evaluate(opp, profile)
        assert result.passed is False
        assert "project_type_excluded" in result.failed_filters

    def test_fails_exclusion_keyword(self, profile):
        opp = Opportunity(
            id="opp-excl",
            source_id="src",
            raw_document_id="doc",
            crawl_run_id="run",
            source_url="https://example.com",
            title="Interior Only Renovation - No Exterior Work",
            description="This project covers interior only work, no exterior facade changes.",
        )
        stage = HardFilterStage()
        result = stage.evaluate(opp, profile)
        assert result.passed is False
        assert "exclusion_keyword_matched" in result.failed_filters

    def test_fails_low_trust_source(self, facade_opportunity, profile):
        stage = HardFilterStage()
        result = stage.evaluate(facade_opportunity, profile, source_trust_level=1)
        assert result.passed is False
        assert "source_trust_too_low" in result.failed_filters


class TestSoftScorer:
    def test_facade_opportunity_scores_high(self, facade_opportunity, profile):
        scorer = SoftScorer()
        soft = scorer.score(facade_opportunity, profile)
        overall = scorer.compute_overall(soft, profile.score_weights)
        assert overall >= 50.0  # Should score at least 50 for a facade project

    def test_irrelevant_opportunity_scores_low(self, irrelevant_opportunity, profile):
        scorer = SoftScorer()
        soft = scorer.score(irrelevant_opportunity, profile)
        overall = scorer.compute_overall(soft, profile.score_weights)
        assert overall < 50.0

    def test_keyword_match_evidence_populated(self, facade_opportunity, profile):
        scorer = SoftScorer()
        soft = scorer.score(facade_opportunity, profile)
        assert len(soft.evidence) > 0
        matched_kws = [kw for ev in soft.evidence for kw in ev.keywords_matched]
        assert any("curtain wall" in kw.lower() or "facade" in kw.lower() for kw in matched_kws)

    def test_texas_scores_high_geography(self, facade_opportunity, profile):
        scorer = SoftScorer()
        soft = scorer.score(facade_opportunity, profile)
        assert soft.geography_score >= 70.0  # TX is high-weight state


class TestScoringEngine:
    def test_full_pipeline_facade_opportunity(self, facade_opportunity, profile):
        engine = ScoringEngine()
        result = engine.evaluate(facade_opportunity, profile, source_trust_level=8)
        assert result.hard_filter.passed is True
        assert result.overall_score > 40.0
        assert result.priority in [MatchPriority.MEDIUM, MatchPriority.HIGH, MatchPriority.CRITICAL]
        assert len(result.score_reasons) > 0

    def test_engine_returns_none_priority_for_filtered(self, profile):
        opp = Opportunity(
            id="opp-filtered",
            source_id="src",
            raw_document_id="doc",
            crawl_run_id="run",
            source_url="https://example.com",
            title="Single Family Residential Only",
            project_type="single-family",
        )
        engine = ScoringEngine()
        result = engine.evaluate(opp, profile)
        assert result.overall_score == 0.0
        assert result.priority == MatchPriority.NONE

    def test_near_due_date_flag_set(self, facade_opportunity, profile):
        facade_opportunity.due_date = date.today() + timedelta(days=5)
        engine = ScoringEngine()
        result = engine.evaluate(facade_opportunity, profile, source_trust_level=7)
        if result.hard_filter.passed:
            assert "URGENT_DUE_DATE" in result.flags
