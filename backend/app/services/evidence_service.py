"""Evidence service — searches for real news articles using NewsAPI
and determines stance using semantic similarity.

Falls back to improved heuristic rules when NewsAPI key is not configured.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)

try:
    import requests as http_client
except ImportError:
    http_client = None

from app.schemas import EvidenceItem
from app.services.similarity_service import SimilarityService
from app.services.ner_service import NERService

NEWSAPI_SEARCH_URL = "https://newsapi.org/v2/everything"


class EvidenceService:
    def __init__(
        self,
        api_key: Optional[str] = None,
        similarity_service: Optional[SimilarityService] = None,
        ner_service: Optional[NERService] = None,
    ) -> None:
        self.api_key = api_key or ""
        self.similarity_service = similarity_service
        self.ner_service = ner_service

    # ── Public API ────────────────────────────────────────────
    def search(self, text: str, claim_label: str) -> list[EvidenceItem]:
        """Search for evidence articles. Uses NewsAPI when available, else heuristics."""
        if self.api_key and http_client is not None:
            try:
                items = self._search_newsapi(text, claim_label)
                if items:
                    return items
                logger.info("NewsAPI returned 0 results, using heuristic fallback")
            except Exception as exc:
                logger.warning("NewsAPI search failed: %s — falling back to heuristics", exc)

        return self._heuristic_search(text, claim_label)

    # ── NewsAPI search ────────────────────────────────────────
    def _search_newsapi(self, text: str, claim_label: str) -> list[EvidenceItem]:
        query = self._build_search_query(text)
        logger.info("Searching NewsAPI: q='%s'", query[:80])

        response = http_client.get(
            NEWSAPI_SEARCH_URL,
            params={
                "q": query,
                "language": "en",
                "sortBy": "relevancy",
                "pageSize": 5,
                "apiKey": self.api_key,
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        articles = data.get("articles", [])
        if not articles:
            return []

        items: list[EvidenceItem] = []
        for article in articles[:3]:
            title = article.get("title", "Untitled") or "Untitled"
            source_name = article.get("source", {}).get("name", "Unknown") or "Unknown"
            description = article.get("description", "") or ""

            # Compute similarity between claim and article
            similarity = 0.5
            if self.similarity_service and description:
                similarity = self.similarity_service.compute(text, description)

            stance = self._determine_stance(similarity, claim_label)

            items.append(
                EvidenceItem(
                    title=title[:200],
                    source=source_name,
                    stance=stance,
                    summary=description[:300] if description else f"Related article found from {source_name}.",
                )
            )
            logger.info("Evidence found: '%s' from %s (similarity=%.2f, stance=%s)", title[:60], source_name, similarity, stance)

        return items

    # ── Query building ────────────────────────────────────────
    def _build_search_query(self, text: str) -> str:
        """Build search query using NER entities or fallback text extraction."""
        if self.ner_service:
            query = self.ner_service.extract_search_query(text)
            if query and len(query) > 5:
                return query
        # Fallback: use first meaningful words
        words = text.split()[:12]
        return " ".join(words)

    # ── Stance determination ──────────────────────────────────
    def _determine_stance(self, similarity: float, claim_label: str) -> str:
        """Determine if evidence supports, contradicts, or is neutral."""
        # High-risk categories get stricter thresholds
        if claim_label in {"financial_scam", "job_offer"}:
            if similarity > 0.6:
                return "contradicts"  # Real news covering scam → contradicts the scam
            return "contradicts"

        if similarity >= 0.7:
            return "supports"
        elif similarity >= 0.4:
            return "neutral"
        else:
            return "neutral"

    # ── Heuristic fallback (improved) ─────────────────────────
    def _heuristic_search(self, text: str, claim_label: str) -> list[EvidenceItem]:
        """Improved heuristic evidence when NewsAPI is unavailable."""
        lowered = text.lower()
        items: list[EvidenceItem] = []

        # Source recognition patterns
        trusted_sources = {
            "reuters": "Reuters News Agency",
            "associated press": "Associated Press",
            "bbc": "BBC News",
            "pti": "Press Trust of India",
            "afp": "Agence France-Presse",
        }
        for keyword, source in trusted_sources.items():
            if keyword in lowered:
                items.append(
                    EvidenceItem(
                        title="Recognized trusted source reference",
                        source=source,
                        stance="supports",
                        summary=f"The text references {source}, a recognized and trusted reporting agency.",
                    )
                )
                break

        # Official source patterns
        official_keywords = {"ministry", "supreme court", "sec filing", "official statement", "government of", "rbi", "sebi"}
        if any(kw in lowered for kw in official_keywords):
            items.append(
                EvidenceItem(
                    title="Official/governmental source reference detected",
                    source="Institutional source analysis",
                    stance="supports",
                    summary="The text references official or governmental sources, adding credibility.",
                )
            )

        # Scam/fraud patterns
        scam_phrases = ["pay rs", "send rs", "guaranteed returns", "no interview needed", "click here to claim",
                        "forward this", "selected for.*job", "earn.*per day", "registration fee",
                        "free.*smartphone", "free.*laptop", "double your money"]
        scam_hits = sum(1 for phrase in scam_phrases if phrase in lowered)
        if claim_label in {"financial_scam", "job_offer"} and scam_hits >= 1:
            items.append(
                EvidenceItem(
                    title="High-risk scam pattern detected",
                    source="Internal fraud detection rules",
                    stance="contradicts",
                    summary=f"Found {scam_hits} common fraud/scam phrase(s) in the text. These are typical of viral fraudulent posts.",
                )
            )

        # Health claim warning
        if claim_label == "health_claim":
            items.append(
                EvidenceItem(
                    title="Health claim requires medical verification",
                    source="Health verification guidance",
                    stance="neutral",
                    summary="Medical claims should be verified against WHO, CDC, or official health bodies before trusting them.",
                )
            )

        # Sensational language check
        sensational_words = ["shocking", "unbelievable", "you won't believe", "secret", "hidden truth",
                            "big pharma", "they don't want you to know", "banned", "miracle"]
        sensational_hits = sum(1 for w in sensational_words if w in lowered)
        if sensational_hits >= 2:
            items.append(
                EvidenceItem(
                    title="Sensationalist language detected",
                    source="Language pattern analysis",
                    stance="contradicts",
                    summary="The text uses multiple sensationalist phrases commonly associated with misinformation.",
                )
            )

        if not items:
            items.append(
                EvidenceItem(
                    title="No matching evidence patterns found",
                    source="Heuristic analysis",
                    stance="neutral",
                    summary="Connect a NewsAPI key for real-time article evidence search.",
                )
            )

        return items
