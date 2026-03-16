from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_status() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "fake_news_model_available" in payload


def test_verify_endpoint_returns_structured_response() -> None:
    client.delete("/api/v1/history")
    response = client.post(
        "/api/v1/verify",
        json={
            "text": "Congratulations! You have been selected for a Google job. Salary 50 LPA. No interview needed. Just pay Rs 5000 registration fee.",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["fake_news"]["verdict"] == "FAKE"
    assert payload["claim_type"]["label"] in {"job_offer", "financial_scam"}
    assert isinstance(payload["credibility_score"], int)
    assert payload["evidence"]
    assert payload["created_at"]


def test_history_endpoint_contains_recent_result() -> None:
    client.delete("/api/v1/history")
    post_response = client.post(
        "/api/v1/verify",
        json={"text": "Reuters reported that the Federal Reserve raised rates according to official statements."},
    )
    assert post_response.status_code == 200

    history_response = client.get("/api/v1/history?limit=5")
    assert history_response.status_code == 200
    history_items = history_response.json()
    assert len(history_items) >= 1
    assert "id" in history_items[0]
    assert "created_at" in history_items[0]


def test_verify_upload_with_mocked_ocr(monkeypatch) -> None:
    from app.services.ocr_service import OCRService

    def mock_extract_text(self, file_bytes: bytes) -> str:  # noqa: ARG001
        return "Breaking: Send Rs 500 and get Rs 5000 guaranteed"

    monkeypatch.setattr(OCRService, "extract_text", mock_extract_text)
    files = {"file": ("sample.png", b"fake-image-bytes", "image/png")}
    response = client.post("/api/v1/verify/upload", files=files)
    assert response.status_code == 200
    payload = response.json()
    assert payload["fake_news"]["verdict"] in {"FAKE", "REAL", "UNCERTAIN"}
    assert payload["claim_type"]["label"]
    assert payload["filename"] == "sample.png"


def test_upload_rejects_large_file(monkeypatch) -> None:  # noqa: ARG001
    large_content = b"a" * (5 * 1024 * 1024 + 1)
    files = {"file": ("large.png", large_content, "image/png")}
    response = client.post("/api/v1/verify/upload", files=files)
    assert response.status_code == 413
