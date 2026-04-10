"""Business logic for media file management."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import MediaFile


async def get_all_media(db: AsyncSession, limit: int = 50, offset: int = 0) -> tuple[list[MediaFile], int]:
    """Get paginated media files."""
    # Count
    count_result = await db.execute(select(MediaFile))
    total = len(count_result.scalars().all())

    # Paginated results
    result = await db.execute(
        select(MediaFile)
        .order_by(MediaFile.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(result.scalars().all()), total


async def get_media_by_mission(db: AsyncSession, mission_id: str) -> list[MediaFile]:
    """Get media files for a specific mission."""
    result = await db.execute(
        select(MediaFile)
        .where(MediaFile.mission_id == mission_id)
        .order_by(MediaFile.created_at.desc())
    )
    return list(result.scalars().all())


async def get_media_by_drone(db: AsyncSession, drone_sn: str) -> list[MediaFile]:
    """Get media files from a specific drone."""
    result = await db.execute(
        select(MediaFile)
        .where(MediaFile.drone_sn == drone_sn)
        .order_by(MediaFile.created_at.desc())
    )
    return list(result.scalars().all())


async def get_media_file(db: AsyncSession, file_id: str) -> MediaFile | None:
    """Get a single media file."""
    result = await db.execute(
        select(MediaFile).where(MediaFile.file_id == file_id)
    )
    return result.scalar_one_or_none()


async def delete_media(db: AsyncSession, file_id: str) -> bool:
    """Delete a media file record."""
    media = await get_media_file(db, file_id)
    if not media:
        return False
    await db.delete(media)
    await db.commit()
    return True
