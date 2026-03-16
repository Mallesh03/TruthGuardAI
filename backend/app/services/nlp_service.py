import re
import logging

logger = logging.getLogger(__name__)

try:
    from langdetect import detect
except ImportError:  # pragma: no cover
    detect = None

# Characters and patterns to strip during sanitization
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


class NLPService:
    whitespace_pattern = re.compile(r"\s+")
    url_pattern = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)

    def normalize_text(self, text: str) -> str:
        text = text.replace("\n", " ")
        text = self.url_pattern.sub(" ", text)
        text = self.whitespace_pattern.sub(" ", text)
        return text.strip()

    def sanitize_text(self, text: str) -> str:
        """Remove control characters and limit length for safe model input."""
        text = _CONTROL_CHARS.sub("", text)
        # Cap at 5000 chars to prevent resource abuse (model truncates at 512 tokens anyway)
        if len(text) > 5000:
            text = text[:5000]
        return text.strip()

    def clean(self, text: str) -> str:
        """Full pipeline: sanitize then normalize."""
        return self.normalize_text(self.sanitize_text(text))

    def detect_language(self, text: str) -> str:
        if not text:
            return "unknown"
        if detect is None:
            return "en"
        try:
            return detect(text)
        except Exception:  # pragma: no cover
            return "unknown"
