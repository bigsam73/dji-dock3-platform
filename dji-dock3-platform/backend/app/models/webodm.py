"""WebODM processing task models."""

from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime, JSON, Text, Boolean, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
import enum

from app.database import Base


class ProcessingStatus(str, enum.Enum):
    """Maps to both internal pipeline state and WebODM task status."""
    PENDING = "pending"              # Created, waiting to start
    DOWNLOADING = "downloading"      # Downloading images from MinIO
    UPLOADING = "uploading"          # Uploading images to WebODM
    QUEUED = "queued"                # WebODM task queued (status=10)
    PROCESSING = "processing"        # WebODM task running (status=20)
    COMPLETED = "completed"          # WebODM task completed (status=40)
    FAILED = "failed"                # WebODM task failed (status=30)
    CANCELLED = "cancelled"          # Cancelled by user (status=50)


class ProcessingTask(Base):
    """A WebODM processing task linked to a DJI mission or manual selection."""

    __tablename__ = "processing_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True,
                                         comment="Internal UUID for this pipeline task")

    # Link to source
    mission_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True,
                                                    comment="DJI mission ID that produced the images")
    name: Mapped[str] = mapped_column(String(256), nullable=False, default="Untitled Processing")

    # WebODM references
    webodm_project_id: Mapped[int | None] = mapped_column(Integer, nullable=True,
                                                           comment="WebODM project ID")
    webodm_task_id: Mapped[str | None] = mapped_column(String(128), nullable=True,
                                                        comment="WebODM task UUID")

    # Status tracking
    status: Mapped[ProcessingStatus] = mapped_column(
        SAEnum(ProcessingStatus), nullable=False, default=ProcessingStatus.PENDING
    )
    progress: Mapped[float] = mapped_column(Float, default=0.0, comment="0.0 to 100.0")
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Configuration
    processing_options: Mapped[dict | None] = mapped_column(JSON, nullable=True,
                                                             comment="WebODM processing options")
    auto_triggered: Mapped[bool] = mapped_column(Boolean, default=False,
                                                  comment="Whether auto-triggered on mission complete")

    # Image tracking
    image_count: Mapped[int] = mapped_column(Integer, default=0)
    images_uploaded: Mapped[int] = mapped_column(Integer, default=0)

    # Source info
    drone_sn: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dock_sn: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Results
    available_assets: Mapped[dict | None] = mapped_column(JSON, nullable=True,
                                                           comment="List of downloadable result assets")
    orthophoto_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    pointcloud_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    model_3d_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    dsm_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    dtm_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    report_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # Processing stats
    processing_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True,
                                                             comment="Total processing time in ms")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
