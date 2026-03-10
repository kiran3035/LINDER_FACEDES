"""Match result models - scoring output."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MatchPriority(str, Enum):
    CRITICAL = "critical"   # Score >= 80
    HIGH = "high"           # Score >= 60
    MEDIUM = "medium"       # Score >= 40
    LOW = "low"             # Score >= 20
    NONE = "none"           # Score < 20 or filtered out


class HardFilterResult(BaseModel):
    """Result of Stage A hard filtering."""

    passed: bool
    failed_filters: list[str] = Field(default_factory=list)
    filter_details: dict[str, Any] = Field(default_factory=dict)


class EvidenceSnippet(BaseModel):
    """A piece of evidence supporting the relevance score."""

    field: str = Field(description="Which opportunity field this came from")
    text: str = Field(description="The relevant text snippet")
    keywords_matched: list[str] = Field(default_factory=list)
    weight: float = Field(default=1.0)


class SoftScore(BaseModel):
    """Breakdown of Stage B soft scoring."""

    keyword_score: float = Field(default=0.0, ge=0.0, le=100.0)
    geography_score: float = Field(default=0.0, ge=0.0, le=100.0)
    project_type_score: float = Field(default=0.0, ge=0.0, le=100.0)
    value_range_score: float = Field(default=0.0, ge=0.0, le=100.0)
    sector_score: float = Field(default=0.0, ge=0.0, le=100.0)
    semantic_score: float = Field(default=0.0, ge=0.0, le=100.0)

    weights_used: dict[str, float] = Field(default_factory=dict)
    evidence: list[EvidenceSnippet] = Field(default_factory=list)


class MatchResult(BaseModel):
    """
    Complete scoring result for an opportunity against the interest profile.

    Stored in the 'matches' Firestore collection.
    """

    id: str = Field(description="Match result ID (== opportunity_id for latest)")
    opportunity_id: str
    profile_id: str = Field(description="Interest profile version used")

    # Hard filter result
    hard_filter: HardFilterResult = Field(default_factory=lambda: HardFilterResult(passed=True))

    # Soft scoring breakdown
    soft_score: SoftScore = Field(default_factory=SoftScore)

    # Final scores
    overall_score: float = Field(default=0.0, ge=0.0, le=100.0)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    priority: MatchPriority = Field(default=MatchPriority.NONE)

    # Human-readable explanation
    score_reasons: list[str] = Field(default_factory=list)
    exclusion_reasons: list[str] = Field(default_factory=list)
    flags: list[str] = Field(
        default_factory=list,
        description="e.g. NEAR_DUE_DATE, HIGH_VALUE, NEW_ISSUER"
    )

    # AI enrichment (optional)
    ai_summary: str | None = None
    ai_enhanced: bool = Field(default=False)

    scored_at: datetime = Field(default_factory=datetime.utcnow)
    scorer_version: str = Field(default="1.0.0")

    class Config:
        use_enum_values = True

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "MatchResult":
        data["id"] = doc_id
        return cls(**data)
