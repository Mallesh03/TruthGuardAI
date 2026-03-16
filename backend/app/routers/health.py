import logging

from fastapi import APIRouter

from app.config import settings
from app.dependencies import get_claim_classifier_service, get_fake_news_service, get_ner_service, get_similarity_service
from app.schemas import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    fake_news_service = get_fake_news_service()
    claim_service = get_claim_classifier_service()
    ner_service = get_ner_service()
    similarity_service = get_similarity_service()
    logger.info(
        "Health check: fake_news=%s (%s), claim=%s (%s), ner=%s, similarity=%s, newsapi=%s",
        fake_news_service.model_available, fake_news_service.model_source_name,
        claim_service.model_available, claim_service.model_source_name,
        ner_service.available,
        similarity_service.available,
        bool(settings.newsapi_key),
    )
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        model_fallback_enabled=settings.allow_model_fallback,
        fake_news_model_available=fake_news_service.model_available,
        claim_classifier_available=claim_service.model_available,
        ner_available=ner_service.available,
        similarity_available=similarity_service.available,
        evidence_api_configured=bool(settings.newsapi_key),
    )
