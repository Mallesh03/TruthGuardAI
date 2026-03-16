"""Hybrid fake news classification service.

Combines the RoBERTa model output with heuristic pattern analysis to produce
accurate verdicts. The model alone has a known bias: it was trained on formal
news articles and predicts TRUE (99%+) for virtually all short social media
posts except obvious "pay money" scams.

Solution: Run BOTH the model and heuristic rules, then merge the signals.
"""

import logging
import re
from pathlib import Path

from app.schemas import FakeNewsResult

logger = logging.getLogger(__name__)

try:
    from transformers import pipeline as hf_pipeline
except ImportError:  # pragma: no cover
    hf_pipeline = None

try:
    import requests as http_client
except ImportError:
    http_client = None

UNCERTAIN_THRESHOLD = 0.60
HF_API_URL = "https://api-inference.huggingface.co/models/hamzab/roberta-fake-news-classification"


# ── Heuristic pattern sets ─────────────────────────────────────
STRONG_FAKE_PATTERNS = [
    r"forward\s+(this|to)\b",
    r"guaranteed\s+returns?",
    r"(pay|send)\s+rs\b",
    r"click\s+here",
    r"selected\s+for\s+a?\s*\w+\s+job",
    r"no\s+interview\s+needed",
    r"earn\s+rs\b",
    r"free\s+(laptop|smartphone|iphone|mobile)",
    r"(double|triple)\s+your\s+money",
    r"registration\s+fee",
    r"whatsapp\s+(forward|share)",
    r"(share|forward)\s+(this|now|immediately|before)",
    r"re-?charge\s+(free|of\s+rs)",
    r"viral\s+(report|message|video|post)\s+(claim|say|state)",
    r"planning\s+to\s+delete\s+(all|inactive|your)",
    r"(act|hurry|do\s+it)\s+(now|fast|before|quickly)",
]

MISINFORMATION_PATTERNS = [
    r"\b(cure[sd]?|heal[sd]?|treat[sd]?)\s+(diabetes|cancer|covid|aids|hiv)\b",
    r"\bcan\s+cure\s+\w+\b",
    r"\bcure[sd]?\s+\w+\s+(cancer|diabetes|covid|aids)\b",
    r"\bsecretly\s+(installed|confirmed|planned|added|revealed)\b",
    r"\bhidden\s+(by|from|truth|research)\b",
    r"\b(big\s+)?pharma\s+(doesn.t|won.t|hiding|coverup|cover.up)\b",
    r"\b5g\b.{0,20}\b(cause|cancer|radiation|dangerous|kill)\b",
    r"\bchip[s]?\s+(inside|implant|track|installed)\b",
    r"\bchemtrail|chem\s+trail\b",
    r"\b(microchip|nano.?chip)\b",
    r"\b(miracle|magic)\s+(cure|pill|remedy|herb)\b",
    r"\bgov(ernment)?\s+doesn.t\s+want\s+you\s+to\s+know\b",
    r"\bthey\s+don.t\s+want\s+you\s+to\b",
    r"\bsecret(ly)?\s+(spray|sprayed|spraying)\b",
    r"\bwon.t\s+believe\b",
    r"\bshocking\s+truth\b",
    r"\bbanned\s+(by|in)\b.*\b(country|countries|govt|government)\b",
    r"\bofficially\s+declared\b.{0,40}\b(cancer|cause|dangerous|banned|cure)\b",
    r"\baccording\s+to\s+hidden\b",
    r"\bsecret\s+research\b",
    r"\b(proven|confirmed)\s+to\s+(cause|cure|kill|heal)\b",
]

CREDIBILITY_BOOSTERS = [
    r"\breuters\b",
    r"\bassociated\s+press\b",
    r"\baccording\s+to\b.{0,30}\b(official|study|research|report|ministry)\b",
    r"\bsec\s+filing\b",
    r"\bofficial\s+statement\b",
    r"\bsupreme\s+court\b",
    r"\b(published|reported)\s+(in|by)\s+(the\s+)?(journal|nature|lancet|bmj)\b",
    r"\bpress\s+trust\s+of\s+india\b|\b(pti|afp)\b",
]


class FakeNewsService:
    def __init__(self, model_path: Path, allow_fallback: bool = True, hf_token: str = "") -> None:
        self.model_path = Path(model_path)
        self.allow_fallback = allow_fallback
        self.hf_token = hf_token
        self._pipeline = None
        self.model_available = False
        self.model_source_name = "none"
        self._load_pipeline()

    def _load_pipeline(self) -> None:
        if hf_pipeline is not None and self.model_path.exists():
            try:
                self._pipeline = hf_pipeline(
                    "text-classification",
                    model=str(self.model_path),
                    tokenizer=str(self.model_path),
                )
                self.model_available = True
                self.model_source_name = "roberta-local"
                logger.info("Fake news model loaded from %s", self.model_path)
                return
            except Exception as exc:
                logger.warning("Failed to load local fake news model: %s", exc)

        if http_client is not None:
            self.model_available = True
            self.model_source_name = "roberta-hf-api"
            logger.info("Fake news service using HuggingFace Inference API")
            return

        logger.info("Fake news service in heuristic-only mode")

    # ── Public API ──────────────────────────────────────────
    def predict(self, text: str) -> FakeNewsResult:
        # Step 1: Get model prediction (if available)
        model_verdict, model_confidence, model_source = self._get_model_prediction(text)

        # Step 2: Get heuristic signals
        heuristic_verdict, heuristic_confidence, heuristic_reason = self._analyze_heuristic(text)

        # Step 3: Merge signals with hybrid logic
        final_verdict, final_confidence = self._merge_signals(
            model_verdict, model_confidence,
            heuristic_verdict, heuristic_confidence,
        )

        source = model_source if model_source != "none" else "heuristic-only"
        if heuristic_verdict and heuristic_verdict != model_verdict:
            source = f"{model_source}+heuristic"

        logger.info(
            "Hybrid prediction: model=%s(%.1f%%) heuristic=%s(%.1f%%) → final=%s(%.1f%%) [%s]",
            model_verdict or "n/a", (model_confidence or 0) * 100,
            heuristic_verdict or "n/a", heuristic_confidence * 100,
            final_verdict, final_confidence * 100,
            heuristic_reason,
        )

        return FakeNewsResult(
            verdict=final_verdict,
            confidence=final_confidence,
            model_source=source,
        )

    # ── Model predictions ───────────────────────────────────
    def _get_model_prediction(self, text: str) -> tuple:
        """Returns (verdict, confidence, source) from model."""
        if self._pipeline is not None:
            return self._predict_local(text)
        if http_client is not None and self.model_source_name == "roberta-hf-api":
            try:
                return self._predict_hf_api(text)
            except Exception as exc:
                logger.warning("HF API failed: %s", exc)
        return None, None, "none"

    def _predict_local(self, text: str) -> tuple:
        result = self._pipeline(text, truncation=True, max_length=512)[0]
        label = result["label"].upper()
        confidence = float(result["score"])
        verdict = "FAKE" if label in ("FAKE", "LABEL_0", "0") else "REAL"
        return verdict, confidence, "roberta-local"

    def _predict_hf_api(self, text: str) -> tuple:
        headers = {"Content-Type": "application/json"}
        if self.hf_token:
            headers["Authorization"] = f"Bearer {self.hf_token}"
        response = http_client.post(
            HF_API_URL,
            headers=headers,
            json={"inputs": text[:512]},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        results = data[0] if isinstance(data[0], list) else data
        top = max(results, key=lambda x: x["score"])
        label = top["label"].upper()
        confidence = float(top["score"])
        verdict = "FAKE" if label in ("FAKE", "LABEL_0", "0") else "REAL"
        return verdict, confidence, "roberta-hf-api"

    # ── Heuristic analysis ──────────────────────────────────
    def _analyze_heuristic(self, text: str) -> tuple:
        """Returns (verdict, confidence, reason_string)."""
        lowered = text.lower()
        reasons = []

        # Check strong fake/scam patterns
        scam_hits = 0
        for pattern in STRONG_FAKE_PATTERNS:
            if re.search(pattern, lowered):
                scam_hits += 1
        if scam_hits > 0:
            reasons.append(f"{scam_hits} scam pattern(s)")

        # Check misinformation patterns
        misinfo_hits = 0
        for pattern in MISINFORMATION_PATTERNS:
            if re.search(pattern, lowered):
                misinfo_hits += 1
        if misinfo_hits > 0:
            reasons.append(f"{misinfo_hits} misinfo pattern(s)")

        # Check credibility boosters
        cred_hits = 0
        for pattern in CREDIBILITY_BOOSTERS:
            if re.search(pattern, lowered):
                cred_hits += 1
        if cred_hits > 0:
            reasons.append(f"{cred_hits} credibility booster(s)")

        total_fake_signals = scam_hits + misinfo_hits
        total_real_signals = cred_hits

        if total_fake_signals == 0 and total_real_signals == 0:
            return None, 0.5, "no patterns"

        if total_fake_signals > total_real_signals:
            confidence = min(0.60 + total_fake_signals * 0.10, 0.97)
            return "FAKE", confidence, "; ".join(reasons)
        elif total_real_signals > total_fake_signals:
            confidence = min(0.60 + total_real_signals * 0.12, 0.97)
            return "REAL", confidence, "; ".join(reasons)
        else:
            return "UNCERTAIN", 0.55, "; ".join(reasons)

    # ── Signal merging ──────────────────────────────────────
    def _merge_signals(
        self,
        model_verdict: str | None, model_conf: float | None,
        heur_verdict: str | None, heur_conf: float,
    ) -> tuple:
        """Combine model and heuristic into final verdict + confidence.

        Key insight: The RoBERTa model is biased toward TRUE for short
        social media text. So when heuristics detect clear red flags,
        the heuristic should override the model even if the model says TRUE
        with 99% confidence.
        """
        # Case 1: No model available → use heuristic only
        if model_verdict is None:
            if heur_verdict:
                return heur_verdict, heur_conf
            return "UNCERTAIN", 0.50

        # Case 2: No heuristic signals → trust model (but apply threshold)
        if heur_verdict is None:
            if model_conf < UNCERTAIN_THRESHOLD:
                return "UNCERTAIN", model_conf
            return model_verdict, model_conf

        # Case 3: Both agree → high confidence
        if model_verdict == heur_verdict:
            merged_conf = min((model_conf + heur_conf) / 2 + 0.10, 0.99)
            return model_verdict, merged_conf

        # Case 4: They disagree → heuristic signals are more reliable
        # for social media misinformation (model has known bias)
        if heur_verdict == "FAKE" and heur_conf >= 0.65:
            # Strong heuristic fake signal overrides model
            # Reduce confidence slightly since model disagrees
            override_conf = max(heur_conf - 0.05, 0.60)
            return "FAKE", override_conf

        if heur_verdict == "REAL" and model_verdict == "FAKE" and model_conf >= 0.90:
            # Model strongly says FAKE but heuristic says REAL
            # Trust the model here — it catches scam patterns well
            return "FAKE", model_conf

        # Case 5: Mild disagreement → UNCERTAIN
        return "UNCERTAIN", 0.55
