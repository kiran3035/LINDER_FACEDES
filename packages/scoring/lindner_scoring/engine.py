"""
Scoring engine - orchestrates Stage A and Stage B for an opportunity.

Returns a complete MatchResult ready for storage.
"""

from __future__ import annotations

from datetime import date, datetime

from lindner_logging import get_logger
from lindner_schemas import (
    Opportunity,
    InterestProfile,
    MatchResult,
    MatchPriority,
    HardFilterResult,
)
from .hard_filters import HardFilterStage
from .soft_scorer import SoftScorer

logger = get_logger(__name__)

SCORER_VERSION = "1.0.0"

PRIORITY_THRESHOLDS = [
    (80.0, MatchPriority.CRITICAL),
    (60.0, MatchPriority.HIGH),
    (40.0, MatchPriority.MEDIUM),
    (20.0, MatchPriority.LOW),
    (0.0, MatchPriority.NONE),
]


class ScoringEngine:
    """
    Two-stage matching engine.

    Stage A: HardFilterStage — binary pass/fail gates
    Stage B: SoftScorer — weighted 0-100 relevance score

    Usage:
        engine = ScoringEngine(ai_adapter=None)  # No AI by default
        result = engine.evaluate(opportunity, profile, source_trust_level=7)
    """

    def __init__(self, ai_adapter=None) -> None:
        self._hard_filter = HardFilterStage()
        self._soft_scorer = SoftScorer(ai_adapter=ai_adapter)

    def evaluate(
        self,
        opportunity: Opportunity,
        profile: InterestProfile,
        source_trust_level: int = 5,
    ) -> MatchResult:
        """
        Full two-stage evaluation of an opportunity.

        Args:
            opportunity: The opportunity to score
            profile: The active interest profile
            source_trust_level: Trust level of the source (1-10)

        Returns:
            Complete MatchResult with all scores and explanations
        """
        # Stage A: Hard filters
        hard_result: HardFilterResult = self._hard_filter.evaluate(
            opportunity, profile, source_trust_level
        )

        match_id = opportunity.id  # Use opp ID as match ID (one-to-one)

        if not hard_result.passed:
            logger.debug(
                "Opportunity filtered out",
                extra={
                    "opportunity_id": opportunity.id,
                    "reasons": hard_result.failed_filters,
                }
            )
            return MatchResult(
                id=match_id,
                opportunity_id=opportunity.id,
                profile_id=profile.id,
                hard_filter=hard_result,
                overall_score=0.0,
                confidence=1.0,
                priority=MatchPriority.NONE,
                exclusion_reasons=hard_result.failed_filters,
                scored_at=datetime.utcnow(),
                scorer_version=SCORER_VERSION,
            )

        # Stage B: Soft scoring
        soft_score = self._soft_scorer.score(opportunity, profile)
        overall = self._soft_scorer.compute_overall(soft_score, profile.score_weights)

        priority = self._compute_priority(overall)
        confidence = self._compute_confidence(opportunity, soft_score)
        reasons = self._build_reasons(opportunity, soft_score, profile)
        flags = self._compute_flags(opportunity, overall)

        result = MatchResult(
            id=match_id,
            opportunity_id=opportunity.id,
            profile_id=profile.id,
            hard_filter=hard_result,
            soft_score=soft_score,
            overall_score=round(overall, 2),
            confidence=round(confidence, 3),
            priority=priority,
            score_reasons=reasons,
            flags=flags,
            scored_at=datetime.utcnow(),
            scorer_version=SCORER_VERSION,
        )

        logger.info(
            "Opportunity scored",
            extra={
                "opportunity_id": opportunity.id,
                "score": overall,
                "priority": priority,
                "title": opportunity.title[:80],
            }
        )
        return result

    def _compute_priority(self, score: float) -> MatchPriority:
        for threshold, priority in PRIORITY_THRESHOLDS:
            if score >= threshold:
                return priority
        return MatchPriority.NONE

    def _compute_confidence(self, opportunity: Opportunity, soft_score) -> float:
        """
        Estimate confidence in the score based on data completeness.

        More extracted fields = higher confidence.
        """
        filled_fields = sum([
            bool(opportunity.title),
            bool(opportunity.issuer),
            bool(opportunity.due_date),
            bool(opportunity.description and len(opportunity.description) > 100),
            bool(opportunity.estimated_value),
            bool(opportunity.bid_number),
            bool(opportunity.location_raw),
        ])
        return min(1.0, filled_fields / 7.0)

    def _build_reasons(
        self,
        opportunity: Opportunity,
        soft_score,
        profile: InterestProfile,
    ) -> list[str]:
        """Build human-readable score explanation."""
        reasons = []

        if soft_score.keyword_score > 60:
            matched_kws = []
            for ev in soft_score.evidence:
                matched_kws.extend(ev.keywords_matched)
            if matched_kws:
                reasons.append(f"Strong facade/envelope keywords: {', '.join(matched_kws[:5])}")
        elif soft_score.keyword_score > 30:
            reasons.append("Partial facade keyword match")
        else:
            reasons.append("Low keyword relevance")

        if opportunity.state and soft_score.geography_score >= 70:
            reasons.append(f"Target geography: {opportunity.state}")
        elif soft_score.geography_score < 40:
            reasons.append(f"Non-target geography: {opportunity.state or 'unknown'}")

        if opportunity.estimated_value:
            reasons.append(f"Estimated value: ${opportunity.estimated_value:,.0f}")

        if opportunity.due_date:
            days = (opportunity.due_date - date.today()).days
            if days <= 14:
                reasons.append(f"URGENT: {days} days until due date")
            else:
                reasons.append(f"Due in {days} days")

        return reasons

    def _compute_flags(self, opportunity: Opportunity, score: float) -> list[str]:
        """Generate flag tags for the match result."""
        flags: list[str] = []

        if score >= 80:
            flags.append("HIGH_SCORE")

        if opportunity.due_date:
            days = (opportunity.due_date - date.today()).days
            if days <= 7:
                flags.append("URGENT_DUE_DATE")
            elif days <= 14:
                flags.append("NEAR_DUE_DATE")

        if opportunity.estimated_value and opportunity.estimated_value >= 10_000_000:
            flags.append("HIGH_VALUE")

        if not opportunity.bid_number:
            flags.append("NO_BID_NUMBER")

        if not opportunity.issuer:
            flags.append("NO_ISSUER")

        return flags
