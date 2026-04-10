"""Pydantic schemas for media file endpoints."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class MediaFileResponse(BaseModel):
    file_id: str
    file_name: str
    file_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    media_type: str
    file_size: Optional[int] = None
    drone_sn: Optional[str] = None
    mission_id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    is_uploaded: bool = False
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class MediaListResponse(BaseModel):
    total: int
    files: list[MediaFileResponse]


class MediaUploadCallback(BaseModel):
    """Callback payload when a media file finishes uploading from device."""

    file_id: str
    file_name: str
    file_path: str
    file_size: int
    media_type: str
    drone_sn: str
    dock_sn: Optional[str] = None
    mission_id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    metadata: Optional[dict] = None
