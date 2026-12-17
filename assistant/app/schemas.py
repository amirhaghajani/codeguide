"""Pydantic schemas for the chat and document endpoints."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ChatMessageOut(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(default="default", min_length=1, max_length=64)


class SourceOut(BaseModel):
    """A retrieved document chunk the answer was grounded in."""

    file_name: str
    score: float
    text: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: List[SourceOut] = Field(default_factory=list)


class SessionInfo(BaseModel):
    session_id: str
    message_count: int


class DocumentInfo(BaseModel):
    file_name: str
    size_bytes: int
    ingested_at: Optional[datetime] = None


class IngestResponse(BaseModel):
    status: str
    indexed_files: List[str]
