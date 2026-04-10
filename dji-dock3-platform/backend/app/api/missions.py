"""Flight mission management API endpoints."""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.waypoint import (
    MissionCreate,
    MissionResponse,
    MissionExecuteRequest,
    MissionListResponse,
)
from app.services.mission_service import (
    create_mission,
    get_mission,
    get_all_missions,
    get_missions_by_dock,
    update_mission_status,
    delete_mission,
)
from app.mqtt.commands.flight_task import FlightTaskCommands

router = APIRouter(prefix="/missions", tags=["Flight Missions"])


@router.get("", response_model=MissionListResponse)
async def list_missions(dock_sn: str | None = None, db: AsyncSession = Depends(get_db)):
    """List all missions, optionally filtered by dock SN."""
    if dock_sn:
        missions = await get_missions_by_dock(db, dock_sn)
    else:
        missions = await get_all_missions(db)
    return MissionListResponse(
        total=len(missions),
        missions=[MissionResponse.model_validate(m) for m in missions],
    )


@router.post("", response_model=MissionResponse)
async def create_new_mission(data: MissionCreate, db: AsyncSession = Depends(get_db)):
    """Create a new flight mission."""
    mission = await create_mission(db, data)
    return MissionResponse.model_validate(mission)


@router.get("/{mission_id}", response_model=MissionResponse)
async def get_mission_detail(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Get mission details."""
    mission = await get_mission(db, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    return MissionResponse.model_validate(mission)


@router.post("/{mission_id}/prepare")
async def prepare_mission(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Prepare a mission for execution (upload to dock).

    This sends the flighttask_prepare command to the dock via MQTT.
    """
    mission = await get_mission(db, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    flight_id = str(uuid.uuid4())
    tid = FlightTaskCommands.prepare(
        dock_sn=mission.dock_sn,
        flight_id=flight_id,
        task_type=mission.task_type or 0,
        wayline_file_url=mission.wayline_file or "",
    )

    await update_mission_status(db, mission_id, "ready", flight_id=flight_id)
    return {"message": "Mission prepare command sent", "flight_id": flight_id, "tid": tid}


@router.post("/{mission_id}/execute")
async def execute_mission(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Execute a prepared mission.

    The mission must be prepared first. Sends flighttask_execute to the dock.
    """
    mission = await get_mission(db, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    if not mission.flight_id:
        raise HTTPException(status_code=400, detail="Mission must be prepared first")

    tid = FlightTaskCommands.execute(dock_sn=mission.dock_sn, flight_id=mission.flight_id)
    await update_mission_status(db, mission_id, "executing")
    return {"message": "Mission execute command sent", "tid": tid}


@router.post("/{mission_id}/pause")
async def pause_mission(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Pause the currently executing mission."""
    mission = await get_mission(db, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    tid = FlightTaskCommands.pause(dock_sn=mission.dock_sn)
    await update_mission_status(db, mission_id, "paused")
    return {"message": "Mission pause command sent", "tid": tid}


@router.post("/{mission_id}/resume")
async def resume_mission(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Resume a paused mission."""
    mission = await get_mission(db, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    tid = FlightTaskCommands.resume(dock_sn=mission.dock_sn)
    await update_mission_status(db, mission_id, "executing")
    return {"message": "Mission resume command sent", "tid": tid}


@router.post("/{mission_id}/cancel")
async def cancel_mission(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Cancel a mission."""
    mission = await get_mission(db, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    if mission.flight_id:
        FlightTaskCommands.cancel(dock_sn=mission.dock_sn, flight_ids=[mission.flight_id])
    await update_mission_status(db, mission_id, "cancelled")
    return {"message": "Mission cancelled"}


@router.post("/{mission_id}/rth")
async def return_to_home(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Command drone to return to home (dock)."""
    mission = await get_mission(db, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    tid = FlightTaskCommands.return_home(dock_sn=mission.dock_sn)
    return {"message": "Return to home command sent", "tid": tid}


@router.delete("/{mission_id}")
async def remove_mission(mission_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a mission."""
    success = await delete_mission(db, mission_id)
    if not success:
        raise HTTPException(status_code=404, detail="Mission not found")
    return {"message": "Mission deleted"}
