"""Flight mission and waypoint models."""

from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime, JSON, Text, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
import enum

from app.database import Base


class MissionStatus(str, enum.Enum):
    DRAFT = "draft"
    READY = "ready"
    UPLOADING = "uploading"
    EXECUTING = "executing"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MissionType(str, enum.Enum):
    WAYPOINT = "waypoint"           # Wayline mission
    MAPPING_2D = "mapping_2d"       # 2D mapping
    MAPPING_3D = "mapping_3d"       # 3D mapping
    LINEAR = "linear"               # Linear mission


class FlightMission(Base):
    """A scheduled or ad-hoc flight mission."""

    __tablename__ = "flight_missions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    dock_sn: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    drone_sn: Mapped[str] = mapped_column(String(64), nullable=True)
    mission_type: Mapped[MissionType] = mapped_column(SAEnum(MissionType), nullable=False, default=MissionType.WAYPOINT)
    status: Mapped[MissionStatus] = mapped_column(SAEnum(MissionStatus), nullable=False, default=MissionStatus.DRAFT)

    # Flight parameters
    auto_flight_speed: Mapped[float] = mapped_column(Float, nullable=True, default=5.0, comment="m/s")
    max_flight_speed: Mapped[float] = mapped_column(Float, nullable=True, default=15.0, comment="m/s")
    takeoff_altitude: Mapped[float] = mapped_column(Float, nullable=True, default=50.0, comment="meters")
    return_altitude: Mapped[float] = mapped_column(Float, nullable=True, default=50.0, comment="meters")
    rth_mode: Mapped[int] = mapped_column(Integer, nullable=True, default=0, comment="0=smart,1=preset altitude")

    # DJI Cloud API specific
    flight_id: Mapped[str] = mapped_column(String(64), nullable=True, comment="DJI flight task ID")
    wayline_file: Mapped[str] = mapped_column(Text, nullable=True, comment="KMZ wayline file path or URL")
    task_type: Mapped[int] = mapped_column(Integer, nullable=True, default=0, comment="0=immediate,1=timed")
    execute_time: Mapped[datetime] = mapped_column(DateTime, nullable=True, comment="Scheduled execution time")

    # Waypoints stored as JSON array
    waypoints: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Result
    progress: Mapped[int] = mapped_column(Integer, nullable=True, default=0, comment="0-100 percent")
    result_code: Mapped[int] = mapped_column(Integer, nullable=True)
    result_message: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Waypoint(Base):
    """Individual waypoint within a mission (for wayline generation)."""

    __tablename__ = "waypoints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    altitude: Mapped[float] = mapped_column(Float, nullable=False, comment="Relative altitude in meters")
    speed: Mapped[float] = mapped_column(Float, nullable=True, default=5.0)
    heading: Mapped[float] = mapped_column(Float, nullable=True, comment="Drone heading angle")
    gimbal_pitch: Mapped[float] = mapped_column(Float, nullable=True, default=-90.0)

    # Actions at waypoint
    actions: Mapped[dict] = mapped_column(JSON, nullable=True, comment="List of actions at this waypoint")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
