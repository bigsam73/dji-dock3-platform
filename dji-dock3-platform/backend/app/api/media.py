"""Media file management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.media import MediaFileResponse, MediaListResponse
from app.services.media_service import (
    get_all_media,
    get_media_by_mission,
    get_media_by_drone,
    get_media_file,
    delete_media,
)

router = APIRouter(prefix="/media", tags=["Media"])


@router.get("", response_model=MediaListResponse)
async def list_media(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    mission_id: str | None = None,
    drone_sn: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List media files with optional filters."""
    if mission_id:
        files = await get_media_by_mission(db, mission_id)
        return MediaListResponse(total=len(files), files=[MediaFileResponse.model_validate(f) for f in files])
    elif drone_sn:
        files = await get_media_by_drone(db, drone_sn)
        return MediaListResponse(total=len(files), files=[MediaFileResponse.model_validate(f) for f in files])
    else:
        files, total = await get_all_media(db, limit=limit, offset=offset)
        return MediaListResponse(total=total, files=[MediaFileResponse.model_validate(f) for f in files])


@router.get("/{file_id}", response_model=MediaFileResponse)
async def get_media(file_id: str, db: AsyncSession = Depends(get_db)):
    """Get a media file by ID."""
    media = await get_media_file(db, file_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media file not found")
    return MediaFileResponse.model_validate(media)


@router.delete("/{file_id}")
async def remove_media(file_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a media file record."""
    success = await delete_media(db, file_id)
    if not success:
        raise HTTPException(status_code=404, detail="Media file not found")
    return {"message": "Media file deleted"}
