
from pydantic import BaseModel, Field



class RAGQuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=5000)
    top_k: int = Field(default=5, ge=1, le=10)
    document_id: str | None = None



class RAGCitation(BaseModel):
    source: str
    page: int | None = None
    chunk_index: int | None = None
    document_id: str | None = None


class RAGAnswerResponse(BaseModel):
    answer: str
    citations: list[RAGCitation]
