"""Pydantic schemas for WebODM processing endpoints."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ---- Request schemas ----

class ProcessingOption(BaseModel):
    """A single WebODM processing option (name/value pair)."""
    name: str
    value: str | int | float | bool


class CreateProcessingTaskRequest(BaseModel):
    """Request to create a new processing task from mission images."""
    mission_id: Optional[str] = None
    file_ids: Optional[list[str]] = Field(None, description="Specific media file IDs to process")
    name: str = "Untitled Processing"
    options: list[ProcessingOption] = Field(default_factory=list)


class RetryProcessingTaskRequest(BaseModel):
    """Retry a failed processing task."""
    options: Optional[list[ProcessingOption]] = None


# ---- Response schemas ----

class ProcessingTaskResponse(BaseModel):
    task_id: str
    name: str
    mission_id: Optional[str] = None
    status: str
    progress: float = 0.0
    last_error: Optional[str] = None

    webodm_project_id: Optional[int] = None
    webodm_task_id: Optional[str] = None

    processing_options: Optional[list[dict]] = None
    auto_triggered: bool = False

    image_count: int = 0
    images_uploaded: int = 0

    drone_sn: Optional[str] = None
    dock_sn: Optional[str] = None

    available_assets: Optional[list[str]] = None
    orthophoto_url: Optional[str] = None
    pointcloud_url: Optional[str] = None
    model_3d_url: Optional[str] = None
    dsm_url: Optional[str] = None
    dtm_url: Optional[str] = None
    report_url: Optional[str] = None

    processing_time_ms: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ProcessingTaskListResponse(BaseModel):
    total: int
    tasks: list[ProcessingTaskResponse]


class WebODMStatusResponse(BaseModel):
    """WebODM server connection status."""
    connected: bool
    url: str
    version: Optional[str] = None
    processing_nodes: int = 0
    active_tasks: int = 0


class ProcessingNodeInfo(BaseModel):
    id: int
    hostname: str
    port: int
    label: str
    queue_count: int
    available_options: Optional[list[dict]] = None
    online: bool = False


class AssetDownloadResponse(BaseModel):
    """Response with a download URL for a processing result."""
    asset_name: str
    download_url: str
    file_size: Optional[int] = None
