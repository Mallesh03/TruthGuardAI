import json
import logging
from pathlib import Path

from app.schemas import ClaimClassificationResult

logger = logging.getLogger(__name__)

try:
    from transformers import pipeline
except ImportError:  # pragma: no cover
    pipeline = None

try:
    import requests as http_client
except ImportError:
    http_client = None

DEFAULT_LABELS = [
    "job opportunity or recruitment offer",
    "financial scam or fraud or money scheme",
    "health or medical claim",
    "political or breaking news",
    "government scheme or policy announcement",
]

DEFAULT_LABEL_MAP = {
    "job opportunity or recruitment offer": "job_offer",
    "financial scam or fraud or money scheme": "financial_scam",
    "health or medical claim": "health_claim",
    "political or breaking news": "news",
    "government scheme or policy announcement": "govt_scheme",
}

HF_ZERO_SHOT_URL = "https://api-inference.huggingface.co/models/facebook/bart-large-mnli"


class ClaimClassifierService:
    def __init__(self, model_path: Path, config_name: str, allow_fallback: bool = True, hf_token: str = "") -> None:
        self.model_path = Path(model_path)
        self.config_name = config_name
        self.allow_fallback = allow_fallback
        self.hf_token = hf_token
        self._pipeline = None
        self.model_available = False
        self.model_source_name = "none"
        self.candidate_labels = DEFAULT_LABELS.copy()
        self.label_map = DEFAULT_LABEL_MAP.copy()
        self._load_config()
        self._load_pipeline()

    def _load_config(self) -> None:
        config_path = self.model_path / self.config_name
        if not config_path.exists():
            return
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.candidate_labels = config.get("candidate_labels", self.candidate_labels)
        self.label_map = config.get("label_map", self.label_map)

    def _load_pipeline(self) -> None:
        # Try local model first
        if pipeline is not None and self.model_path.exists():
            try:
                self._pipeline = pipeline(
                    "zero-shot-classification",
                    model=str(self.model_path),
                    tokenizer=str(self.model_path),
                )
                self.model_available = True
                self.model_source_name = "bart-mnli-local"
                logger.info("Claim classifier loaded from %s", self.model_path)
                return
            except Exception as exc:
                logger.warning("Failed to load local claim classifier: %s", exc)

        # HF Inference API fallback
        if http_client is not None:
            self.model_available = True
            self.model_source_name = "bart-mnli-hf-api"
            logger.info("Claim classifier using HuggingFace Inference API")
            return

        logger.info("Claim classifier in heuristic-fallback mode")

    def classify(self, text: str) -> ClaimClassificationResult:
        # 1. Local model
        if self._pipeline is not None:
            return self._classify_local(text)

        # 2. HF Inference API
        if http_client is not None and self.model_source_name == "bart-mnli-hf-api":
            try:
                return self._classify_hf_api(text)
            except Exception as exc:
                logger.warning("HF API classification failed: %s — falling back to heuristic", exc)

        # 3. Heuristic
        if not self.allow_fallback:
            raise RuntimeError("Claim classifier is unavailable and fallback is disabled")
        return self._heuristic_classify(text)

    def _classify_local(self, text: str) -> ClaimClassificationResult:
        result = self._pipeline(text, self.candidate_labels)
        label = result["labels"][0]
        return ClaimClassificationResult(
            label=self.label_map.get(label, label),
            confidence=float(result["scores"][0]),
            model_source="bart-mnli-local",
        )

    def _classify_hf_api(self, text: str) -> ClaimClassificationResult:
        headers = {"Content-Type": "application/json"}
        if self.hf_token:
            headers["Authorization"] = f"Bearer {self.hf_token}"

        response = http_client.post(
            HF_ZERO_SHOT_URL,
            headers=headers,
            json={
                "inputs": text[:512],
                "parameters": {"candidate_labels": self.candidate_labels},
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

        label = data["labels"][0]
        confidence = float(data["scores"][0])

        logger.info("HF API classification: %s (%.1f%%)", label, confidence * 100)
        return ClaimClassificationResult(
            label=self.label_map.get(label, label),
            confidence=confidence,
            model_source="bart-mnli-hf-api",
        )

    def _heuristic_classify(self, text: str) -> ClaimClassificationResult:
        lowered = text.lower()
        keyword_groups = {
            "job_offer": ["job", "hiring", "recruitment", "salary", "apply now", "vacancy"],
            "financial_scam": ["guaranteed returns", "invest", "send rs", "pay rs", "win cash", "double your money"],
            "health_claim": ["cures", "vaccine", "medical", "diabetes", "cancer", "health"],
            "govt_scheme": ["government", "pm", "rbi", "scheme", "policy", "laptop scheme"],
            "news": ["breaking", "reported", "earthquake", "announced", "confirmed", "news"],
        }
        scores = {label: 0 for label in keyword_groups}
        for label, keywords in keyword_groups.items():
            scores[label] = sum(keyword in lowered for keyword in keywords)
        best_label = max(scores, key=scores.get)
        confidence = 0.45 if scores[best_label] == 0 else min(0.55 + scores[best_label] * 0.1, 0.95)
        return ClaimClassificationResult(label=best_label, confidence=confidence, model_source="heuristic-fallback")
