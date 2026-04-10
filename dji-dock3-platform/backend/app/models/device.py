"""Device and telemetry database models for DJI Dock3 and drones."""

from datetime import datetime
from sqlalchemy import String, Float, Integer, Boolean, DateTime, JSON, Text, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
import enum

from app.database import Base


class DeviceType(str, enum.Enum):
    DOCK = "dock"
    DRONE = "drone"


class DeviceStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class Device(Base):
    """Registered DJI devices (Dock3 and associated drones)."""

    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sn: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True, comment="Serial number")
    name: Mapped[str] = mapped_column(String(128), nullable=False, default="Unnamed Device")
    device_type: Mapped[DeviceType] = mapped_column(SAEnum(DeviceType), nullable=False)
    sub_type: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="DJI device sub type code")
    model: Mapped[str] = mapped_column(String(64), nullable=True, comment="e.g. Dock3, Matrice 4T")
    firmware_version: Mapped[str] = mapped_column(String(32), nullable=True)
    status: Mapped[DeviceStatus] = mapped_column(SAEnum(DeviceStatus), nullable=False, default=DeviceStatus.OFFLINE)

    # Dock-specific fields
    child_sn: Mapped[str] = mapped_column(String(64), nullable=True, comment="Associated drone SN if dock")
    latitude: Mapped[float] = mapped_column(Float, nullable=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=True)
    altitude: Mapped[float] = mapped_column(Float, nullable=True)

    # Metadata
    workspace_id: Mapped[str] = mapped_column(String(64), nullable=True)
    domain: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="0=gateway,2=drone")
    extra: Mapped[dict] = mapped_column(JSON, nullable=True, comment="Additional device properties")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DeviceTelemetry(Base):
    """Latest telemetry (OSD) data for each device."""

    __tablename__ = "device_telemetry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_sn: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # Position
    latitude: Mapped[float] = mapped_column(Float, nullable=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=True)
    altitude: Mapped[float] = mapped_column(Float, nullable=True, comment="Relative altitude")
    height: Mapped[float] = mapped_column(Float, nullable=True, comment="Height above takeoff")

    # Attitude
    heading: Mapped[float] = mapped_column(Float, nullable=True, comment="Heading (yaw) in degrees")
    pitch: Mapped[float] = mapped_column(Float, nullable=True)
    roll: Mapped[float] = mapped_column(Float, nullable=True)

    # Speed
    speed_x: Mapped[float] = mapped_column(Float, nullable=True)
    speed_y: Mapped[float] = mapped_column(Float, nullable=True)
    speed_z: Mapped[float] = mapped_column(Float, nullable=True)
    horizontal_speed: Mapped[float] = mapped_column(Float, nullable=True)
    vertical_speed: Mapped[float] = mapped_column(Float, nullable=True)

    # Battery
    battery_percent: Mapped[int] = mapped_column(Integer, nullable=True)
    battery_voltage: Mapped[int] = mapped_column(Integer, nullable=True, comment="mV")
    battery_temperature: Mapped[float] = mapped_column(Float, nullable=True)

    # Drone state
    flight_mode: Mapped[int] = mapped_column(Integer, nullable=True)
    gear: Mapped[int] = mapped_column(Integer, nullable=True, comment="0=A, 1=P, 2=NAV, etc.")
    is_flying: Mapped[bool] = mapped_column(Boolean, nullable=True, default=False)
    wind_speed: Mapped[float] = mapped_column(Float, nullable=True)
    wind_direction: Mapped[float] = mapped_column(Float, nullable=True)

    # Gimbal
    gimbal_pitch: Mapped[float] = mapped_column(Float, nullable=True)
    gimbal_roll: Mapped[float] = mapped_column(Float, nullable=True)
    gimbal_yaw: Mapped[float] = mapped_column(Float, nullable=True)

    # Dock state
    cover_state: Mapped[int] = mapped_column(Integer, nullable=True, comment="0=closed,1=open,2=half-open")
    putter_state: Mapped[int] = mapped_column(Integer, nullable=True, comment="0=closed,1=open")
    charge_state: Mapped[int] = mapped_column(Integer, nullable=True)
    supplement_light_state: Mapped[int] = mapped_column(Integer, nullable=True)
    temperature: Mapped[float] = mapped_column(Float, nullable=True, comment="Dock internal temperature")
    humidity: Mapped[float] = mapped_column(Float, nullable=True, comment="Dock internal humidity")

    # Full OSD payload
    raw_osd: Mapped[dict] = mapped_column(JSON, nullable=True)

    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
