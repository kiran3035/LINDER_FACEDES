"""Lindner Bid Intelligence - Alert and notification system."""

from .base import Notifier, NotificationPayload
from .smtp_notifier import SMTPNotifier
from .console_notifier import ConsoleNotifier

__all__ = ["Notifier", "NotificationPayload", "SMTPNotifier", "ConsoleNotifier"]


def get_notifier(
    smtp_host: str = "",
    smtp_port: int = 587,
    smtp_username: str = "",
    smtp_password: str = "",
    from_email: str = "",
    from_name: str = "",
) -> "Notifier":
    """
    Return the appropriate notifier based on configuration.

    If SMTP credentials are configured, use SMTPNotifier.
    Otherwise, fall back to ConsoleNotifier (logs to stdout).
    """
    if smtp_host and smtp_username and smtp_password:
        return SMTPNotifier(
            host=smtp_host,
            port=smtp_port,
            username=smtp_username,
            password=smtp_password,
            from_email=from_email,
            from_name=from_name,
        )
    return ConsoleNotifier()
