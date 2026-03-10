"""
HTML parser - extracts structured bid fields from web pages.

Strategy:
  1. trafilatura for clean main text extraction
  2. BeautifulSoup for structured field extraction (titles, dates, tables)
  3. Regex patterns for bid numbers, dates, dollar values
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from bs4 import BeautifulSoup
from dateutil import parser as dateutil_parser
import trafilatura

from lindner_logging import get_logger

logger = get_logger(__name__)

# Regex patterns for common bid fields
BID_NUMBER_PATTERNS = [
    r"(?:bid|rfp|rfq|solicitation|contract|project)\s*(?:no\.?|number|#|id)[\s:]*([A-Z0-9\-_/]+)",
    r"\b(RFP|RFQ|IFB|ITB|RFI|BAFO)[-\s]?(\d{4}[-\s]?\d{2,6})",
    r"(?:Solicitation|Procurement)\s+(?:No\.?|Number)[\s:]+([A-Z0-9\-]+)",
]

VALUE_PATTERNS = [
    r"\$\s*([\d,]+(?:\.\d+)?)\s*(?:million|M|MM)?",
    r"([\d,]+(?:\.\d+)?)\s*(?:million|M)\s*dollars?",
    r"estimated\s+(?:value|cost|budget)[\s:]*\$\s*([\d,]+(?:\.\d+)?)",
]

DUE_DATE_LABELS = [
    "due date",
    "submission deadline",
    "deadline",
    "due by",
    "proposals due",
    "bids due",
    "close date",
    "closing date",
    "bid opening",
    "submission date",
    "response due",
    "offer due",
]


@dataclass
class ParsedHTMLResult:
    """Structured data extracted from an HTML page."""

    title: str = ""
    issuer: str = ""
    bid_number: str = ""
    due_date: date | None = None
    due_date_raw: str = ""
    location_raw: str = ""
    description: str = ""
    scope_text: str = ""
    estimated_value: float | None = None
    estimated_value_raw: str = ""
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    project_type: str = ""
    qualification_requirements: str = ""
    attachment_urls: list[str] = field(default_factory=list)
    raw_text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class HTMLParser:
    """
    Extracts structured bid opportunity fields from HTML pages.

    Designed to work on generic bid/tender pages without site-specific
    hardcoding. Uses heuristics and patterns that work across most
    government and commercial procurement portals.
    """

    def parse(
        self,
        html: str,
        url: str,
        metadata: dict[str, Any] | None = None,
    ) -> ParsedHTMLResult:
        """
        Parse an HTML page and extract bid opportunity fields.

        Args:
            html: Raw HTML content
            url: Source URL (used for context)
            metadata: Optional metadata from the fetcher (title, feed fields, etc.)

        Returns:
            ParsedHTMLResult with all extractable fields populated
        """
        result = ParsedHTMLResult()
        metadata = metadata or {}

        soup = BeautifulSoup(html, "lxml")
        self._remove_noise(soup)
        soup_text = soup.get_text("\n", strip=True)

        clean_text = trafilatura.extract(
            html,
            include_tables=True,
            include_links=False,
            deduplicate=True,
        ) or ""
        combined_text = clean_text or soup_text
        result.raw_text = combined_text[:50000]

        result.title = (metadata.get("title") or self._extract_title(soup) or "")[:500]
        result.bid_number = self._extract_bid_number(combined_text, soup)
        result.due_date_raw, result.due_date = self._extract_due_date(combined_text, soup)
        result.estimated_value_raw, result.estimated_value = self._extract_value(combined_text, soup)
        result.issuer = self._extract_issuer(soup, combined_text)
        result.location_raw = self._extract_location(combined_text, soup)
        result.description = self._extract_description(combined_text, soup)[:5000]
        result.scope_text = self._extract_scope(combined_text, soup)[:3000]
        result.contact_email = self._extract_email(combined_text, soup)
        result.contact_phone = self._extract_phone(combined_text, soup)
        result.contact_name = self._extract_contact_name(combined_text, soup)
        result.qualification_requirements = self._extract_qualifications(combined_text, soup)[:2000]

        logger.debug(
            "HTML parsed",
            extra={
                "url": url,
                "title": result.title[:100],
                "has_bid_number": bool(result.bid_number),
                "has_due_date": result.due_date is not None,
            },
        )
        return result

    def _remove_noise(self, soup: BeautifulSoup) -> None:
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

    def _extract_title(self, soup: BeautifulSoup) -> str:
        for selector in ["h1", "title", ".bid-title", ".solicitation-title", ".page-title"]:
            elem = soup.select_one(selector)
            if elem and elem.get_text(strip=True):
                return elem.get_text(strip=True)

        meta = soup.find("meta", property="og:title")
        if meta and meta.get("content"):
            return meta["content"]

        return ""

    def _extract_bid_number(self, text: str, soup: BeautifulSoup) -> str:
        labeled = self._extract_labeled_value(
            soup,
            {"bid number", "bid no", "solicitation number", "solicitation no", "procurement number"},
        )
        if labeled:
            return labeled[:100]

        for pattern in BID_NUMBER_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                continue

            groups = [group.strip() for group in match.groups() if group]
            if groups:
                return "-".join(groups)[:100]

        return ""

    def _extract_due_date(self, text: str, soup: BeautifulSoup) -> tuple[str, date | None]:
        labeled = self._extract_labeled_value(
            soup,
            {"due date", "submission deadline", "deadline", "closing date", "response due"},
        )
        if labeled:
            return labeled, self._parse_date(labeled)

        for label in DUE_DATE_LABELS:
            pattern = (
                rf"(?:{re.escape(label)})[\s:]*("
                r"[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}"
                r"|\d{1,2}/\d{1,2}/\d{2,4}"
                r"|\d{4}-\d{2}-\d{2})"
            )
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                raw = match.group(1).strip()
                return raw, self._parse_date(raw)

        return "", None

    def _extract_value(self, text: str, soup: BeautifulSoup) -> tuple[str, float | None]:
        labeled = self._extract_labeled_value(
            soup,
            {"estimated value", "estimated budget", "estimated cost", "budget"},
        )
        if labeled:
            parsed = self._parse_value(labeled)
            if parsed is not None:
                return labeled, parsed

        for pattern in VALUE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                continue

            raw = match.group(0).strip()
            return raw, self._parse_value(raw)

        return "", None

    def _extract_issuer(self, soup: BeautifulSoup, text: str) -> str:
        labeled = self._extract_labeled_value(
            soup,
            {"issuing agency", "issuer", "agency", "organization"},
        )
        if labeled:
            return labeled[:200]

        for selector in [".agency-name", ".issuer", ".organization", ".department-name"]:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)[:200]

        meta = soup.find("meta", attrs={"name": "author"})
        if meta and meta.get("content"):
            return meta["content"][:200]

        match = re.search(
            r"(?:issued by|issuing (?:agency|office|entity|authority)|posted by)[\s:]+([A-Z][^\n.]{5,100})",
            text,
            re.IGNORECASE,
        )
        if match:
            return match.group(1).strip()[:200]

        return ""

    def _extract_location(self, text: str, soup: BeautifulSoup) -> str:
        labeled = self._extract_labeled_value(
            soup,
            {"location", "project location", "place of performance"},
        )
        if labeled:
            return labeled[:200]

        match = re.search(
            r"(?:location|project location|place of performance|state|city)[\s:]+([A-Z][^\n]{3,100})",
            text,
            re.IGNORECASE,
        )
        if match:
            return match.group(1).strip()[:200]
        return ""

    def _extract_description(self, text: str, soup: BeautifulSoup) -> str:
        for p in soup.find_all("p"):
            content = p.get_text(" ", strip=True)
            if len(content) > 100:
                return content

        return text[:2000] if text else ""

    def _extract_scope(self, text: str, soup: BeautifulSoup) -> str:
        section = self._extract_section_text(
            soup,
            {"scope of work", "scope of services", "project scope", "description of work"},
        )
        if section:
            return section[:3000]

        match = re.search(
            r"(?:scope of work|scope of services|project scope|description of work)[\s:]*\n?(.*?)(?:\n\n|\Z)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        if match:
            return match.group(1).strip()[:3000]
        return ""

    def _extract_email(self, text: str, soup: BeautifulSoup) -> str:
        for link in soup.select("a[href^='mailto:']"):
            href = link.get("href", "")
            if href.startswith("mailto:"):
                return href.replace("mailto:", "", 1).strip()

        match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
        return match.group(0) if match else ""

    def _extract_phone(self, text: str, soup: BeautifulSoup) -> str:
        labeled = self._extract_labeled_value(soup, {"phone", "telephone", "contact"})
        if labeled:
            match = re.search(
                r"(?:\+1[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}",
                labeled,
            )
            if match:
                return match.group(0)

        match = re.search(
            r"(?:\+1[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}",
            text,
        )
        return match.group(0) if match else ""

    def _extract_contact_name(self, text: str, soup: BeautifulSoup) -> str:
        labeled = self._extract_labeled_value(
            soup,
            {"contact", "point of contact", "poc", "attn"},
        )
        if labeled:
            match = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)", labeled)
            if match:
                return match.group(1).strip()

        match = re.search(
            r"(?:contact|point of contact|poc|attn)[\s:]+([A-Z][a-z]+\s+[A-Z][a-z]+)",
            text,
            re.IGNORECASE,
        )
        return match.group(1).strip() if match else ""

    def _extract_qualifications(self, text: str, soup: BeautifulSoup) -> str:
        section = self._extract_section_text(
            soup,
            {"minimum qualifications", "qualifications", "requirements", "eligibility"},
        )
        if section:
            return section[:2000]

        match = re.search(
            r"(?:qualifications?|requirements?|eligibility|minimum requirements?)[\s:]*\n?(.*?)(?:\n\n|\Z)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        if match:
            return match.group(1).strip()[:2000]
        return ""

    def _extract_labeled_value(self, soup: BeautifulSoup, labels: set[str]) -> str:
        normalized_labels = {label.lower().rstrip(":") for label in labels}

        for row in soup.select("tr"):
            cells = row.find_all(["th", "td"])
            if len(cells) < 2:
                continue

            key = cells[0].get_text(" ", strip=True).lower().rstrip(":")
            if key in normalized_labels:
                value = cells[1].get_text(" ", strip=True)
                if value:
                    return value

        for label in soup.find_all(["dt", "th", "strong", "b"]):
            key = label.get_text(" ", strip=True).lower().rstrip(":")
            if key not in normalized_labels:
                continue

            next_elem = label.find_next(["dd", "td", "p", "div", "ul"])
            if next_elem:
                value = next_elem.get_text(" ", strip=True)
                if value:
                    return value

        return ""

    def _extract_section_text(self, soup: BeautifulSoup, headings: set[str]) -> str:
        normalized = {heading.lower() for heading in headings}
        for heading in soup.find_all(["h2", "h3", "h4"]):
            heading_text = heading.get_text(" ", strip=True).lower()
            if heading_text not in normalized:
                continue

            parts: list[str] = []
            for sibling in heading.find_next_siblings():
                if sibling.name in {"h2", "h3", "h4"}:
                    break
                text = sibling.get_text(" ", strip=True)
                if text:
                    parts.append(text)

            if parts:
                return "\n".join(parts)

        return ""

    def _parse_date(self, raw: str) -> date | None:
        try:
            return dateutil_parser.parse(raw, fuzzy=True).date()
        except Exception:
            return None

    def _parse_value(self, raw: str) -> float | None:
        match = re.search(r"([\d,]+(?:\.\d+)?)", raw)
        if not match:
            return None

        value_str = match.group(1).replace(",", "")
        try:
            value = float(value_str)
        except ValueError:
            return None

        if re.search(r"million|MM?\b", raw, re.IGNORECASE):
            value *= 1_000_000
        return value
