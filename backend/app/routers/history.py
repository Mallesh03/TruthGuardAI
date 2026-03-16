import logging

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_history_service
from app.schemas import HistoryItem
from app.services.history_service import HistoryService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["history"])


@router.get("/history", response_model=list[HistoryItem])
def get_history(
    limit: int = Query(default=50, ge=1, le=200),
    history_service: HistoryService = Depends(get_history_service),
) -> list[HistoryItem]:
    return history_service.list_records(limit=limit)


@router.delete("/history")
def clear_history(
    history_service: HistoryService = Depends(get_history_service),
) -> dict[str, int]:
    deleted = history_service.clear()
    logger.info("History cleared: %d records deleted", deleted)
    return {"deleted": deleted}
