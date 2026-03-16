"""Centralized dependency provider for all services.

Every router imports service getters from this single module so that
heavyweight objects (AI models, DB connections) are created exactly once.
"""

from functools import lru_cache

from app.config import settings
from app.services.claim_classifier_service import ClaimClassifierService
from app.services.evidence_service import EvidenceService
from app.services.fake_news_service import FakeNewsService
from app.services.history_service import HistoryService
from app.services.ner_service import NERService
from app.services.nlp_service import NLPService
from app.services.ocr_service import OCRService
from app.services.scoring_service import ScoringService
from app.services.similarity_service import SimilarityService
from app.services.verification_service import VerificationService


@lru_cache
def get_fake_news_service() -> FakeNewsService:
    return FakeNewsService(
        settings.fake_news_model_path,
        settings.allow_model_fallback,
        hf_token=settings.hf_token,
    )


@lru_cache
def get_claim_classifier_service() -> ClaimClassifierService:
    return ClaimClassifierService(
        settings.claim_classifier_model_path,
        settings.claim_classifier_config_name,
        settings.allow_model_fallback,
        hf_token=settings.hf_token,
    )


@lru_cache
def get_ner_service() -> NERService:
    return NERService()


@lru_cache
def get_similarity_service() -> SimilarityService:
    return SimilarityService(model_name=settings.similarity_model)


@lru_cache
def get_history_service() -> HistoryService:
    return HistoryService(settings.history_db_path)


@lru_cache
def get_evidence_service() -> EvidenceService:
    return EvidenceService(
        api_key=settings.newsapi_key,
        similarity_service=get_similarity_service(),
        ner_service=get_ner_service(),
    )


@lru_cache
def get_verification_service() -> VerificationService:
    return VerificationService(
        ocr_service=OCRService(),
        nlp_service=NLPService(),
        fake_news_service=get_fake_news_service(),
        claim_classifier_service=get_claim_classifier_service(),
        evidence_service=get_evidence_service(),
        scoring_service=ScoringService(),
        ner_service=get_ner_service(),
    )
