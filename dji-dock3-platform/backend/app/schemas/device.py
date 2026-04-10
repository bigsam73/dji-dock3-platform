"""Pydantic schemas for device-related API endpoints."""

from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class DeviceInfo(BaseModel):
    sn: str
    name: str
    device_type: str
    model: Optional[str] = None
    firmware_version: Optional[str] = None
    status: str = "offline"
    child_sn: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    workspace_id: Optional[str] = None
    domain: int = 0
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DeviceOSD(BaseModel):
    """Real-time OSD (On-Screen Display) telemetry data."""

    device_sn: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    height: Optional[float] = None
    heading: Optional[float] = None
    pitch: Optional[float] = None
    roll: Optional[float] = None
    horizontal_speed: Optional[float] = None
    vertical_speed: Optional[float] = None
    battery_percent: Optional[int] = None
    battery_voltage: Optional[int] = None
    battery_temperature: Optional[float] = None
    flight_mode: Optional[int] = None
    is_flying: Optional[bool] = False
    wind_speed: Optional[float] = None
    gimbal_pitch: Optional[float] = None
    gimbal_yaw: Optional[float] = None
    # Dock specific
    cover_state: Optional[int] = None
    putter_state: Optional[int] = None
    charge_state: Optional[int] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    raw_osd: Optional[dict] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DeviceListResponse(BaseModel):
    total: int
    devices: list[DeviceInfo]


class DeviceUpdateRequest(BaseModel):
    name: Optional[str] = None
    workspace_id: Optional[str] = None


class DockStateResponse(BaseModel):
    """Comprehensive dock state."""

    sn: str
    name: str
    status: str
    cover_state: Optional[int] = None
    putter_state: Optional[int] = None
    charge_state: Optional[int] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    drone_sn: Optional[str] = None
    drone_status: Optional[str] = None
    drone_battery: Optional[int] = None
    drone_is_flying: Optional[bool] = False
