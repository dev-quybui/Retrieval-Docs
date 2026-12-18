from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    status: str
    error_message: str | None = None
    chunk_count: int = 0
    metadata: dict = Field(default_factory=dict, validation_alias="doc_metadata")
    uploaded_at: datetime
