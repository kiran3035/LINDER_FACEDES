"""Lindner Bid Intelligence - AI/embedding adapters."""

from .base import EmbeddingAdapter
from .demo_brief_agent import OpportunityBrief, build_fallback_brief, generate_opportunity_brief
from .tfidf_adapter import TFIDFAdapter
from .vertex_adapter import VertexAIAdapter

__all__ = [
    "EmbeddingAdapter",
    "OpportunityBrief",
    "TFIDFAdapter",
    "VertexAIAdapter",
    "build_fallback_brief",
    "generate_opportunity_brief",
]


def get_adapter(enable_ai: bool = False, project_id: str = "") -> "EmbeddingAdapter | None":
    """
    Return the appropriate embedding adapter based on configuration.

    Args:
        enable_ai: Whether AI enrichment is enabled
        project_id: GCP project ID (needed for Vertex AI)

    Returns:
        An EmbeddingAdapter instance, or None if disabled
    """
    if not enable_ai:
        return None

    # Default to TF-IDF (no cost, no cloud dependency)
    return TFIDFAdapter()
