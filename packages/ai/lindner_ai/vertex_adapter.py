"""
Vertex AI embedding adapter.

Requires:
  - ENABLE_AI_ENRICHMENT=true
  - Google Cloud Vertex AI API enabled
  - Billing enabled (embeddings cost ~$0.025 per 1000 chars)

Migration from TFIDFAdapter:
  Set ENABLE_AI_ENRICHMENT=true and swap in factory:
    return VertexAIAdapter(project_id=settings.gcp_project_id, location="us-central1")
"""

from __future__ import annotations

from lindner_logging import get_logger
from .base import EmbeddingAdapter

logger = get_logger(__name__)

VERTEX_MODEL = "textembedding-gecko@003"


class VertexAIAdapter(EmbeddingAdapter):
    """
    Google Vertex AI text embedding adapter.

    Cost: ~$0.025 per 1000 characters (~$2.50 per 100K chars)
    Quality: Significantly better than TF-IDF for semantic matching
    """

    def __init__(self, project_id: str, location: str = "us-central1") -> None:
        self._project_id = project_id
        self._location = location
        self._model = None
        logger.info(
            "VertexAI adapter initialized",
            extra={"project": project_id, "location": location}
        )

    def _get_model(self):
        """Lazy-initialize the Vertex AI model."""
        if self._model is None:
            try:
                from vertexai.language_models import TextEmbeddingModel
                import vertexai
                vertexai.init(project=self._project_id, location=self._location)
                self._model = TextEmbeddingModel.from_pretrained(VERTEX_MODEL)
            except ImportError:
                raise RuntimeError(
                    "google-cloud-aiplatform not installed. "
                    "pip install 'lindner-ai[vertex]'"
                )
        return self._model

    def similarity_score(self, text: str, reference_terms: list[str]) -> float:
        """
        Compute semantic similarity using Vertex AI embeddings.

        Embeds the text and the joined reference terms, then computes
        cosine similarity.
        """
        if not text or not reference_terms:
            return 0.0

        try:
            import numpy as np

            reference_doc = " ".join(reference_terms[:20])  # Cap context
            model = self._get_model()

            embeddings = model.get_embeddings([text[:1000], reference_doc[:1000]])
            vec_text = np.array(embeddings[0].values)
            vec_ref = np.array(embeddings[1].values)

            # Cosine similarity
            dot = np.dot(vec_text, vec_ref)
            norm = np.linalg.norm(vec_text) * np.linalg.norm(vec_ref)
            similarity = float(dot / norm) if norm > 0 else 0.0

            return max(0.0, min(100.0, similarity * 100.0))

        except Exception as exc:
            logger.error("Vertex AI embedding failed", extra={"error": str(exc)})
            return 0.0

    def embed(self, text: str) -> list[float]:
        """Generate a vector embedding for text."""
        try:
            model = self._get_model()
            embeddings = model.get_embeddings([text[:1000]])
            return embeddings[0].values
        except Exception as exc:
            logger.error("Vertex AI embed failed", extra={"error": str(exc)})
            return []
