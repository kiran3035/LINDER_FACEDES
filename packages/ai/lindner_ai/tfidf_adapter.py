"""
TF-IDF based semantic similarity adapter.

Uses scikit-learn TfidfVectorizer + cosine similarity.
No cloud dependency, no cost, runs entirely in-process.

Limitations vs. proper embeddings:
  - No understanding of synonyms (facade ≠ curtain wall)
  - No semantic context
  - But sufficient for keyword-enriched matching at demo scale

Migration path: swap this for VertexAIAdapter when accuracy matters more.
"""

from __future__ import annotations


from lindner_logging import get_logger
from .base import EmbeddingAdapter

logger = get_logger(__name__)


class TFIDFAdapter(EmbeddingAdapter):
    """
    TF-IDF cosine similarity adapter.

    Computes similarity between an opportunity text and a set
    of reference terms using TF-IDF vectorization.
    """

    def similarity_score(self, text: str, reference_terms: list[str]) -> float:
        """
        Compute TF-IDF cosine similarity between text and reference terms.

        Args:
            text: Opportunity description text
            reference_terms: List of reference keywords/phrases

        Returns:
            Score from 0.0 to 100.0
        """
        if not text or not reference_terms:
            return 0.0

        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity
        except ImportError:
            logger.warning("scikit-learn not installed; returning 0 for semantic score")
            return 0.0

        reference_doc = " ".join(reference_terms)
        corpus = [text, reference_doc]

        try:
            vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                min_df=1,
                stop_words="english",
            )
            tfidf_matrix = vectorizer.fit_transform(corpus)
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity * 100.0)
        except Exception as exc:
            logger.warning("TF-IDF similarity failed", extra={"error": str(exc)})
            return 0.0
