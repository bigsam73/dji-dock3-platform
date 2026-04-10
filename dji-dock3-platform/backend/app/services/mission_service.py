"""Business logic for flight mission management."""

import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.waypoint import FlightMission, MissionStatus, Waypoint
from app.schemas.waypoint import MissionCreate


async def create_mission(db: AsyncSession, data: MissionCreate) -> FlightMission:
    """Create a new flight mission."""
    mission = FlightMission(
        mission_id=str(uuid.uuid4()),
        name=data.name,
        dock_sn=data.dock_sn,
        mission_type=data.mission_type,
        status=MissionStatus.DRAFT,
        auto_flight_speed=data.auto_flight_speed,
        max_flight_speed=data.max_flight_speed,
        takeoff_altitude=data.takeoff_altitude,
        return_altitude=data.return_altitude,
        rth_mode=data.rth_mode,
        task_type=data.task_type,
        execute_time=data.execute_time,
    )

    # Save waypoints
    if data.waypoints:
        waypoints_json = []
        for wp_data in data.waypoints:
            wp = Waypoint(
                mission_id=mission.mission_id,
                sequence=wp_data.sequence,
                latitude=wp_data.latitude,
                longitude=wp_data.longitude,
                altitude=wp_data.altitude,
                speed=wp_data.speed,
                heading=wp_data.heading,
                gimbal_pitch=wp_data.gimbal_pitch,
                actions=wp_data.actions,
            )
            db.add(wp)
            waypoints_json.append({
                "seq": wp_data.sequence,
                "lat": wp_data.latitude,
                "lon": wp_data.longitude,
                "alt": wp_data.altitude,
                "speed": wp_data.speed,
            })
        mission.waypoints = waypoints_json

    db.add(mission)
    await db.commit()
    await db.refresh(mission)
    return mission


async def get_mission(db: AsyncSession, mission_id: str) -> FlightMission | None:
    """Get a mission by ID."""
    result = await db.execute(
        select(FlightMission).where(FlightMission.mission_id == mission_id)
    )
    return result.scalar_one_or_none()


async def get_missions_by_dock(db: AsyncSession, dock_sn: str) -> list[FlightMission]:
    """Get all missions for a specific dock."""
    result = await db.execute(
        select(FlightMission)
        .where(FlightMission.dock_sn == dock_sn)
        .order_by(FlightMission.created_at.desc())
    )
    return list(result.scalars().all())


async def get_all_missions(db: AsyncSession) -> list[FlightMission]:
    """Get all missions."""
    result = await db.execute(
        select(FlightMission).order_by(FlightMission.created_at.desc())
    )
    return list(result.scalars().all())


async def update_mission_status(
    db: AsyncSession, mission_id: str, status: str,
    flight_id: str | None = None, progress: int | None = None,
) -> FlightMission | None:
    """Update mission status."""
    mission = await get_mission(db, mission_id)
    if not mission:
        return None
    mission.status = status
    if flight_id:
        mission.flight_id = flight_id
    if progress is not None:
        mission.progress = progress
    await db.commit()
    await db.refresh(mission)
    return mission


async def delete_mission(db: AsyncSession, mission_id: str) -> bool:
    """Delete a mission."""
    mission = await get_mission(db, mission_id)
    if not mission:
        return False
    await db.delete(mission)
    await db.commit()
    return True
