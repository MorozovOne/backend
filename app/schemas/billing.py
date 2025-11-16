from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, condecimal


class TopUpRequest(BaseModel):
    amount: condecimal(gt=0, max_digits=12, decimal_places=2)
    currency: str  # RUB/KZT/USD


class TransactionRead(BaseModel):
    id: UUID
    type: str
    amount: Decimal = None
    currency: str = None
    credits_delta: int
    description: str = None
    created_at: datetime

    class Config:
        orm_mode = True
