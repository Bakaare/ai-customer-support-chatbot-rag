from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    vector_documents: int
    indexed_documents: int

