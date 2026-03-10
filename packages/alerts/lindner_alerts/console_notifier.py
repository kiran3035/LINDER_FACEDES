"""Console notifier - development fallback when SMTP not configured."""

from __future__ import annotations

from lindner_logging import get_logger
from .base import Notifier, NotificationPayload

logger = get_logger(__name__)


class ConsoleNotifier(Notifier):
    """
    Logs notifications to stdout instead of sending email.

    Used when SMTP credentials are not configured.
    Suitable for local development and testing.
    """

    def send(self, payload: NotificationPayload) -> bool:
        """Log the notification to stdout."""
        logger.info(
            "CONSOLE NOTIFICATION (no SMTP configured)",
            extra={
                "subject": payload.subject,
                "recipients": payload.recipients,
                "body_preview": payload.body_text[:500],
            }
        )

        # Also print to stdout for visibility in dev
        print("\n" + "=" * 60)
        print(f"NOTIFICATION: {payload.subject}")
        print(f"TO: {', '.join(payload.recipients)}")
        print("-" * 60)
        print(payload.body_text[:1000])
        print("=" * 60 + "\n")

        return True
