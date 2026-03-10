"""Stage B: Soft scoring - weighted relevance across multiple dimensions."""

from __future__ import annotations


from lindner_logging import get_logger
from lindner_schemas import Opportunity, InterestProfile, SoftScore, EvidenceSnippet

logger = get_logger(__name__)


class SoftScorer:
    """
    Stage B soft scoring - computes a 0-100 relevance score.

    Dimensions:
      - keyword_score: Facade/envelope keyword presence and frequency
      - geography_score: Geographic alignment with preferred areas
      - project_type_score: Project type match to preferred types
      - value_range_score: Project value within acceptable range
      - sector_score: Sector alignment with weighted preferences
      - semantic_score: Pluggable semantic similarity (default 0 if no AI adapter)

    Each dimension produces 0-100. Final score is weighted average
    using profile.score_weights.
    """

    def __init__(self, ai_adapter=None) -> None:
        """
        Args:
            ai_adapter: Optional embedding adapter for semantic scoring.
                        If None, semantic_score is always 0.
        """
        self._ai = ai_adapter

    def score(
        self,
        opportunity: Opportunity,
        profile: InterestProfile,
    ) -> SoftScore:
        """
        Compute soft relevance score for an opportunity.

        Args:
            opportunity: The opportunity to score
            profile: The active interest profile

        Returns:
            SoftScore with per-dimension scores and evidence snippets
        """
        combined_text = (
            f"{opportunity.title} {opportunity.description} "
            f"{opportunity.scope_text} {opportunity.qualification_requirements}"
        ).lower()

        evidence: list[EvidenceSnippet] = []

        # --- Keyword score ---
        keyword_score, kw_evidence = self._score_keywords(
            combined_text, opportunity, profile
        )
        evidence.extend(kw_evidence)

        # --- Geography score ---
        geography_score = self._score_geography(opportunity, profile)

        # --- Project type score ---
        project_type_score = self._score_project_type(opportunity, profile)

        # --- Value range score ---
        value_range_score = self._score_value_range(opportunity, profile)

        # --- Sector score ---
        sector_score, sector_evidence = self._score_sector(combined_text, profile)
        evidence.extend(sector_evidence)

        # --- Semantic score ---
        semantic_score = 0.0
        if self._ai is not None:
            try:
                semantic_score = self._ai.similarity_score(
                    opportunity.description or opportunity.title,
                    profile.primary_keywords.keywords,
                )
            except Exception as exc:
                logger.warning("Semantic scoring failed", extra={"error": str(exc)})

        weights = profile.score_weights
        return SoftScore(
            keyword_score=keyword_score,
            geography_score=geography_score,
            project_type_score=project_type_score,
            value_range_score=value_range_score,
            sector_score=sector_score,
            semantic_score=semantic_score,
            weights_used=weights,
            evidence=evidence,
        )

    def compute_overall(self, soft: SoftScore, weights: dict[str, float]) -> float:
        """Compute weighted average overall score (0-100)."""
        score = (
            soft.keyword_score * weights.get("keywords", 0.35)
            + soft.geography_score * weights.get("geography", 0.20)
            + soft.project_type_score * weights.get("project_type", 0.20)
            + soft.value_range_score * weights.get("value_range", 0.10)
            + soft.sector_score * weights.get("sector", 0.10)
            + soft.semantic_score * weights.get("semantic", 0.05)
        )
        return min(100.0, max(0.0, score))

    # ---- Dimension scorers ----

    def _score_keywords(
        self,
        text: str,
        opportunity: Opportunity,
        profile: InterestProfile,
    ) -> tuple[float, list[EvidenceSnippet]]:
        """Score keyword presence. Primary keywords weighted 2x secondary."""
        evidence: list[EvidenceSnippet] = []
        total_possible = 0.0
        total_earned = 0.0

        def check_group(group, weight_multiplier: float) -> None:
            nonlocal total_possible, total_earned
            matched_keywords: list[str] = []
            for kw in group.keywords:
                if kw.lower() in text:
                    matched_keywords.append(kw)

            # Score: fraction of keywords matched, scaled 0-100
            group_score = 0.0
            if matched_keywords:
                fraction = len(matched_keywords) / max(len(group.keywords), 1)
                group_score = min(100.0, fraction * 100.0 * weight_multiplier)

                # Add evidence snippets for matched keywords
                for kw in matched_keywords[:3]:  # Cap evidence items
                    idx = text.find(kw.lower())
                    snippet = text[max(0, idx - 50): idx + 100].strip()
                    evidence.append(
                        EvidenceSnippet(
                            field="description",
                            text=snippet,
                            keywords_matched=[kw],
                            weight=group.weight,
                        )
                    )

            total_possible += 100.0 * weight_multiplier
            total_earned += group_score

        check_group(profile.primary_keywords, weight_multiplier=2.0)
        check_group(profile.secondary_keywords, weight_multiplier=1.2)

        final_score = (total_earned / total_possible * 100.0) if total_possible > 0 else 0.0
        return min(100.0, final_score), evidence

    def _score_geography(self, opp: Opportunity, profile: InterestProfile) -> float:
        """Score geographic alignment (0-100)."""
        if not opp.state:
            return 50.0  # Unknown state: neutral score

        geo = profile.geography
        weight = geo.state_weights.get(opp.state, None)

        if weight is not None:
            return weight * 100.0

        if opp.state in (geo.include_states or []):
            return 70.0  # In target list but no specific weight

        return 30.0  # State allowed but not preferred

    def _score_project_type(self, opp: Opportunity, profile: InterestProfile) -> float:
        """Score project type alignment (0-100)."""
        if not opp.project_type:
            return 50.0  # Unknown: neutral

        if opp.project_type in profile.preferred_project_types:
            # Higher preferred score for types at start of list
            idx = profile.preferred_project_types.index(opp.project_type)
            return max(60.0, 100.0 - idx * 5.0)

        return 20.0  # Not in preferred list but not excluded

    def _score_value_range(self, opp: Opportunity, profile: InterestProfile) -> float:
        """Score project value alignment (0-100)."""
        value = opp.estimated_value

        if value is None:
            return 50.0  # Unknown value: neutral

        min_val = profile.min_project_value or 0.0
        max_val = profile.max_project_value

        if value < min_val:
            # Below minimum: score drops proportionally
            fraction = value / min_val if min_val > 0 else 0.0
            return fraction * 40.0

        if max_val and value > max_val:
            # Above maximum: allowed but score drops
            return 60.0

        # Within range: score based on position
        if max_val:
            mid_val = (min_val + max_val) / 2
            distance = abs(value - mid_val) / (max_val - min_val + 1)
            return 100.0 - distance * 30.0

        return 80.0  # No max, above min

    def _score_sector(
        self, text: str, profile: InterestProfile
    ) -> tuple[float, list[EvidenceSnippet]]:
        """Score sector alignment using weighted sector rules (0-100)."""
        evidence: list[EvidenceSnippet] = []
        best_score = 50.0  # Default neutral

        for sector in profile.sector_weights:
            matched = [kw for kw in sector.keywords if kw.lower() in text]
            if matched:
                score = min(100.0, sector.weight * 70.0)
                if score > best_score:
                    best_score = score
                evidence.append(
                    EvidenceSnippet(
                        field="sector",
                        text=f"Sector '{sector.sector}' matched",
                        keywords_matched=matched[:3],
                        weight=sector.weight,
                    )
                )

        return best_score, evidence
