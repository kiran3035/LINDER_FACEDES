"""
Score job - runs the matching engine on all unscored opportunities.

Flow:
  1. Query opportunities where match_score is null
  2. Load active interest profile from Firestore
  3. Run ScoringEngine on each opportunity
  4. Save MatchResult to Firestore
  5. Update opportunity with score and priority
  6. Publish alert event for high-score opportunities
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from lindner_ai import get_adapter
from lindner_config import get_settings
from lindner_logging import get_logger
from lindner_schemas import InterestProfile, Opportunity
from lindner_scoring import ScoringEngine
from lindner_storage import FirestoreAdapter

logger = get_logger(__name__)


async def run_score() -> None:
    """Score all opportunities that haven't been scored yet."""
    settings = get_settings()
    db = FirestoreAdapter(project_id=settings.gcp_project_id or None)

    # Load interest profile
    profile_data = db.get_interest_profile()
    if not profile_data:
        logger.warning("No interest profile configured; using defaults")
        profile = InterestProfile()
    else:
        profile = InterestProfile(**profile_data)

    # Get AI adapter (None = no AI; TFIDFAdapter if enabled)
    ai_adapter = get_adapter(enable_ai=settings.enable_ai_enrichment)
    engine = ScoringEngine(ai_adapter=ai_adapter)

    # Process unscored opportunities
    unscored = db.list_all(
        "opportunities",
        filters=[("match_score", "==", None)],
        limit=500,
    )

    logger.info("Starting score job", extra={"unscored_count": len(unscored)})

    for opp_data in unscored:
        opp_id = opp_data["id"]
        try:
            opp = Opportunity.from_firestore(opp_id, opp_data)

            # Get source trust level
            source_data = db.get("sources", opp.source_id) or {}
            trust_level = source_data.get("trust_level", 5)

            # Run scoring engine
            match_result = engine.evaluate(opp, profile, source_trust_level=trust_level)

            # Save match result
            db.set("matches", match_result.id, match_result.to_firestore())

            # Update opportunity with score
            db.update("opportunities", opp_id, {
                "match_score": match_result.overall_score,
                "match_priority": match_result.priority,
                "updated_at": datetime.utcnow().isoformat(),
            })

            logger.info(
                "Opportunity scored",
                extra={
                    "opportunity_id": opp_id,
                    "score": match_result.overall_score,
                    "priority": match_result.priority,
                }
            )

            # Publish alert event for high-scoring opportunities
            if match_result.overall_score >= 60:
                await _publish_alert_event(opp_id, match_result.overall_score, settings)

        except Exception as exc:
            logger.error(
                "Scoring failed",
                extra={"opportunity_id": opp_id, "error": str(exc)},
                exc_info=True,
            )

    logger.info("Score job completed", extra={"scored": len(unscored)})


async def _publish_alert_event(opp_id: str, score: float, settings: Any) -> None:
    """Publish an alert event for a high-scoring opportunity."""
    if not settings.gcp_project_id or not settings.alert_events_topic:
        return
    try:
        from google.cloud import pubsub_v1
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(settings.gcp_project_id, settings.alert_events_topic)
        message = {
            "alert_type": "new_high_score",
            "opportunity_id": opp_id,
            "score": score,
        }
        publisher.publish(topic_path, json.dumps(message).encode())
    except Exception as exc:
        logger.warning("Failed to publish alert event", extra={"error": str(exc)})
