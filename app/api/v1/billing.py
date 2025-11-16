from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.config import credit_rate_for_currency, settings
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.billing import TopUpRequest, TransactionRead

router = APIRouter()


@router.get("/balance")
async def get_balance(current_user: User = Depends(get_current_user)) -> dict:
    return {"credits": current_user.credits_balance}


@router.post("/topup", response_model=TransactionRead)
async def topup(
    payload: TopUpRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionRead:
    currency = payload.currency.upper()
    amount = float(payload.amount)
    if currency not in {"RUB", "KZT", "USD"}:
        raise HTTPException(status_code=400, detail="Unsupported currency")

    if currency == "RUB" and amount < settings.MIN_TOPUP_RUB:
        raise HTTPException(status_code=400, detail=f"Minimum topup is {settings.MIN_TOPUP_RUB} RUB")
    if currency == "KZT" and amount < settings.MIN_TOPUP_KZT:
        raise HTTPException(status_code=400, detail=f"Minimum topup is {settings.MIN_TOPUP_KZT} KZT")
    if currency == "USD" and amount < settings.MIN_TOPUP_USD:
        raise HTTPException(status_code=400, detail=f"Minimum topup is {settings.MIN_TOPUP_USD} USD")

    rate = credit_rate_for_currency(settings, currency)
    credits = int(amount * rate)

    current_user.credits_balance += credits
    tx = Transaction(
        user_id=current_user.id,
        type="topup",
        amount=payload.amount,
        currency=currency,
        credits_delta=credits,
        description="Manual topup (payment provider to be integrated)",
    )
    db.add(tx)
    await db.commit()
    await db.refresh(tx)
    return tx


@router.get("/transactions", response_model=list[TransactionRead])
async def list_transactions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = 1,
    page_size: int = 50,
) -> list[TransactionRead]:
    if page < 1:
        page = 1
    if page_size > 100:
        page_size = 100

    offset = (page - 1) * page_size
    stmt = (
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    return result.scalars().all()
