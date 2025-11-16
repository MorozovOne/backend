import os
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1 import auth, profile, videos, community, vfx, styles, billing, health
from app.db.init_db import init_db

app = FastAPI(title=settings.PROJECT_NAME)

origins = settings.CORS_ORIGINS or settings.FRONTEND_ORIGINS
if origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Routers
app.include_router(health.router, tags=["health"])
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(profile.router, prefix="/profile", tags=["profile"])
app.include_router(videos.router, prefix="/videos", tags=["videos"])
app.include_router(community.router, prefix="/community", tags=["community"])
app.include_router(vfx.router, prefix="/vfx", tags=["vfx"])
app.include_router(styles.router, prefix="/styles", tags=["styles"])
app.include_router(billing.router, prefix="/billing", tags=["billing"])

@app.on_event("startup")
async def on_startup() -> None:
    # создаём таблицы и засеваем VFX/Styles при старте (idempotent)
    await init_db()
