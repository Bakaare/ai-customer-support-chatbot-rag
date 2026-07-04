from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.document import Document
from app.schemas.health import HealthResponse
from app.services.vector_store import VectorStoreService


router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    indexed_documents = db.scalar(select(func.count()).select_from(Document).where(Document.status == "indexed")) or 0
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        vector_documents=VectorStoreService().count(),
        indexed_documents=int(indexed_documents),
    )

