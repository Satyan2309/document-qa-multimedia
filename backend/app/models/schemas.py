from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


# ── Documents ─────────────────────────────────────────────────────────────────

class DocumentMeta(BaseModel):
    id: str
    filename: str
    file_type: str          # "pdf" | "audio" | "video"
    size_bytes: int
    uploaded_at: datetime
    summary: Optional[str] = None
    transcript: Optional[str] = None
    duration_seconds: Optional[float] = None


class DocumentListResponse(BaseModel):
    documents: List[DocumentMeta]


# ── Chat ──────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str               # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    document_id: str
    question: str
    history: Optional[List[ChatMessage]] = []


class TimestampHit(BaseModel):
    start_seconds: float
    end_seconds: float
    text: str


class ChatResponse(BaseModel):
    answer: str
    timestamps: Optional[List[TimestampHit]] = None
    sources: Optional[List[str]] = None
