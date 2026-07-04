from time import perf_counter

from sqlalchemy.orm import Session

from app.config import get_settings
from app.schemas.chat import ChatResponse, SourceCitation
from app.services.conversation_service import ConversationService
from app.services.openai_service import OpenAIService
from app.services.vector_store import SearchResult, VectorStoreService


SYSTEM_PROMPT = """You are a careful customer support assistant.
Answer only from the provided knowledge base context and conversation history.
If the context does not contain the answer, say you do not have enough information and suggest contacting support.
Be concise, helpful, and include practical next steps when available."""


class RAGService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.ai = OpenAIService()
        self.vector_store = VectorStoreService()
        self.conversations = ConversationService(db)

    def answer(self, question: str, session_id: str | None) -> ChatResponse:
        started_at = perf_counter()
        conversation = self.conversations.get_or_create(session_id)
        query_embedding = self.ai.embed_texts([question])[0]
        results = self.vector_store.search(query_embedding, self.settings.max_retrieval_results)
        messages = self._build_messages(question, conversation.id, results)
        answer = self.ai.generate_answer(messages)

        self.conversations.add_message(conversation.id, "user", question)
        self.conversations.add_message(conversation.id, "assistant", answer)

        citations = [
            SourceCitation(
                document_id=int(result.metadata["document_id"]),
                filename=str(result.metadata["filename"]),
                chunk_id=result.chunk_id,
                excerpt=self._excerpt(result.text),
                relevance_score=round(result.relevance_score, 4),
            )
            for result in results
        ]
        confidence_score = self._confidence(results)
        return ChatResponse(
            success=True,
            question=question,
            answer=answer,
            confidence_score=confidence_score,
            confidence_label=self._confidence_label(confidence_score),
            sources=citations,
            conversation_id=conversation.session_id,
            processing_time_ms=round((perf_counter() - started_at) * 1000),
        )

    def _build_messages(
        self,
        question: str,
        conversation_id: int,
        results: list[SearchResult],
    ) -> list[dict[str, str]]:
        context = "\n\n".join(
            f"Source {index + 1} ({result.metadata.get('filename')}):\n{result.text}"
            for index, result in enumerate(results)
        )
        history = self.conversations.recent_messages(conversation_id)
        messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        for message in history:
            messages.append({"role": message.role, "content": message.content})
        messages.append(
            {
                "role": "user",
                "content": f"Knowledge base context:\n{context or 'No relevant context found.'}\n\nQuestion: {question}",
            }
        )
        return messages

    def _confidence(self, results: list[SearchResult]) -> float:
        if not results:
            return 0.0
        top_scores = [result.relevance_score for result in results[:3]]
        return round(sum(top_scores) / len(top_scores), 2)

    def _confidence_label(self, confidence_score: float) -> str:
        if confidence_score >= 0.70:
            return "High"
        if confidence_score >= 0.40:
            return "Medium"
        return "Low"

    def _excerpt(self, text: str) -> str:
        excerpt = text.strip().replace("\n", " ")
        return excerpt[:300] + ("..." if len(excerpt) > 300 else "")
