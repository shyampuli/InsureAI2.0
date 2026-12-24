from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    customer_number: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    customer: dict


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    language: str | None = None
    response_mode: str = "text"


class QueryResponse(BaseModel):
    request_id: str
    trace_id: str
    intent: str
    language: str
    answer: str
    structured: Optional[dict[str, Any]] = None
    blocked: bool = False
    latency_ms: float = 0.0


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    language: str = "en"
    audio_format: Literal["wav", "mp3"] | None = None


class TranscriptionResponse(BaseModel):
    text: str
    language: str
    language_code: Optional[str] = None
    confidence: Optional[float] = None
