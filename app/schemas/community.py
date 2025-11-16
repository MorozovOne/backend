from uuid import UUID
from datetime import datetime
from typing import List

from pydantic import BaseModel


class CommunityComment(BaseModel):
    id: str
    user_id: UUID
    username: str
    text: str
    created_at: datetime

    class Config:
        orm_mode = True


class CommunityVideo(BaseModel):
    id: str
    username: str
    prompt: str
    seconds: int
    size: str
    model: str
    created_at: datetime
    likes_count: int
    comments_count: int
    is_liked_by_me: bool
    download_url: str


class CommentCreate(BaseModel):
    text: str
