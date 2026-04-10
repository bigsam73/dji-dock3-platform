"""Media file management model."""

from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime, JSON, BigInteger, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
import enum

from app.database import Base


class MediaType(str, enum.Enum):
    PHOTO = "photo"
    VIDEO = "video"
    PANORAMA = "panorama"


class MediaFile(Base):
    """Media files captured by drones."""

    __tablename__ = "media_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    file_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(256), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=True, comment="Object storage path")
    thumbnail_path: Mapped[str] = mapped_column(String(512), nullable=True)
    media_type: Mapped[MediaType] = mapped_column(SAEnum(MediaType), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=True, comment="Bytes")

    # Source
    drone_sn: Mapped[str] = mapped_column(String(64), nullable=True, index=True)
    dock_sn: Mapped[str] = mapped_column(String(64), nullable=True)
    mission_id: Mapped[str] = mapped_column(String(64), nullable=True, index=True)

    # Location where captured
    latitude: Mapped[float] = mapped_column(Float, nullable=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=True)
    altitude: Mapped[float] = mapped_column(Float, nullable=True)

    # Upload status
    is_uploaded: Mapped[bool] = mapped_column(default=False)
    upload_progress: Mapped[int] = mapped_column(Integer, nullable=True, default=0)

    # Metadata
    exif_data: Mapped[dict] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
