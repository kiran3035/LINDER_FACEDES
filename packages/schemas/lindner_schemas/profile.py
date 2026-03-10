"""Interest profile model - Lindner Facades business matching criteria."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class GeographyRule(BaseModel):
    """Geographic targeting rules."""

    include_states: list[str] = Field(
        default_factory=lambda: [
            "TX", "CA", "FL", "NY", "IL", "GA", "NC", "PA", "OH", "AZ",
            "WA", "CO", "TN", "VA", "NJ", "MD", "MA", "MN", "MO", "WI",
        ],
        description="Two-letter US state codes to include (empty = all)"
    )
    exclude_states: list[str] = Field(default_factory=list)
    include_countries: list[str] = Field(default_factory=lambda: ["US", "CA"])
    exclude_countries: list[str] = Field(default_factory=list)
    include_regions: list[str] = Field(
        default_factory=lambda: ["Southwest", "Southeast", "Midwest", "Northeast"],
    )
    # Weight: 1.0 = preferred, 0.5 = acceptable, 0.0 = excluded
    state_weights: dict[str, float] = Field(
        default_factory=lambda: {
            "TX": 1.0, "CA": 0.9, "FL": 0.9, "NY": 0.9, "IL": 0.8,
        }
    )


class SectorWeight(BaseModel):
    """Weighting for a project sector."""

    sector: str
    weight: float = Field(ge=0.0, le=2.0, description="Multiplier; 1.0 = neutral")
    keywords: list[str] = Field(default_factory=list)


class KeywordGroup(BaseModel):
    """A named group of keywords for a matching dimension."""

    name: str
    keywords: list[str]
    weight: float = Field(default=1.0, ge=0.0, le=2.0)
    require_any: bool = Field(default=True, description="True=OR match; False=AND match")


class InterestProfile(BaseModel):
    """
    Lindner Facades business interest profile.

    Defines what bid opportunities the company wants to see,
    with weighted criteria for scoring.

    Stored in Firestore as 'settings/interest_profile'.
    Editable from the admin UI.
    """

    id: str = Field(default="default")
    name: str = Field(default="Lindner Facades Default Profile")
    version: str = Field(default="1.0.0")
    description: str = Field(default="Primary matching profile for Lindner Facades Inc.")

    # Geography
    geography: GeographyRule = Field(default_factory=GeographyRule)

    # Project value thresholds (USD)
    min_project_value: float | None = Field(
        default=1_000_000.0,
        description="Minimum estimated project value"
    )
    max_project_value: float | None = Field(
        default=None,
        description="Maximum estimated project value (None = unlimited)"
    )

    # Primary facade/envelope keywords (high weight)
    primary_keywords: KeywordGroup = Field(
        default_factory=lambda: KeywordGroup(
            name="facade_primary",
            weight=2.0,
            keywords=[
                "facade", "curtain wall", "curtain-wall", "cladding",
                "building envelope", "exterior wall", "glazing system",
                "unitized", "spider glazing", "structural glass",
                "aluminum composite", "ACM panel", "metal panel",
                "terracotta panel", "rainscreen", "EIFS",
            ]
        )
    )

    # Secondary/supporting keywords (moderate weight)
    secondary_keywords: KeywordGroup = Field(
        default_factory=lambda: KeywordGroup(
            name="facade_secondary",
            weight=1.2,
            keywords=[
                "window wall", "storefront", "architectural glass",
                "high-performance envelope", "energy facade",
                "double skin facade", "ventilated facade",
                "exterior skin", "building skin", "fenestration",
                "mullion", "transom", "spandrel",
            ]
        )
    )

    # Exclusion keywords - automatically lower score or exclude
    exclusion_keywords: list[str] = Field(
        default_factory=lambda: [
            "residential only", "single family", "single-family",
            "manufactured housing", "trailer", "interior only",
            "flooring only", "roofing only",
        ]
    )

    # Project type preferences
    preferred_project_types: list[str] = Field(
        default_factory=lambda: [
            "commercial", "office", "mixed-use", "institutional",
            "education", "healthcare", "government", "hospitality",
            "retail", "sports", "cultural", "transportation",
        ]
    )
    excluded_project_types: list[str] = Field(
        default_factory=lambda: ["single-family", "manufactured", "repair-only"]
    )

    # Sector weights (multipliers applied to base score)
    sector_weights: list[SectorWeight] = Field(
        default_factory=lambda: [
            SectorWeight(sector="office", weight=1.5, keywords=["office", "corporate headquarters", "campus"]),
            SectorWeight(sector="education", weight=1.4, keywords=["university", "college", "school", "academic"]),
            SectorWeight(sector="healthcare", weight=1.3, keywords=["hospital", "medical center", "clinic"]),
            SectorWeight(sector="government", weight=1.3, keywords=["federal", "municipal", "courthouse", "embassy"]),
            SectorWeight(sector="hospitality", weight=1.2, keywords=["hotel", "resort", "convention center"]),
            SectorWeight(sector="mixed_use", weight=1.2, keywords=["mixed-use", "mixed use", "transit-oriented"]),
            SectorWeight(sector="retail", weight=0.8, keywords=["retail", "shopping center", "mall"]),
            SectorWeight(sector="industrial", weight=0.5, keywords=["warehouse", "industrial", "manufacturing plant"]),
        ]
    )

    # Scoring weights (must sum to ~1.0)
    score_weights: dict[str, float] = Field(
        default_factory=lambda: {
            "keywords": 0.35,
            "geography": 0.20,
            "project_type": 0.20,
            "value_range": 0.10,
            "sector": 0.10,
            "semantic": 0.05,
        }
    )

    # Hard filter thresholds (these cause automatic exclusion)
    require_due_date: bool = Field(default=False)
    min_days_until_due: int = Field(default=3, description="Min days until due date to consider")
    min_trust_level: int = Field(default=3, description="Minimum source trust level")

    active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    updated_by: str = Field(default="system")

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, data: dict[str, Any]) -> "InterestProfile":
        return cls(**data)
