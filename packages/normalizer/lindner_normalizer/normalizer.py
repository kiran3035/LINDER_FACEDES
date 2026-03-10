"""
Normalizer - converts ParsedHTMLResult into a canonical Opportunity.

Handles:
  - US state detection from location strings
  - Project type classification from title/description
  - NAICS code extraction
  - Issuer type classification (public/private)
  - Title cleaning
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from lindner_logging import get_logger
from lindner_parser.html_parser import ParsedHTMLResult
from lindner_schemas import Opportunity, ContactInfo

logger = get_logger(__name__)

US_STATES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
    "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY", "District of Columbia": "DC",
}

STATE_ABBREVS = {v: v for v in US_STATES.values()}

PROJECT_TYPE_PATTERNS = {
    "office": ["office", "headquarters", "hq", "corporate campus"],
    "education": ["university", "college", "school", "academic", "campus"],
    "healthcare": ["hospital", "medical center", "clinic", "health system"],
    "government": ["federal", "municipal", "courthouse", "city hall", "embassy", "government"],
    "hospitality": ["hotel", "resort", "convention center", "conference center"],
    "mixed_use": ["mixed-use", "mixed use", "transit-oriented development"],
    "retail": ["retail", "shopping center", "mall", "store"],
    "residential": ["apartment", "residential", "housing", "condominium"],
    "industrial": ["warehouse", "industrial", "manufacturing", "data center"],
    "cultural": ["museum", "library", "theater", "performing arts"],
    "transportation": ["airport", "transit", "station", "port"],
    "sports": ["stadium", "arena", "recreation center"],
}

PUBLIC_ISSUER_KEYWORDS = [
    "city of", "county of", "state of", "department of", "authority",
    "district", "municipal", "government", "federal", "agency", "commission",
    "university", "school district", "port authority",
]


class Normalizer:
    """
    Transforms parsed HTML fields into a canonical Opportunity record.

    Single responsibility: field normalization and classification.
    Does NOT persist data - that's the worker's job.
    """

    def normalize(
        self,
        parsed: ParsedHTMLResult,
        source_id: str,
        source_name: str = "",
        raw_document_id: str = "",
        crawl_run_id: str = "",
        source_url: str = "",
        url: str | None = None,
    ) -> Opportunity:
        """
        Create a canonical Opportunity from a ParsedHTMLResult.

        Args:
            parsed: Output from HTMLParser.parse()
            source_id: ID of the source
            source_name: Display name of the source
            raw_document_id: ID of the RawDocument in Firestore
            crawl_run_id: ID of the CrawlRun
            source_url: URL of the source page

        Returns:
            Normalized Opportunity (not yet persisted)
        """
        resolved_source_url = source_url or url or ""
        opportunity_id = str(uuid.uuid4())

        title = self._clean_title(parsed.title or resolved_source_url)
        state = self._extract_state(parsed.location_raw)
        country = "US"
        project_type = self._classify_project_type(title, parsed.description)
        issuer_type = self._classify_issuer_type(parsed.issuer)

        return Opportunity(
            id=opportunity_id,
            source_id=source_id,
            source_name=source_name,
            raw_document_id=raw_document_id,
            crawl_run_id=crawl_run_id,
            source_url=resolved_source_url,

            # Core fields
            title=title,
            issuer=parsed.issuer or "",
            issuer_type=issuer_type,
            bid_number=parsed.bid_number or "",

            # Geography
            location_raw=parsed.location_raw or "",
            state=state,
            country=country,

            # Dates
            due_date=parsed.due_date,
            due_date_raw=parsed.due_date_raw or "",

            # Financial
            estimated_value=parsed.estimated_value,
            estimated_value_raw=parsed.estimated_value_raw or "",

            # Classification
            project_type=project_type,
            project_categories=self._extract_categories(title, parsed.description),

            # Content
            description=parsed.description or "",
            scope_text=parsed.scope_text or "",
            qualification_requirements=parsed.qualification_requirements or "",

            # Contact
            contact=ContactInfo(
                name=parsed.contact_name or None,
                email=parsed.contact_email or None,
                phone=parsed.contact_phone or None,
                organization=parsed.issuer or None,
            ),

            # Attachments
            attachment_urls=parsed.attachment_urls,

            # Timestamps
            detected_at=datetime.utcnow(),
            last_seen_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

    def _clean_title(self, title: str) -> str:
        """Remove common noise from bid titles."""
        if not title:
            return "Untitled Opportunity"
        # Remove common prefixes
        title = re.sub(r"^(bid|rfp|rfq|solicitation|notice)[\s:]+", "", title, flags=re.IGNORECASE)
        return title.strip()[:500] or "Untitled Opportunity"

    def _extract_state(self, location: str) -> str:
        """Extract US state abbreviation from a location string."""
        if not location:
            return ""

        # Check full state names
        for state_name, abbrev in US_STATES.items():
            if re.search(rf"\b{re.escape(state_name)}\b", location, re.IGNORECASE):
                return abbrev

        # Check 2-letter abbreviations
        match = re.search(r"\b([A-Z]{2})\b", location)
        if match and match.group(1) in STATE_ABBREVS:
            return match.group(1)

        return ""

    def _classify_project_type(self, title: str, description: str) -> str:
        """Classify project type from title and description text."""
        text = f"{title} {description}".lower()
        for project_type, keywords in PROJECT_TYPE_PATTERNS.items():
            if any(kw in text for kw in keywords):
                return project_type
        return "commercial"

    def _classify_issuer_type(self, issuer: str) -> str:
        """Determine if issuer is public or private."""
        if not issuer:
            return "unknown"
        issuer_lower = issuer.lower()
        if any(kw in issuer_lower for kw in PUBLIC_ISSUER_KEYWORDS):
            return "public"
        return "private"

    def _extract_categories(self, title: str, description: str) -> list[str]:
        """Extract project category tags from text."""
        text = f"{title} {description}".lower()
        categories = []
        for project_type, keywords in PROJECT_TYPE_PATTERNS.items():
            if any(kw in text for kw in keywords):
                categories.append(project_type)
        return categories[:5]
