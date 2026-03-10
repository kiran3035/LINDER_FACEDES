"""Abstract notifier interface."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field


@dataclass
class NotificationPayload:
    """A notification to send through a channel."""

    subject: str
    body_text: str
    body_html: str = ""
    recipients: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


class Notifier(abc.ABC):
    """
    Abstract notification channel interface.

    Implementations:
      - SMTPNotifier: Email via SMTP (any provider)
      - ConsoleNotifier: Log to stdout (development fallback)
      - WebhookNotifier: POST to HTTP endpoint (future)
      - SlackNotifier: Slack webhook (future)
    """

    @abc.abstractmethod
    def send(self, payload: NotificationPayload) -> bool:
        """
        Send a notification.

        Args:
            payload: The notification content and recipients

        Returns:
            True if sent successfully, False otherwise
        """
        ...  # pragma: no cover

    def send_digest(
        self,
        recipients: list[str],
        opportunities: list[dict],
        period: str = "daily",
    ) -> bool:
        """
        Send a digest email with multiple opportunities.

        Default implementation calls send() with formatted digest content.
        """
        subject, body_text, body_html = self._format_digest(opportunities, period)
        return self.send(NotificationPayload(
            subject=subject,
            body_text=body_text,
            body_html=body_html,
            recipients=recipients,
        ))

    def _format_digest(
        self, opportunities: list[dict], period: str
    ) -> tuple[str, str, str]:
        """Format a digest email from a list of opportunity dicts."""
        count = len(opportunities)
        subject = f"Lindner Bid Intelligence: {count} new {'opportunity' if count == 1 else 'opportunities'} ({period})"

        lines = [
            f"Bid Intelligence Digest - {period.title()}",
            "=" * 50,
            f"Found {count} matching bid opportunities.",
            "",
        ]

        html_rows = []
        for i, opp in enumerate(opportunities[:20], 1):
            score = opp.get("match_score", 0)
            title = opp.get("title", "Untitled")[:80]
            due = opp.get("due_date", "N/A")
            issuer = opp.get("issuer", "Unknown")
            url = opp.get("source_url", "#")

            lines.extend([
                f"{i}. {title}",
                f"   Score: {score:.0f}/100 | Due: {due} | Issuer: {issuer}",
                f"   URL: {url}",
                "",
            ])

            html_rows.append(
                f"<tr>"
                f"<td>{i}</td>"
                f"<td><a href='{url}'>{title}</a></td>"
                f"<td>{score:.0f}</td>"
                f"<td>{due}</td>"
                f"<td>{issuer}</td>"
                f"</tr>"
            )

        body_text = "\n".join(lines)
        body_html = f"""
        <html><body>
        <h2>Lindner Bid Intelligence — {period.title()} Digest</h2>
        <p>Found <strong>{count}</strong> matching opportunities.</p>
        <table border="1" cellpadding="8" style="border-collapse:collapse;font-family:Arial">
        <thead><tr>
          <th>#</th><th>Opportunity</th><th>Score</th><th>Due Date</th><th>Issuer</th>
        </tr></thead>
        <tbody>{''.join(html_rows)}</tbody>
        </table>
        <p style="color:#888;font-size:12px">
          Lindner Bid Intelligence Platform — Unsubscribe by contacting your admin
        </p>
        </body></html>
        """

        return subject, body_text, body_html
