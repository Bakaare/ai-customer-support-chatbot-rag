from pydantic import BaseModel, Field


class FAQItem(BaseModel):
    question: str
    answer: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    sources: list[str]


class FAQResponse(BaseModel):
    faqs: list[FAQItem]

