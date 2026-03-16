from app.schemas import ClaimClassificationResult, EvidenceItem, FakeNewsResult
from app.services.scoring_service import ScoringService


def test_score_penalizes_fake_financial_scam() -> None:
    service = ScoringService()
    score, explanation = service.score(
        FakeNewsResult(verdict="FAKE", confidence=0.91, model_source="test"),
        ClaimClassificationResult(label="financial_scam", confidence=0.88, model_source="test"),
        [
            EvidenceItem(
                title="Scam pattern",
                source="Rules",
                stance="contradicts",
                summary="Fraud-like phrases detected",
            )
        ],
    )
    assert score < 30
    assert "financial scam" in explanation


def test_score_rewards_real_supported_news() -> None:
    service = ScoringService()
    score, _ = service.score(
        FakeNewsResult(verdict="REAL", confidence=0.90, model_source="test"),
        ClaimClassificationResult(label="news", confidence=0.80, model_source="test"),
        [
            EvidenceItem(
                title="Trusted source",
                source="Internal",
                stance="supports",
                summary="Recognized source found",
            )
        ],
    )
    assert score > 80
