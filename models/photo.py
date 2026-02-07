from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class PhotoResponse(BaseModel):
    id: str
    event_id: str
    filename: str
    original_name: str
    uploaded_by: Optional[str] = None
    uploader_name: str = "Guest"
    likes: int = 0
    created_at: datetime


class CommentCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    author_name: str = Field(default="Guest", max_length=100)


class CommentResponse(BaseModel):
    id: str
    photo_id: str
    text: str
    author_name: str
    created_at: datetime
