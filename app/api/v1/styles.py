from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.style import StylePreset
from app.models.user import User
from app.schemas.styles import StyleCreate, StylePresetRead, StylesResponse

router = APIRouter()


@router.get("/", response_model=StylesResponse)
async def list_styles(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StylesResponse:
    result = await db.execute(select(StylePreset).where(StylePreset.is_system == True).order_by(StylePreset.id))  # noqa: E712
    system_styles = result.scalars().all()
    result = await db.execute(select(StylePreset).where(StylePreset.user_id == current_user.id).order_by(StylePreset.id))
    user_styles = result.scalars().all()
    return StylesResponse(system=system_styles, user=user_styles)


@router.post("/", response_model=StylePresetRead)
async def create_style(
    payload: StyleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StylePresetRead:
    style = StylePreset(
        key=None,
        name=payload.name,
        prompt_text=payload.prompt_text,
        is_system=False,
        user_id=current_user.id,
    )
    db.add(style)
    await db.commit()
    await db.refresh(style)
    return style
