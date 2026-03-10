"""Abstract base class for embedding/similarity adapters."""

from __future__ import annotations

import abc


class EmbeddingAdapter(abc.ABC):
    """
    Interface for semantic similarity computation.

    Implementations:
      - TFIDFAdapter: Bag-of-words TF-IDF similarity (no cost, pure Python)
      - VertexAIAdapter: Google Vertex AI text embeddings (paid, higher quality)
      - OpenAIAdapter: OpenAI embeddings (paid, external dependency)

    All adapters must implement similarity_score() and optionally embed().
    """

    @abc.abstractmethod
    def similarity_score(self, text: str, reference_terms: list[str]) -> float:
        """
        Compute semantic similarity between text and reference terms.

        Args:
            text: The text to score (opportunity description)
            reference_terms: Reference terms/phrases to compare against

        Returns:
            Similarity score between 0.0 and 100.0
        """
        ...  # pragma: no cover

    def embed(self, text: str) -> list[float]:
        """
        Generate a vector embedding for text (optional).

        Not all adapters support this. Default raises NotImplementedError.
        """
        raise NotImplementedError(f"{self.__class__.__name__} does not support embed()")
