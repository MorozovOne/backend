from datetime import datetime
from enum import Enum
from typing import Optional, Set

from pydantic import BaseModel, validator


ALLOWED_SIZES: Set[str] = {"1280x720", "720x1280"}
ALLOWED_SECONDS: Set[int] = {4, 8, 12}
ALLOWED_MODELS: Set[str] = {"sora-2", "sora-2-pro"}


class VideoSourceType(str, Enum):
    text = "text"
    image = "image"


class VideoStatus(str, Enum):
    queued = "queued"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"


class BaseVideoCreate(BaseModel):
    prompt: str
    size: str
    seconds: int
    model: str = "sora-2"
    vfx_id: Optional[int] = None
    style_id: Optional[int] = None

    @validator("size")
    def validate_size(cls, v: str) -> str:
        if v not in ALLOWED_SIZES:
            raise ValueError("size must be one of %s" % ", ".join(sorted(ALLOWED_SIZES)))
        return v

    @validator("seconds")
    def validate_seconds(cls, v: int) -> int:
        if v not in ALLOWED_SECONDS:
            raise ValueError("seconds must be one of %s" % sorted(ALLOWED_SECONDS))
        return v

    @validator("model")
    def validate_model(cls, v: str) -> str:
        if v not in ALLOWED_MODELS:
            raise ValueError("model must be one of %s" % ", ".join(sorted(ALLOWED_MODELS)))
        return v


class TextToVideoRequest(BaseVideoCreate):
    pass


class VideoRead(BaseModel):
    id: str
    status: VideoStatus
    size: str
    seconds: int
    model: str
    source_type: VideoSourceType
    prompt: str
    is_published: bool
    created_at: datetime
    download_url: Optional[str] = None

    class Config:
        orm_mode = True
