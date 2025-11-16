from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserBase, UserProfileUpdate

router = APIRouter()


@router.get("/me", response_model=UserBase)
async def read_profile(current_user: User = Depends(get_current_user)) -> UserBase:
    return current_user


@router.patch("/me", response_model=UserBase)
async def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserBase:
    if payload.username and payload.username != current_user.username:
        result = await db.execute(select(User).where(User.username == payload.username))
        if result.scalars().first():
            raise HTTPException(status_code=400, detail="Username is already used")
        current_user.username = payload.username

    await db.commit()
    await db.refresh(current_user)
    return current_user
