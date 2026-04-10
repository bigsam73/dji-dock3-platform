"""Livestream control API endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.mqtt.commands.livestream import LivestreamCommands

router = APIRouter(prefix="/livestream", tags=["Livestream"])


class LivestreamStartRequest(BaseModel):
    dock_sn: str
    drone_sn: str
    video_id: str = "normal-0"
    video_quality: int = 0
    url_type: int = 1              # Default: RTMP
    url: Optional[str] = None


class LivestreamStopRequest(BaseModel):
    dock_sn: str
    drone_sn: str
    video_id: str = "normal-0"


class LivestreamQualityRequest(BaseModel):
    dock_sn: str
    drone_sn: str
    video_id: str = "normal-0"
    video_quality: int = 0


class LivestreamLensRequest(BaseModel):
    dock_sn: str
    drone_sn: str
    video_id: str = "normal-0"
    video_type: str = "normal"


@router.post("/start")
async def start_livestream(req: LivestreamStartRequest):
    """Start live video streaming from the drone camera.

    url_type values:
    - 0: Agora
    - 1: RTMP (requires url field)
    - 2: RTSP (requires url field)
    - 3: GB28181

    video_id values:
    - normal-0: Default camera
    - wide-0: Wide-angle camera
    - zoom-0: Zoom camera
    - ir-0: Infrared/thermal camera
    """
    if req.url_type in (1, 2) and not req.url:
        raise HTTPException(status_code=400, detail="URL is required for RTMP/RTSP streaming")

    tid = LivestreamCommands.start(
        dock_sn=req.dock_sn,
        drone_sn=req.drone_sn,
        video_id=req.video_id,
        video_quality=req.video_quality,
        url_type=req.url_type,
        url=req.url or "",
    )
    return {"message": "Livestream start command sent", "tid": tid}


@router.post("/stop")
async def stop_livestream(req: LivestreamStopRequest):
    """Stop live video streaming."""
    tid = LivestreamCommands.stop(
        dock_sn=req.dock_sn,
        drone_sn=req.drone_sn,
        video_id=req.video_id,
    )
    return {"message": "Livestream stop command sent", "tid": tid}


@router.post("/quality")
async def set_quality(req: LivestreamQualityRequest):
    """Change stream quality. Values: 0=auto, 1=smooth, 2=standard, 3=HD."""
    tid = LivestreamCommands.set_quality(
        dock_sn=req.dock_sn,
        drone_sn=req.drone_sn,
        video_id=req.video_id,
        video_quality=req.video_quality,
    )
    return {"message": "Quality change command sent", "tid": tid}


@router.post("/lens")
async def change_lens(req: LivestreamLensRequest):
    """Switch camera lens. Types: normal, wide, zoom, ir."""
    tid = LivestreamCommands.set_lens(
        dock_sn=req.dock_sn,
        drone_sn=req.drone_sn,
        video_id=req.video_id,
        video_type=req.video_type,
    )
    return {"message": "Lens change command sent", "tid": tid}
