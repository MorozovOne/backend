# app/db/init_db.py
import asyncio
from sqlalchemy import text

from app.db.session import engine, AsyncSessionLocal
from app.db.base import Base
from app.db import seed_data


async def init_db() -> None:
    # создаём таблицы по моделям
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # засеваем VFX и Styles
    async with AsyncSessionLocal() as session:
        await seed_data.seed_static_data(session)
        await session.commit()


async def drop_db() -> None:
    # ⚠️ ПОЛНЫЙ РЕСЕТ СХЕМЫ public
    # Удаляет ВСЕ таблицы/вьюхи/индексы в схеме public
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE;"))
        await conn.execute(text("CREATE SCHEMA public;"))
        # при необходимости можно настроить права:
        # await conn.execute(text("GRANT ALL ON SCHEMA public TO gen_user;"))


if __name__ == "__main__":
    asyncio.run(init_db())
