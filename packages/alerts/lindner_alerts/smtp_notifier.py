"""SMTP email notifier - vendor-agnostic, works with any SMTP server."""

from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from lindner_logging import get_logger
from .base import Notifier, NotificationPayload

logger = get_logger(__name__)


class SMTPNotifier(Notifier):
    """
    Email notifier using standard SMTP.

    Compatible with:
      - Gmail (smtp.gmail.com:587)
      - SendGrid (smtp.sendgrid.net:587)
      - Mailgun (smtp.mailgun.org:587)
      - Amazon SES (email-smtp.<region>.amazonaws.com:587)
      - Any STARTTLS SMTP server

    Cost: Use free tiers of SendGrid (100/day) or Mailgun (1000/mo)
    for near-zero cost email alerts.
    """

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        from_email: str,
        from_name: str = "Lindner Bid Intelligence",
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._from_email = from_email
        self._from_name = from_name

    def send(self, payload: NotificationPayload) -> bool:
        """Send an email to all recipients."""
        if not payload.recipients:
            logger.warning("No recipients configured for email notification")
            return False

        msg = MIMEMultipart("alternative")
        msg["Subject"] = payload.subject
        msg["From"] = f"{self._from_name} <{self._from_email}>"
        msg["To"] = ", ".join(payload.recipients)

        # Plain text part
        msg.attach(MIMEText(payload.body_text, "plain", "utf-8"))

        # HTML part (if provided)
        if payload.body_html:
            msg.attach(MIMEText(payload.body_html, "html", "utf-8"))

        try:
            with smtplib.SMTP(self._host, self._port) as server:
                server.ehlo()
                server.starttls()
                server.login(self._username, self._password)
                server.sendmail(
                    self._from_email,
                    payload.recipients,
                    msg.as_string(),
                )

            logger.info(
                "Email sent",
                extra={
                    "subject": payload.subject,
                    "recipients": len(payload.recipients),
                }
            )
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP authentication failed", extra={"host": self._host})
            return False
        except smtplib.SMTPException as exc:
            logger.error("SMTP send failed", extra={"error": str(exc)})
            return False
        except Exception as exc:
            logger.error("Unexpected email error", extra={"error": str(exc)})
            return False
