from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.conversation import Conversation, Message


class ConversationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def get_or_create(self, session_id: str | None) -> Conversation:
        resolved_session_id = session_id or uuid4().hex
        conversation = self.db.scalar(
            select(Conversation).where(Conversation.session_id == resolved_session_id)
        )
        if conversation:
            return conversation
        conversation = Conversation(session_id=resolved_session_id)
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def add_message(self, conversation_id: int, role: str, content: str) -> Message:
        message = Message(conversation_id=conversation_id, role=role, content=content)
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def recent_messages(self, conversation_id: int) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(self.settings.max_conversation_messages)
        )
        return list(reversed(self.db.scalars(stmt).all()))

    def history_by_session(self, session_id: str) -> list[Message]:
        conversation = self.db.scalar(select(Conversation).where(Conversation.session_id == session_id))
        if not conversation:
            return []
        stmt = select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at.asc())
        return list(self.db.scalars(stmt).all())

