"""Pydantic schemas for flight mission endpoints."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class WaypointCreate(BaseModel):
    sequence: int
    latitude: float
    longitude: float
    altitude: float = Field(ge=2.0, le=1500.0, description="Relative altitude in meters")
    speed: float = Field(default=5.0, ge=1.0, le=15.0)
    heading: Optional[float] = None
    gimbal_pitch: float = -90.0
    actions: Optional[list[dict]] = None


class MissionCreate(BaseModel):
    name: str
    dock_sn: str
    mission_type: str = "waypoint"
    auto_flight_speed: float = Field(default=5.0, ge=1.0, le=15.0)
    max_flight_speed: float = Field(default=15.0, ge=1.0, le=23.0)
    takeoff_altitude: float = Field(default=50.0, ge=2.0, le=1500.0)
    return_altitude: float = Field(default=50.0, ge=20.0, le=1500.0)
    rth_mode: int = 0
    task_type: int = Field(default=0, description="0=immediate, 1=timed")
    execute_time: Optional[datetime] = None
    waypoints: Optional[list[WaypointCreate]] = None


class MissionResponse(BaseModel):
    mission_id: str
    name: str
    dock_sn: str
    drone_sn: Optional[str] = None
    mission_type: str
    status: str
    auto_flight_speed: Optional[float] = None
    max_flight_speed: Optional[float] = None
    takeoff_altitude: Optional[float] = None
    progress: Optional[int] = 0
    result_code: Optional[int] = None
    result_message: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class MissionExecuteRequest(BaseModel):
    mission_id: str
    flight_id: Optional[str] = None


class MissionListResponse(BaseModel):
    total: int
    missions: list[MissionResponse]
