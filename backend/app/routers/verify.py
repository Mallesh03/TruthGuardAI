import asyncio
import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.dependencies import get_history_service, get_verification_service
from app.schemas import UploadVerificationResponse, VerificationRequest, VerificationResponse
from app.services.history_service import HistoryService
from app.services.verification_service import VerificationService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["verification"])
MAX_UPLOAD_SIZE = 5 * 1024 * 1024


@router.post("/verify", response_model=VerificationResponse)
async def verify_text(
    payload: VerificationRequest,
    verification_service: VerificationService = Depends(get_verification_service),
    history_service: HistoryService = Depends(get_history_service),
) -> VerificationResponse:
    logger.info("Verify text request: %d chars", len(payload.text))
    result = await asyncio.to_thread(verification_service.verify_text, payload.text)
    created_at = history_service.add_record(result)
    result.created_at = created_at
    logger.info("Verification complete: verdict=%s, score=%d", result.fake_news.verdict, result.credibility_score)
    return result


@router.post("/verify/upload", response_model=UploadVerificationResponse)
async def verify_upload(
    file: UploadFile = File(...),
    verification_service: VerificationService = Depends(get_verification_service),
    history_service: HistoryService = Depends(get_history_service),
) -> UploadVerificationResponse:
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(file_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds 5MB limit")
    filename = file.filename or "uploaded-file"
    logger.info("Verify upload request: file=%s, size=%d bytes", filename, len(file_bytes))
    result = await asyncio.to_thread(verification_service.verify_image, file_bytes, filename)
    created_at = history_service.add_record(result)
    result.created_at = created_at
    logger.info("Upload verification complete: verdict=%s, score=%d", result.fake_news.verdict, result.credibility_score)
    return UploadVerificationResponse(filename=file.filename, **result.model_dump())
