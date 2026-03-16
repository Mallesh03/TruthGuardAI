from pathlib import Path

from app.services.claim_classifier_service import ClaimClassifierService


def test_claim_classifier_detects_job_offer_with_fallback() -> None:
    service = ClaimClassifierService(Path("missing"), "missing.json")
    result = service.classify("Government hiring 1000 clerks. Apply now for this job vacancy.")
    assert result.label == "job_offer"
    assert result.model_source == "heuristic-fallback"


def test_claim_classifier_detects_health_claim_with_fallback() -> None:
    service = ClaimClassifierService(Path("missing"), "missing.json")
    result = service.classify("Eating garlic every morning cures diabetes permanently")
    assert result.label == "health_claim"
