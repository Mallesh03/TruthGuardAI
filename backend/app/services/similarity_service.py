"""Semantic similarity service using Sentence Transformers.

Compares two pieces of text and returns a similarity score (0.0 to 1.0).
Used by the evidence service to determine if a found article is relevant
to the claim being verified.
"""

import logging

logger = logging.getLogger(__name__)

try:
    from sentence_transformers import SentenceTransformer, util as st_util
except ImportError:
    SentenceTransformer = None
    st_util = None


class SimilarityService:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self._model = None
        self.available = False
        self._load_model(model_name)

    def _load_model(self, model_name: str) -> None:
        if SentenceTransformer is None:
            logger.warning("sentence-transformers not installed — similarity disabled")
            return
        try:
            self._model = SentenceTransformer(model_name)
            self.available = True
            logger.info("Similarity model loaded: %s", model_name)
        except Exception as exc:
            logger.warning("Failed to load similarity model: %s", exc)

    def compute(self, text_a: str, text_b: str) -> float:
        """Return cosine similarity between two texts (0.0 to 1.0)."""
        if self._model is None or st_util is None:
            return 0.5  # neutral fallback
        if not text_a.strip() or not text_b.strip():
            return 0.0
        try:
            embeddings = self._model.encode([text_a[:512], text_b[:512]], convert_to_tensor=True)
            score = float(st_util.cos_sim(embeddings[0], embeddings[1])[0][0])
            return max(0.0, min(1.0, score))
        except Exception as exc:
            logger.warning("Similarity computation failed: %s", exc)
            return 0.5
