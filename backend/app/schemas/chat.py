from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str = Field(min_length=1, max_length=4000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class CitationOut(BaseModel):
    index: int
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    section: str
    score: float
    content: str
