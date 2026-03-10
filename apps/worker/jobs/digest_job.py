"""
Digest job - generates and sends the daily opportunity digest email.

Flow:
  1. Query high-scoring new/active opportunities from last 24 hours
  2. Format digest email
  3. Send via configured notifier (SMTP or console)
  4. Save AlertEvent to Firestore
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from lindner_alerts import get_notifier
from lindner_config import get_settings
from lindner_logging import get_logger
from lindner_storage import FirestoreAdapter

logger = get_logger(__name__)


def run_digest() -> None:
    """Generate and send the daily digest email."""
    settings = get_settings()
    db = FirestoreAdapter(project_id=settings.gcp_project_id or None)

    # Get high-scoring opportunities from last 24h
    cutoff = (datetime.utcnow() - timedelta(hours=25)).isoformat()

    opportunities = db.list_all(
        "opportunities",
        filters=[
            ("match_score", ">=", 40.0),
            ("status", "in", ["new", "active", "updated"]),
        ],
        order_by="match_score",
        direction="DESCENDING",
        limit=50,
    )

    # Filter to recently detected (Firestore can't do range + sort on different fields)
    recent_opps = [
        o for o in opportunities
        if o.get("detected_at", "") >= cutoff
    ]

    logger.info(
        "Digest job: found opportunities",
        extra={"total": len(opportunities), "recent": len(recent_opps)}
    )

    # Get recipients from settings
    recipients = settings.alert_recipients
    if not recipients:
        logger.warning("No alert recipients configured; skipping digest")
        return

    # Send digest
    notifier = get_notifier(
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        smtp_username=settings.smtp_username,
        smtp_password=settings.smtp_password,
        from_email=settings.smtp_from_email,
        from_name=settings.smtp_from_name,
    )

    success = notifier.send_digest(
        recipients=recipients,
        opportunities=recent_opps,
        period="daily",
    )

    # Record alert event
    alert_event = {
        "id": str(uuid.uuid4()),
        "alert_type": "daily_digest",
        "title": f"Daily Digest: {len(recent_opps)} opportunities",
        "body": f"Digest sent to {len(recipients)} recipients",
        "channels": ["email"],
        "opportunity_ids": [o["id"] for o in recent_opps[:20]],
        "sent": success,
        "sent_at": datetime.utcnow().isoformat() if success else None,
        "recipients": recipients,
        "created_at": datetime.utcnow().isoformat(),
    }
    db.set("alerts", alert_event["id"], alert_event)

    logger.info(
        "Digest job completed",
        extra={"success": success, "opportunities_included": len(recent_opps)}
    )


def run_urgent_alerts() -> None:
    """Send urgent alerts for near-due-date high-score opportunities."""
    settings = get_settings()
    db = FirestoreAdapter(project_id=settings.gcp_project_id or None)

    # Opportunities with URGENT_DUE_DATE flag
    high_score_opps = db.list_all(
        "opportunities",
        filters=[("match_priority", "in", ["critical", "high"])],
        order_by="match_score",
        direction="DESCENDING",
        limit=10,
    )

    urgent = [
        o for o in high_score_opps
        if "URGENT_DUE_DATE" in (o.get("flags") or [])
        or "NEAR_DUE_DATE" in (o.get("flags") or [])
    ]

    if not urgent:
        return

    recipients = settings.alert_recipients
    if not recipients:
        return

    notifier = get_notifier(
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        smtp_username=settings.smtp_username,
        smtp_password=settings.smtp_password,
        from_email=settings.smtp_from_email,
        from_name=settings.smtp_from_name,
    )

    from lindner_alerts.base import NotificationPayload
    lines = [f"URGENT: {len(urgent)} high-priority bids approaching deadline\n"]
    for opp in urgent:
        lines.append(
            f"• {opp['title'][:80]} | Score: {opp.get('match_score', 0):.0f} | "
            f"Due: {opp.get('due_date', 'TBD')} | {opp.get('source_url', '#')}"
        )

    notifier.send(NotificationPayload(
        subject=f"URGENT: {len(urgent)} bid deadlines approaching",
        body_text="\n".join(lines),
        recipients=recipients,
    ))

    logger.info("Urgent alerts sent", extra={"count": len(urgent)})
