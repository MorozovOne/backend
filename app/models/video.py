import enum
import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.base import Base


class VideoSourceType(str, enum.Enum):
    text = "text"
    image = "image"


class VideoStatus(str, enum.Enum):
    queued = "queued"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"


class Video(Base):
    __tablename__ = "videos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    provider_video_id = Column(String(255), index=True, nullable=False)
    model = Column(String(50), nullable=False)
    source_type = Column(Enum(VideoSourceType), nullable=False)
    size = Column(String(20), nullable=False)
    seconds = Column(Integer, nullable=False)
    status = Column(Enum(VideoStatus), nullable=False, default=VideoStatus.queued)

    prompt_user = Column(Text, nullable=False)
    prompt_system = Column(Text, nullable=True)

    vfx_id = Column(Integer, ForeignKey("vfx_presets.id"), nullable=True)
    style_id = Column(Integer, ForeignKey("style_presets.id"), nullable=True)

    storage_path = Column(String(500), nullable=True)
    is_published = Column(Boolean, default=False, nullable=False)
    cost_credits = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship("User", back_populates="videos")
    vfx = relationship("VFXPreset", back_populates="videos")
    style = relationship("StylePreset", back_populates="videos")
    likes = relationship("VideoLike", back_populates="video", cascade="all, delete-orphan")
    comments = relationship("VideoComment", back_populates="video", cascade="all, delete-orphan")


class VideoLike(Base):
    __tablename__ = "video_likes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="likes")
    video = relationship("Video", back_populates="likes")

    __table_args__ = (
        UniqueConstraint("user_id", "video_id", name="uq_video_like_user_video"),
    )


class VideoComment(Base):
    __tablename__ = "video_comments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="comments")
    video = relationship("Video", back_populates="comments")
