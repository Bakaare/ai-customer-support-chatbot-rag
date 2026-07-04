from openai import OpenAI, OpenAIError

from app.config import get_settings


class AIServiceError(Exception):
    pass


class OpenAIService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = OpenAI(api_key=self.settings.openai_api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            response = self.client.embeddings.create(
                model=self.settings.openai_embedding_model,
                input=texts,
            )
            return [item.embedding for item in response.data]
        except OpenAIError as exc:
            raise AIServiceError("Embedding generation failed") from exc

    def generate_answer(self, messages: list[dict[str, str]]) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.settings.openai_chat_model,
                messages=messages,
                temperature=0.2,
            )
            content = response.choices[0].message.content
            if not content:
                raise AIServiceError("The model returned an empty answer")
            return content.strip()
        except OpenAIError as exc:
            raise AIServiceError("Answer generation failed") from exc

