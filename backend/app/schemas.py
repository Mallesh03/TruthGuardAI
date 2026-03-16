from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class Entity(BaseModel):
    text: str
    label: str


class EvidenceItem(BaseModel):
    title: str
    source: str
    stance: str
    summary: str


class FakeNewsResult(BaseModel):
    verdict: str  # "FAKE", "REAL", or "UNCERTAIN"
    confidence: float = Field(ge=0.0, le=1.0)
    model_source: str


class ClaimClassificationResult(BaseModel):
    label: str
    confidence: float = Field(ge=0.0, le=1.0)
    model_source: str


class VerificationRequest(BaseModel):
    text: str = Field(min_length=10, max_length=5000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text cannot be empty")
        return value


class VerificationResponse(BaseModel):
    extracted_text: str
    cleaned_text: str
    language: str
    fake_news: FakeNewsResult
    claim_type: ClaimClassificationResult
    evidence: List[EvidenceItem]
    entities: List[Entity] = []
    credibility_score: int = Field(ge=0, le=100)
    explanation: str
    created_at: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    app_name: str
    model_fallback_enabled: bool
    fake_news_model_available: bool
    claim_classifier_available: bool
    ner_available: bool = False
    similarity_available: bool = False
    evidence_api_configured: bool = False


class UploadVerificationResponse(VerificationResponse):
    filename: Optional[str] = None


class HistoryItem(VerificationResponse):
    id: int
