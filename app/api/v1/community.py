from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.cache import community_cache
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.video import Video, VideoComment, VideoLike, VideoStatus
from app.schemas.community import CommentCreate, CommunityComment, CommunityVideo

router = APIRouter()


@router.get("/videos", response_model=list[CommunityVideo])
async def list_community_videos(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = 1,
    page_size: int = 20,
) -> list[CommunityVideo]:
    if page < 1:
        page = 1
    if page_size > 50:
        page_size = 50

    cache_key = f"community:{page}:{page_size}"
    cached = community_cache.get(cache_key)
    if cached is not None:
        rows_data = cached
    else:
        offset = (page - 1) * page_size
        from app.models.user import User as UserModel

        stmt = (
            select(
                Video,
                UserModel.username,
                func.count(VideoLike.id).label("likes_count"),
                func.count(VideoComment.id).label("comments_count"),
            )
            .join(UserModel, Video.user_id == UserModel.id)
            .outerjoin(VideoLike, VideoLike.video_id == Video.id)
            .outerjoin(VideoComment, VideoComment.video_id == Video.id)
            .where(Video.is_published == True, Video.status == VideoStatus.completed)  # noqa: E712
            .group_by(Video.id, UserModel.username)
            .order_by(Video.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        rows = result.all()
        rows_data = []
        for v, username, likes_count, comments_count in rows:
            rows_data.append(
                {
                    "id": str(v.id),
                    "user_id": str(v.user_id),
                    "username": username,
                    "prompt": v.prompt_user,
                    "seconds": v.seconds,
                    "size": v.size,
                    "model": v.model,
                    "created_at": v.created_at,
                    "likes_count": int(likes_count or 0),
                    "comments_count": int(comments_count or 0),
                }
            )
        community_cache.set(cache_key, rows_data, ttl_seconds=30)

    # какие видосы уже лайкнул текущий юзер
    video_ids = [UUID(item["id"]) for item in rows_data]
    if video_ids:
        like_stmt = select(VideoLike.video_id).where(
            VideoLike.user_id == current_user.id,
            VideoLike.video_id.in_(video_ids),
        )
        like_res = await db.execute(like_stmt)
        liked_ids = {str(row[0]) for row in like_res.all()}
    else:
        liked_ids = set()

    resp: list[CommunityVideo] = []
    for item in rows_data:
        vid_id = item["id"]
        download_url = str(request.url_for("download_video", video_id=vid_id))
        resp.append(
            CommunityVideo(
                id=vid_id,
                username=item["username"],
                prompt=item["prompt"],
                seconds=item["seconds"],
                size=item["size"],
                model=item["model"],
                created_at=item["created_at"],
                likes_count=item["likes_count"],
                comments_count=item["comments_count"],
                is_liked_by_me=(vid_id in liked_ids),
                download_url=download_url,
            )
        )
    return resp


@router.post("/videos/{video_id}/like")
async def like_video(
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
    if not video or not video.is_published or video.status != VideoStatus.completed:
        raise HTTPException(status_code=404, detail="Video not found")

    stmt = select(VideoLike).where(
        VideoLike.user_id == current_user.id,
        VideoLike.video_id == video.id,
    )
    result = await db.execute(stmt)
    like = result.scalars().first()
    if like:
        return {"message": "Already liked"}

    like = VideoLike(user_id=current_user.id, video_id=video.id)
    db.add(like)
    await db.commit()
    community_cache.clear()
    return {"message": "Liked"}


@router.delete("/videos/{video_id}/like")
async def unlike_video(
    video_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.core.cache import community_cache

    try:
        vid_uuid = UUID(video_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Video not found")
    stmt = select(VideoLike).where(
        VideoLike.user_id == current_user.id,
        VideoLike.video_id == vid_uuid,
    )
    result = await db.execute(stmt)
    like = result.scalars().first()
    if not like:
        return {"message": "Not liked"}

    await db.delete(like)
    await db.commit()
    community_cache.clear()
    return {"message": "Unliked"}


@router.get("/videos/{video_id}/comments", response_model=list[CommunityComment])
async def get_comments(
    video_id: str,
    current_user: User = Depends(get_current_user),  # noqa: ARG001
    db: AsyncSession = Depends(get_db),
) -> list[CommunityComment]:
    from app.models.user import User as UserModel

    try:
        vid_uuid = UUID(video_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Video not found")

    stmt = (
        select(VideoComment, UserModel.username)
        .join(UserModel, VideoComment.user_id == UserModel.id)
        .where(VideoComment.video_id == vid_uuid)
        .order_by(VideoComment.created_at.asc())
    )
    result = await db.execute(stmt)
    rows = result.all()
    comments: list[CommunityComment] = []
    for comment, username in rows:
        comments.append(
            CommunityComment(
                id=str(comment.id),
                user_id=str(comment.user_id),
                username=username,
                text=comment.text,
                created_at=comment.created_at,
            )
        )
    return comments


@router.post("/videos/{video_id}/comments", response_model=CommunityComment)
async def add_comment(
    video_id: str,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CommunityComment:
    from app.models.user import User as UserModel
    from app.core.cache import community_cache

    try:
        vid_uuid = UUID(video_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Video not found")
    video = await db.get(Video, vid_uuid)
    if not video or not video.is_published or video.status != VideoStatus.completed:
        raise HTTPException(status_code=404, detail="Video not found")

    comment = VideoComment(
        user_id=current_user.id,
        video_id=video.id,
        text=payload.text,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)

    # обновились комментарии — можно просто почистить кэш community
    community_cache.clear()

    # username берём из current_user
    return CommunityComment(
        id=str(comment.id),
        user_id=str(current_user.id),
        username=current_user.username,
        text=comment.text,
        created_at=comment.created_at,
    )
