"""Pydantic schemas for DJI Cloud API MQTT message formats."""

from pydantic import BaseModel
from typing import Optional, Any


class MqttMessage(BaseModel):
    """Standard DJI Cloud API MQTT message envelope."""

    tid: str                        # Transaction ID
    bid: str                        # Business ID
    timestamp: int                  # Unix timestamp ms
    gateway: str                    # Gateway device SN
    method: Optional[str] = None    # Service method name
    data: Optional[dict] = None     # Payload


class ServiceReply(BaseModel):
    """Reply message for service invocation."""

    tid: str
    bid: str
    timestamp: int
    method: str
    data: dict = {}
    result: int = 0                 # 0 = success


class StatusMessage(BaseModel):
    """Device online/offline status message."""

    tid: str
    bid: str
    timestamp: int
    gateway: str
    data: dict


class EventMessage(BaseModel):
    """Device event message."""

    tid: str
    bid: str
    timestamp: int
    need_reply: int = 0
    method: str
    data: dict = {}


class PropertySetMessage(BaseModel):
    """Property set command."""

    tid: str
    bid: str
    timestamp: int
    data: dict = {}


class OSDMessage(BaseModel):
    """OSD telemetry message structure."""

    tid: Optional[str] = None
    bid: Optional[str] = None
    timestamp: Optional[int] = None
    gateway: Optional[str] = None
    data: dict = {}


class FlightTaskProgress(BaseModel):
    """Flight task progress event."""

    flight_id: str
    status: str                     # executing, paused, completed, failed
    progress: int = 0              # 0-100
    result: Optional[int] = None
    message: Optional[str] = None


class LivestreamRequest(BaseModel):
    """Request to start/stop livestream."""

    dock_sn: str
    drone_sn: str
    video_id: str = "normal-0"     # normal-0, wide-0, ir-0, zoom-0
    video_quality: int = 0          # 0=auto, 1=smooth, 2=standard, 3=HD
    url_type: int = 0               # 0=agora, 1=RTMP, 2=RTSP, 3=GB28181
    url: Optional[str] = None       # RTMP/RTSP URL


class DRCCommand(BaseModel):
    """Drone Remote Control (DRC) command."""

    dock_sn: str
    drone_sn: str
    x: float = 0                    # Left/right [-1, 1]
    y: float = 0                    # Forward/backward [-1, 1]
    z: float = 0                    # Up/down [-1, 1]
    w: float = 0                    # Yaw rotation [-1, 1]
