from datetime import datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    conversation_id: str | None = Field(
        default=None,
        max_length=100,
        validation_alias=AliasChoices("conversation_id", "session_id"),
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "question": "What are your support hours?",
                "conversation_id": "test-conversation-1",
            }
        },
    )


class SourceCitation(BaseModel):
    document_id: int
    filename: str
    chunk_id: str
    excerpt: str
    relevance_score: float


class ChatResponse(BaseModel):
    success: bool = True
    question: str
    answer: str
    confidence_score: float
    confidence_label: Literal["High", "Medium", "Low"]
    sources: list[SourceCitation]
    conversation_id: str
    processing_time_ms: int

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "question": "What are your support hours?",
                "answer": "Our customer support team is available Monday to Friday from 9:00 AM to 5:00 PM.",
                "confidence_score": 0.38,
                "confidence_label": "Low",
                "sources": [
                    {
                        "document_id": 1,
                        "filename": "support-hours.txt",
                        "chunk_id": "doc-1-chunk-0",
                        "excerpt": "Support hours are Monday to Friday from 9:00 AM to 5:00 PM.",
                        "relevance_score": 0.38,
                    }
                ],
                "conversation_id": "test-conversation-1",
                "processing_time_ms": 642,
            }
        }
    )


class ConversationMessage(BaseModel):
    role: str
    content: str
    created_at: datetime


class ConversationHistoryResponse(BaseModel):
    session_id: str
    messages: list[ConversationMessage]
