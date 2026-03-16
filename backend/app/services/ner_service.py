"""Named Entity Recognition service using spaCy.

Extracts entities (people, orgs, locations, dates) from text
and builds optimized search queries for the evidence service.
"""

import logging

logger = logging.getLogger(__name__)

try:
    import spacy
except ImportError:
    spacy = None


class NERService:
    def __init__(self) -> None:
        self._nlp = None
        self.available = False
        self._load_model()

    def _load_model(self) -> None:
        if spacy is None:
            logger.warning("spaCy not installed — NER disabled")
            return
        try:
            self._nlp = spacy.load("en_core_web_sm")
            self.available = True
            logger.info("spaCy NER model loaded (en_core_web_sm)")
        except OSError:
            logger.warning("spaCy model 'en_core_web_sm' not found — NER disabled. Run: python -m spacy download en_core_web_sm")

    def extract_entities(self, text: str) -> list[dict]:
        """Return a list of {text, label} dicts for all named entities."""
        if self._nlp is None:
            return []
        doc = self._nlp(text[:5000])
        seen = set()
        entities = []
        for ent in doc.ents:
            key = (ent.text.lower(), ent.label_)
            if key not in seen:
                seen.add(key)
                entities.append({"text": ent.text, "label": ent.label_})
        return entities

    def extract_search_query(self, text: str) -> str:
        """Build an optimized search query from the most important entities."""
        if self._nlp is None:
            # Fallback: first 120 chars
            return text[:120].strip()

        doc = self._nlp(text[:5000])

        # Prioritize meaningful entity types
        priority_labels = {"PERSON", "ORG", "GPE", "EVENT", "PRODUCT", "NORP", "FAC", "LOC"}
        entities = [ent.text for ent in doc.ents if ent.label_ in priority_labels]

        if entities:
            # Deduplicate preserving order
            seen = set()
            unique = []
            for e in entities:
                if e.lower() not in seen:
                    seen.add(e.lower())
                    unique.append(e)
            return " ".join(unique[:5])

        # Fallback to noun chunks
        chunks = [chunk.text for chunk in doc.noun_chunks]
        if chunks:
            return " ".join(chunks[:5])

        return text[:120].strip()
