from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.db.session import get_db
from app.models.vfx import VFXPreset
from app.schemas.vfx import VFXPresetRead

router = APIRouter()


@router.get("/", response_model=list[VFXPresetRead])
async def list_vfx(db: AsyncSession = Depends(get_db)) -> list[VFXPresetRead]:
    result = await db.execute(select(VFXPreset).where(VFXPreset.is_active == True).order_by(VFXPreset.id))  # noqa: E712
    return result.scalars().all()
