import os
import uuid
import shutil
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.cache import user_videos_cache
from app.core.config import settings
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.models.vfx import VFXPreset
from app.models.style import StylePreset
from app.models.video import Video, VideoSourceType, VideoStatus
from app.schemas.video import BaseVideoCreate, TextToVideoRequest, VideoRead
from app.services import sora as sora_service

router = APIRouter()


def _build_system_prompt(user_prompt: str, vfx: VFXPreset = None, style: StylePreset = None):
    parts = []
    if vfx:
        parts.append(vfx.prompt_text.strip())
    if style:
        parts.append(style.prompt_text.strip())
    system_prompt = " ".join(parts) if parts else ""
    full_prompt = " ".join([p for p in [system_prompt, user_prompt] if p])
    return system_prompt, full_prompt


def _compute_cost_credits(seconds: int, model: str) -> int:
    """
    20 кредитов = 1 секунда для sora-2
    для sora-2-pro — в 3 раза дороже
    """
    base = seconds * 20
    # на всякий случай нормализуем строку
    normalized = (model or "").strip().lower()
    if normalized == "sora-2-pro":
        return base * 3
    return base


@router.post("/text", response_model=VideoRead)
async def create_text_to_video(
    payload: TextToVideoRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> VideoRead:
    vfx = None
    style = None
    if payload.vfx_id:
        vfx = await db.get(VFXPreset, payload.vfx_id)
        if not vfx or not vfx.is_active:
            raise HTTPException(status_code=400, detail="Invalid VFX preset")
    if payload.style_id:
        style = await db.get(StylePreset, payload.style_id)
        if not style or (not style.is_system and style.user_id != current_user.id):
            raise HTTPException(status_code=400, detail="Invalid style preset")

    cost = _compute_cost_credits(payload.seconds, payload.model)
    if current_user.credits_balance < cost:
        raise HTTPException(status_code=402, detail="Not enough credits")

    system_prompt, full_prompt = _build_system_prompt(payload.prompt, vfx, style)

    job = await run_in_threadpool(
        sora_service.create_text_to_video,
        full_prompt,
        payload.model,
        payload.size,
        payload.seconds,
    )

    current_user.credits_balance -= cost
    video = Video(
        user_id=current_user.id,
        provider_video_id=job.id,
        model=payload.model,
        source_type=VideoSourceType.text,
        size=payload.size,
        seconds=payload.seconds,
        status=VideoStatus(job.status),
        prompt_user=payload.prompt,
        prompt_system=system_prompt or None,
        vfx_id=vfx.id if vfx else None,
        style_id=style.id if style else None,
        cost_credits=cost,
    )
    tx = Transaction(
        user_id=current_user.id,
        type="spend",
        amount=None,
        currency=None,
        credits_delta=-cost,
        description=f"Video generation ({payload.seconds}s, {payload.model})",
    )

    db.add(video)
    db.add(tx)
    await db.commit()
    await db.refresh(video)

    download_url = None
    if video.storage_path:
        download_url = str(request.url_for("download_video", video_id=str(video.id)))

    return VideoRead(
        id=str(video.id),
        status=video.status,
        size=video.size,
        seconds=video.seconds,
        model=video.model,
        source_type=video.source_type,
        prompt=video.prompt_user,
        is_published=video.is_published,
        created_at=video.created_at,
        download_url=download_url,
    )


@router.post("/image", response_model=VideoRead)
async def create_image_to_video(
    request: Request,
    file: UploadFile = File(...),
    prompt: str = Form(...),
    size: str = Form(...),
    seconds: int = Form(...),
    model: str = Form("sora-2"),
    vfx_id: int = Form(None),
    style_id: int = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> VideoRead:
    # ✅ явная проверка, что файл загружен
    if file is None or not file.filename:
        raise HTTPException(status_code=400, detail="Image file is required")

    # (опционально) проверка типа
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    # Валидация параметров через pydantic-модель
    params = BaseVideoCreate(
        prompt=prompt,
        size=size,
        seconds=int(seconds),
        model=model,
        vfx_id=vfx_id,
        style_id=style_id,
    )

    vfx = None
    style = None
    if params.vfx_id:
        vfx = await db.get(VFXPreset, params.vfx_id)
        if not vfx or not vfx.is_active:
            raise HTTPException(status_code=400, detail="Invalid VFX preset")
    if params.style_id:
        style = await db.get(StylePreset, params.style_id)
        if not style or (not style.is_system and style.user_id != current_user.id):
            raise HTTPException(status_code=400, detail="Invalid style preset")

    cost = _compute_cost_credits(params.seconds, params.model)
    if current_user.credits_balance < cost:
        raise HTTPException(status_code=402, detail="Not enough credits")

    system_prompt, full_prompt = _build_system_prompt(params.prompt, vfx, style)

    # --- сохраняем файл на диск с расширением --- #
    _, ext = os.path.splitext(file.filename or "")
    if not ext:
        ext = ".png"  # дефолт, если вдруг пришло без расширения

    uploads_dir = os.path.join(settings.STORAGE_LOCAL_PATH, "uploads")
    os.makedirs(uploads_dir, exist_ok=True)

    saved_name = f"{uuid.uuid4()}{ext}"
    saved_path = os.path.join(uploads_dir, saved_name)

    # на всякий случай перематываем указатель на начало
    await file.seek(0)

    # копируем байты из временного файла в наш
    with open(saved_path, "wb") as out:
        shutil.copyfileobj(file.file, out)

    # --- вызов Sora --- #
    job = await run_in_threadpool(
        sora_service.create_image_to_video,
        full_prompt,
        params.model,
        params.size,
        params.seconds,
        saved_path,
    )

    current_user.credits_balance -= cost
    video = Video(
        user_id=current_user.id,
        provider_video_id=job.id,
        model=params.model,
        source_type=VideoSourceType.image,
        size=params.size,
        seconds=params.seconds,
        status=VideoStatus(job.status),
        prompt_user=params.prompt,
        prompt_system=system_prompt or None,
        vfx_id=vfx.id if vfx else None,
        style_id=style.id if style else None,
        cost_credits=cost,
    )
    tx = Transaction(
        user_id=current_user.id,
        type="spend",
        amount=None,
        currency=None,
        credits_delta=-cost,
        description=f"Video generation ({params.seconds}s, {params.model})",
    )

    db.add(video)
    db.add(tx)
    await db.commit()
    await db.refresh(video)

    download_url = None
    if video.storage_path:
        download_url = str(request.url_for("download_video", video_id=str(video.id)))

    return VideoRead(
        id=str(video.id),
        status=video.status,
        size=video.size,
        seconds=video.seconds,
        model=video.model,
        source_type=video.source_type,
        prompt=video.prompt_user,
        is_published=video.is_published,
        created_at=video.created_at,
        download_url=download_url,
    )


@router.get("/{video_id}", response_model=VideoRead)
async def get_video(
    video_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> VideoRead:
    try:
        vid_uuid = UUID(video_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Video not found")
    video = await db.get(Video, vid_uuid)
    if not video or video.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Video not found")

    # Обновляем статус от Sora, при необходимости скачиваем
    if video.status != VideoStatus.completed:
        # запоминаем старый статус, чтобы не рефандить несколько раз
        old_status = video.status

        job_status = await run_in_threadpool(
            sora_service.retrieve_video,
            video.provider_video_id,
        )

        if job_status.status != video.status.value:
            if job_status.status in {e.value for e in VideoStatus}:
                video.status = VideoStatus(job_status.status)
            else:
                video.status = VideoStatus.failed

        # если стало completed – докачиваем файл как раньше
        if video.status == VideoStatus.completed and not video.storage_path:
            content = await run_in_threadpool(
                sora_service.download_video_content,
                video.provider_video_id,
            )
            file_rel_path = f"user_{video.user_id}/{video.id}.mp4"
            file_abs_path = os.path.join(settings.STORAGE_LOCAL_PATH, file_rel_path)
            os.makedirs(os.path.dirname(file_abs_path), exist_ok=True)
            await run_in_threadpool(content.write_to_file, file_abs_path)
            video.storage_path = file_rel_path
            # видео завершилось - инвалидируем кэш списка
            user_videos_cache.clear()

        # ✅ если генерация завалилась, возвращаем кредиты (один раз)
        if old_status != VideoStatus.failed and video.status == VideoStatus.failed:
            refund = video.cost_credits or 0
            if refund > 0:
                current_user.credits_balance += refund
                tx = Transaction(
                    user_id=current_user.id,
                    type="refund",  # новый тип транзакции
                    amount=None,
                    currency=None,
                    credits_delta=refund,
                    description=f"Refund for failed video generation ({video.seconds}s, {video.model})",
                )
                db.add(tx)

        await db.commit()
        await db.refresh(video)

    download_url = None
    if video.storage_path:
        download_url = str(request.url_for("download_video", video_id=str(video.id)))

    return VideoRead(
        id=str(video.id),
        status=video.status,
        size=video.size,
        seconds=video.seconds,
        model=video.model,
        source_type=video.source_type,
        prompt=video.prompt_user,
        is_published=video.is_published,
        created_at=video.created_at,
        download_url=download_url,
    )


@router.get("/{video_id}/download", name="download_video")
async def download_video(
    video_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        vid_uuid = UUID(video_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Video not found")
    video = await db.get(Video, vid_uuid)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    if video.user_id != current_user.id and not video.is_published:
        raise HTTPException(status_code=403, detail="Access denied")
    if not video.storage_path:
        raise HTTPException(status_code=400, detail="Video is not ready yet")

    file_abs_path = os.path.join(settings.STORAGE_LOCAL_PATH, video.storage_path)
    if not os.path.exists(file_abs_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(file_abs_path, media_type="video/mp4", filename=f"{video.id}.mp4")


@router.post("/{video_id}/publish")
async def publish_video(
    video_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.core.cache import community_cache

    try:
        vid_uuid = UUID(video_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Video not found")
    video = await db.get(Video, vid_uuid)
    if not video or video.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Video not found")
    if video.status != VideoStatus.completed:
        raise HTTPException(status_code=400, detail="Only completed videos can be published")

    video.is_published = True
    await db.commit()
    community_cache.clear()
    return {"message": "Video published"}


@router.get("/me/list", response_model=list[VideoRead])
async def list_my_videos(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = 1,
    page_size: int = 20,
) -> list[VideoRead]:
    if page < 1:
        page = 1
    if page_size > 50:
        page_size = 50

    cache_key = f"user_videos:{current_user.id}:{page}:{page_size}"
    cached = user_videos_cache.get(cache_key)
    if cached is not None:
        rows_data = cached
    else:
        offset = (page - 1) * page_size
        stmt = (
            select(Video)
            .where(Video.user_id == current_user.id, Video.status == VideoStatus.completed)
            .order_by(Video.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        videos = result.scalars().all()
        rows_data = [
            {
                "id": str(v.id),
                "status": v.status.value,
                "size": v.size,
                "seconds": v.seconds,
                "model": v.model,
                "source_type": v.source_type.value,
                "prompt": v.prompt_user,
                "is_published": v.is_published,
                "created_at": v.created_at,
                "has_file": bool(v.storage_path),
            }
            for v in videos
        ]
        user_videos_cache.set(cache_key, rows_data, ttl_seconds=30)

    items: list[VideoRead] = []
    for item in rows_data:
        download_url = None
        if item["has_file"]:
            download_url = str(request.url_for("download_video", video_id=item["id"]))
        items.append(
            VideoRead(
                id=item["id"],
                status=item["status"],
                size=item["size"],
                seconds=item["seconds"],
                model=item["model"],
                source_type=item["source_type"],
                prompt=item["prompt"],
                is_published=item["is_published"],
                created_at=item["created_at"],
                download_url=download_url,
            )
        )
    return items
