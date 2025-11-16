from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    id: UUID
    email: EmailStr
    username: str
    credits_balance: int
    created_at: datetime

    class Config:
        orm_mode = True


class UserProfileUpdate(BaseModel):
    username: Optional[str] = None
