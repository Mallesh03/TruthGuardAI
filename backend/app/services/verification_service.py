import logging

from fastapi import HTTPException

from app.schemas import Entity, VerificationResponse
from app.services.claim_classifier_service import ClaimClassifierService
from app.services.evidence_service import EvidenceService
from app.services.fake_news_service import FakeNewsService
from app.services.ner_service import NERService
from app.services.nlp_service import NLPService
from app.services.ocr_service import OCRService
from app.services.scoring_service import ScoringService

logger = logging.getLogger(__name__)


class VerificationService:
    def __init__(
        self,
        ocr_service: OCRService,
        nlp_service: NLPService,
        fake_news_service: FakeNewsService,
        claim_classifier_service: ClaimClassifierService,
        evidence_service: EvidenceService,
        scoring_service: ScoringService,
        ner_service: NERService | None = None,
    ) -> None:
        self.ocr_service = ocr_service
        self.nlp_service = nlp_service
        self.fake_news_service = fake_news_service
        self.claim_classifier_service = claim_classifier_service
        self.evidence_service = evidence_service
        self.scoring_service = scoring_service
        self.ner_service = ner_service

    def verify_text(self, raw_text: str) -> VerificationResponse:
        cleaned_text = self.nlp_service.clean(raw_text)
        language = self.nlp_service.detect_language(cleaned_text)

        # NER entity extraction
        entities_raw = []
        if self.ner_service:
            entities_raw = self.ner_service.extract_entities(cleaned_text)
        entities = [Entity(text=e["text"], label=e["label"]) for e in entities_raw]

        fake_news = self.fake_news_service.predict(cleaned_text)
        claim_type = self.claim_classifier_service.classify(cleaned_text)
        evidence = self.evidence_service.search(cleaned_text, claim_type.label)
        score, explanation = self.scoring_service.score(fake_news, claim_type, evidence)

        logger.info(
            "Pipeline complete: lang=%s verdict=%s claim=%s score=%d entities=%d evidence=%d",
            language,
            fake_news.verdict,
            claim_type.label,
            score,
            len(entities),
            len(evidence),
        )
        return VerificationResponse(
            extracted_text=raw_text.strip(),
            cleaned_text=cleaned_text,
            language=language,
            fake_news=fake_news,
            claim_type=claim_type,
            evidence=evidence,
            entities=entities,
            credibility_score=score,
            explanation=explanation,
        )

    def verify_image(self, file_bytes: bytes, filename: str) -> VerificationResponse:
        try:
            extracted_text = self.ocr_service.extract_text(file_bytes)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"OCR failed for {filename}: {exc}") from exc
        return self.verify_text(extracted_text)
