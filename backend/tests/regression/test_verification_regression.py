from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_regression_fake_job_scam_stays_low_credibility() -> None:
    client.delete("/api/v1/history")
    response = client.post(
        "/api/v1/verify",
        json={
            "text": "Congratulations! You have been selected for a Google job. Salary 50 LPA. No interview needed. Just pay Rs 5000 registration fee.",
        },
    )
    payload = response.json()
    assert response.status_code == 200
    assert payload["fake_news"]["verdict"] == "FAKE"
    assert payload["credibility_score"] <= 35
    assert "roberta" in payload["fake_news"]["model_source"] or "heuristic" in payload["fake_news"]["model_source"]
    assert "bart" in payload["claim_type"]["model_source"] or "heuristic" in payload["claim_type"]["model_source"]


def test_regression_reuters_report_stays_high_credibility() -> None:
    client.delete("/api/v1/history")
    response = client.post(
        "/api/v1/verify",
        json={
            "text": "Reuters reported that the Federal Reserve raised interest rates by 0.25% on Wednesday, according to official statements.",
        },
    )
    payload = response.json()
    assert response.status_code == 200
    assert payload["fake_news"]["verdict"] == "REAL"
    assert payload["credibility_score"] >= 75
    assert "roberta" in payload["fake_news"]["model_source"] or "heuristic" in payload["fake_news"]["model_source"]
    assert "bart" in payload["claim_type"]["model_source"] or "heuristic" in payload["claim_type"]["model_source"]