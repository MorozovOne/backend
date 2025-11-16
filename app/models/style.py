from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.base import Base


class StylePreset(Base):
    __tablename__ = "style_presets"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(50), unique=False, nullable=True)
    name = Column(String(100), nullable=False)
    prompt_text = Column(Text, nullable=False)
    is_system = Column(Boolean, default=False, nullable=False)

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    user = relationship("User", back_populates="styles")

    videos = relationship("Video", back_populates="style")
