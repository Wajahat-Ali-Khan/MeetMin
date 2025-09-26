from pydantic import BaseModel, Field
from typing import Optional, List, Any

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class UserCreate(BaseModel):
    username: str
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    class Config:
        orm_mode = True

class TranscriptCreate(BaseModel):
    title: Optional[str]
    raw_text: str
    metadata: Optional[dict] = None

class TranscriptOut(BaseModel):
    id: int
    title: Optional[str]
    raw_text: str
    metadata: Optional[dict]
    created_at: Any
    class Config:
        orm_mode = True

class SummaryOut(BaseModel):
    id: int
    transcript_id: int
    summary_text: str
    generated_at: Any
    class Config:
        orm_mode = True

class ActionItemOut(BaseModel):
    id: int
    description: str
    assignee: Optional[str]
    deadline: Optional[str]
    is_completed: bool
    class Config:
        orm_mode = True

class AskRequest(BaseModel):
    transcript_id: int
    question: str

class AskResponse(BaseModel):
    answer: str
