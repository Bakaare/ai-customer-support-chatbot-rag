import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.faq import FAQResponse
from app.services.faq_service import FAQService
from app.services.openai_service import AIServiceError


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/faq", tags=["FAQ"])


@router.get("", response_model=FAQResponse)
def faq(topic: str | None = Query(default=None, max_length=200), db: Session = Depends(get_db)) -> FAQResponse:
    try:
        return FAQService(db).generate(topic)
    except AIServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("FAQ generation failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="FAQ generation failed") from exc

