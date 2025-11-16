from datetime import datetime, timedelta

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.config import settings
from app.core.email import send_email
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.session import get_db
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    GoogleCodePayload,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    Token,
)
from app.schemas.user import UserBase
from app.core.dependencies import get_current_user

router = APIRouter()


@router.post("/register", response_model=Token)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> Token:
    if payload.password != payload.password_confirm:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    result = await db.execute(select(User).where(User.email == payload.email))
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Email already registered")

    result = await db.execute(select(User).where(User.username == payload.username))
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=get_password_hash(payload.password),
    )
    if settings.FREE_CREDITS_ENABLED:
        user.credits_balance = settings.INITIAL_CREDITS

    db.add(user)
    await db.commit()
    await db.refresh(user)

    token_str = create_access_token({"sub": str(user.id)})
    return Token(access_token=token_str)


@router.post("/login", response_model=Token)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> Token:
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalars().first()
    if not user or not user.hashed_password or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="User is inactive")

    token_str = create_access_token({"sub": str(user.id)})
    return Token(access_token=token_str)


@router.post("/forgot-password")
async def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalars().first()
    if not user:
        # Не палим, существует ли юзер
        return {"message": "If this email exists, a reset code has been sent"}

    import secrets

    code = f"{secrets.randbelow(999999):06d}"
    expires_at = datetime.utcnow() + timedelta(minutes=15)
    reset = PasswordResetToken(
        user_id=user.id,
        token=code,
        expires_at=expires_at,
    )
    db.add(reset)
    await db.commit()

    subject = "Storycraft: password reset code"
    body = f"Your password reset code is: {code}\nIt is valid for 15 minutes."
    background_tasks.add_task(send_email, user.email, subject, body)

    return {"message": "If this email exists, a reset code has been sent"}


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)) -> dict:
    if payload.new_password != payload.new_password_confirm:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid code or email")

    result = await db.execute(
        select(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.token == payload.code,
            PasswordResetToken.is_used == False,  # noqa: E712
            PasswordResetToken.expires_at > datetime.utcnow(),
        )
        .order_by(PasswordResetToken.created_at.desc())
    )
    token_obj = result.scalars().first()
    if not token_obj:
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    token_obj.is_used = True
    user.hashed_password = get_password_hash(payload.new_password)
    await db.commit()

    return {"message": "Password updated"}


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if payload.new_password != payload.new_password_confirm:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    if not current_user.hashed_password or not verify_password(
        payload.old_password, current_user.hashed_password
    ):
        raise HTTPException(status_code=400, detail="Old password is incorrect")

    current_user.hashed_password = get_password_hash(payload.new_password)
    await db.commit()
    return {"message": "Password changed"}


@router.get("/me", response_model=UserBase)
async def get_me(current_user: User = Depends(get_current_user)) -> UserBase:
    return current_user


async def _google_login_internal(code: str, db: AsyncSession) -> Token:
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET or not settings.GOOGLE_REDIRECT_URI:
        raise HTTPException(status_code=500, detail="Google OAuth is not configured")

    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
    if token_resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to exchange code with Google")
    token_data = token_resp.json()
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=400, detail="Invalid Google token response")

    async with httpx.AsyncClient() as client:
        userinfo_resp = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    if userinfo_resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to fetch Google user info")
    info = userinfo_resp.json()
    email = info.get("email")
    name = info.get("name") or (info.get("given_name") or "user")
    google_id = info.get("sub")
    if not email or not google_id:
        raise HTTPException(status_code=400, detail="Incomplete Google profile")

    from sqlalchemy import or_

    result = await db.execute(
        select(User).where(or_(User.google_id == google_id, User.email == email))
    )
    user = result.scalars().first()
    if not user:
        username_base = (email.split("@")[0] or name).replace(" ", "").lower()
        username = username_base
        idx = 1
        while True:
            res2 = await db.execute(select(User).where(User.username == username))
            if not res2.scalars().first():
                break
            username = f"{username_base}{idx}"
            idx += 1

        user = User(
            email=email,
            username=username,
            google_id=google_id,
            is_active=True,
        )
        if settings.FREE_CREDITS_ENABLED:
            user.credits_balance = settings.INITIAL_CREDITS
        db.add(user)
        await db.commit()
        await db.refresh(user)

    token_str = create_access_token({"sub": str(user.id)})
    return Token(access_token=token_str)


@router.post("/google", response_model=Token)
async def google_login(payload: GoogleCodePayload, db: AsyncSession = Depends(get_db)) -> Token:
    return await _google_login_internal(payload.code, db)


@router.get("/google/callback", response_model=Token)
async def google_callback(code: str, db: AsyncSession = Depends(get_db)) -> Token:
    # callback-ручка, можно дергать напрямую из Google redirect_uri
    return await _google_login_internal(code, db)
