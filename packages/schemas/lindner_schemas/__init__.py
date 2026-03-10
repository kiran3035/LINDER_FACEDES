"""Lindner Bid Intelligence Platform - Shared Pydantic Schemas."""

from .source import Source, SourceType, SourceStatus, CrawlPolicy, RateLimitPolicy
from .crawl import CrawlRun, CrawlRunStatus, CrawlStats
from .document import RawDocument, DocumentType
from .opportunity import Opportunity, OpportunityVersion, OpportunityStatus, ContactInfo, AttachmentRef
from .match import MatchResult, MatchPriority, HardFilterResult, SoftScore, EvidenceSnippet
from .profile import InterestProfile, GeographyRule, SectorWeight, KeywordGroup
from .review import AnalystReview, ReviewAction
from .alert import AlertEvent, AlertType, AlertChannel
from .user import User, UserRole

__all__ = [
    "Source", "SourceType", "SourceStatus", "CrawlPolicy", "RateLimitPolicy",
    "CrawlRun", "CrawlRunStatus", "CrawlStats",
    "RawDocument", "DocumentType",
    "Opportunity", "OpportunityVersion", "OpportunityStatus", "ContactInfo", "AttachmentRef",
    "MatchResult", "MatchPriority", "HardFilterResult", "SoftScore", "EvidenceSnippet",
    "InterestProfile", "GeographyRule", "SectorWeight", "KeywordGroup",
    "AnalystReview", "ReviewAction",
    "AlertEvent", "AlertType", "AlertChannel",
    "User", "UserRole",
]
