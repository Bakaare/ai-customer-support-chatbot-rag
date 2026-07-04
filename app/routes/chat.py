import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse, ConversationHistoryResponse, ConversationMessage
from app.services.conversation_service import ConversationService
from app.services.openai_service import AIServiceError
from app.services.rag_service import RAGService


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    try:
        return RAGService(db).answer(request.question, request.conversation_id)
    except AIServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Chat request failed") from exc


@router.get("/{session_id}/history", response_model=ConversationHistoryResponse)
def conversation_history(session_id: str, db: Session = Depends(get_db)) -> ConversationHistoryResponse:
    messages = ConversationService(db).history_by_session(session_id)
    return ConversationHistoryResponse(
        session_id=session_id,
        messages=[
            ConversationMessage(role=message.role, content=message.content, created_at=message.created_at)
            for message in messages
        ],
    )
