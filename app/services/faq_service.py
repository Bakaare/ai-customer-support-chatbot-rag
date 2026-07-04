from sqlalchemy.orm import Session

from app.schemas.faq import FAQItem, FAQResponse
from app.services.openai_service import OpenAIService
from app.services.vector_store import VectorStoreService


FAQ_PROMPT = """Create concise customer-facing FAQs from the knowledge base excerpts.
Return exactly five Q&A pairs when enough information exists.
If the excerpts are insufficient, return the useful FAQs you can support.
Format each item as:
Q: question
A: answer"""


class FAQService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.ai = OpenAIService()
        self.vector_store = VectorStoreService()

    def generate(self, topic: str | None = None) -> FAQResponse:
        query = topic or "common customer support questions policies troubleshooting billing account"
        query_embedding = self.ai.embed_texts([query])[0]
        results = self.vector_store.search(query_embedding, limit=8)
        if not results:
            return FAQResponse(faqs=[])

        context = "\n\n".join(result.text for result in results)
        content = self.ai.generate_answer(
            [
                {"role": "system", "content": FAQ_PROMPT},
                {"role": "user", "content": f"Knowledge base excerpts:\n{context}"},
            ]
        )
        source_names = sorted({str(result.metadata.get("filename")) for result in results})
        return FAQResponse(faqs=self._parse_faqs(content, source_names))

    def _parse_faqs(self, content: str, sources: list[str]) -> list[FAQItem]:
        items: list[FAQItem] = []
        current_question: str | None = None
        current_answer: list[str] = []
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.lower().startswith("q:"):
                if current_question and current_answer:
                    items.append(self._item(current_question, " ".join(current_answer), sources))
                current_question = line[2:].strip()
                current_answer = []
            elif line.lower().startswith("a:"):
                current_answer.append(line[2:].strip())
            elif current_question:
                current_answer.append(line)

        if current_question and current_answer:
            items.append(self._item(current_question, " ".join(current_answer), sources))
        return items

    def _item(self, question: str, answer: str, sources: list[str]) -> FAQItem:
        return FAQItem(
            question=question,
            answer=answer,
            confidence_score=0.85 if sources else 0.0,
            sources=sources,
        )

