"""Dock control and DRC (Drone Remote Control) API endpoints."""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional

from app.mqtt.commands.dock_control import DockControlCommands
from app.mqtt.commands.drc import DRCCommands

router = APIRouter(prefix="/control", tags=["Control"])


# ---- Dock hardware control ----

class DockCommandRequest(BaseModel):
    dock_sn: str


class PropertyRequest(BaseModel):
    dock_sn: str
    enabled: bool


@router.post("/dock/cover/open")
async def open_cover(req: DockCommandRequest):
    """Open the dock cover."""
    tid = DockControlCommands.open_cover(req.dock_sn)
    return {"message": "Cover open command sent", "tid": tid}


@router.post("/dock/cover/close")
async def close_cover(req: DockCommandRequest):
    """Close the dock cover."""
    tid = DockControlCommands.close_cover(req.dock_sn)
    return {"message": "Cover close command sent", "tid": tid}


@router.post("/dock/putter/open")
async def open_putter(req: DockCommandRequest):
    """Extend the putter (release drone)."""
    tid = DockControlCommands.open_putter(req.dock_sn)
    return {"message": "Putter open command sent", "tid": tid}


@router.post("/dock/putter/close")
async def close_putter(req: DockCommandRequest):
    """Retract the putter (secure drone)."""
    tid = DockControlCommands.close_putter(req.dock_sn)
    return {"message": "Putter close command sent", "tid": tid}


@router.post("/dock/charge/start")
async def start_charge(req: DockCommandRequest):
    """Start charging the drone."""
    tid = DockControlCommands.start_charge(req.dock_sn)
    return {"message": "Charge start command sent", "tid": tid}


@router.post("/dock/charge/stop")
async def stop_charge(req: DockCommandRequest):
    """Stop charging the drone."""
    tid = DockControlCommands.stop_charge(req.dock_sn)
    return {"message": "Charge stop command sent", "tid": tid}


@router.post("/dock/reboot")
async def reboot_dock(req: DockCommandRequest):
    """Reboot the dock."""
    tid = DockControlCommands.reboot(req.dock_sn)
    return {"message": "Reboot command sent", "tid": tid}


@router.post("/dock/format")
async def format_storage(req: DockCommandRequest):
    """Format the dock/drone storage."""
    tid = DockControlCommands.format_storage(req.dock_sn)
    return {"message": "Format command sent", "tid": tid}


@router.post("/dock/light")
async def toggle_light(req: PropertyRequest):
    """Toggle the dock supplement light."""
    tid = DockControlCommands.set_supplement_light(req.dock_sn, req.enabled)
    return {"message": f"Light {'on' if req.enabled else 'off'} command sent", "tid": tid}


@router.post("/dock/alarm")
async def toggle_alarm(req: PropertyRequest):
    """Toggle the dock alarm/siren."""
    tid = DockControlCommands.set_alarm(req.dock_sn, req.enabled)
    return {"message": f"Alarm {'on' if req.enabled else 'off'} command sent", "tid": tid}


# ---- DRC (Drone Remote Control) ----

class DRCModeRequest(BaseModel):
    dock_sn: str


class StickCommandRequest(BaseModel):
    dock_sn: str
    x: float = Field(default=0, ge=-1.0, le=1.0, description="Left/Right")
    y: float = Field(default=0, ge=-1.0, le=1.0, description="Forward/Backward")
    z: float = Field(default=0, ge=-1.0, le=1.0, description="Up/Down")
    w: float = Field(default=0, ge=-1.0, le=1.0, description="Yaw rotation")


class FlyToRequest(BaseModel):
    dock_sn: str
    latitude: float
    longitude: float
    altitude: float = Field(ge=2.0, le=1500.0)
    speed: float = Field(default=5.0, ge=1.0, le=15.0)


class GimbalRequest(BaseModel):
    dock_sn: str
    pitch: float = Field(default=0, ge=-120.0, le=45.0)
    yaw: float = Field(default=0, ge=-180.0, le=180.0)
    roll: float = 0


@router.post("/drc/enter")
async def enter_drc_mode(req: DRCModeRequest):
    """Enter DRC (Drone Remote Control) mode. Drone must be airborne."""
    tid = DRCCommands.enter_drc_mode(req.dock_sn)
    return {"message": "DRC mode enter command sent", "tid": tid}


@router.post("/drc/exit")
async def exit_drc_mode(req: DRCModeRequest):
    """Exit DRC mode and return to autonomous flight."""
    tid = DRCCommands.exit_drc_mode(req.dock_sn)
    return {"message": "DRC mode exit command sent", "tid": tid}


@router.post("/drc/stick")
async def send_stick(req: StickCommandRequest):
    """Send joystick control command. Should be called at ~10Hz for smooth control."""
    DRCCommands.send_stick_command(
        dock_sn=req.dock_sn,
        x=req.x, y=req.y, z=req.z, w=req.w,
    )
    return {"message": "Stick command sent"}


@router.post("/drc/flyto")
async def fly_to_point(req: FlyToRequest):
    """Command drone to fly to a specific GPS coordinate."""
    tid = DRCCommands.fly_to_point(
        dock_sn=req.dock_sn,
        latitude=req.latitude,
        longitude=req.longitude,
        altitude=req.altitude,
        speed=req.speed,
    )
    return {"message": "Fly to point command sent", "tid": tid}


@router.post("/drc/flyto/stop")
async def stop_fly_to(req: DRCModeRequest):
    """Stop fly-to-point command."""
    tid = DRCCommands.stop_fly_to_point(req.dock_sn)
    return {"message": "Fly to stop command sent", "tid": tid}


@router.post("/drc/gimbal")
async def control_gimbal(req: GimbalRequest):
    """Control drone gimbal angle."""
    tid = DRCCommands.control_gimbal(
        dock_sn=req.dock_sn,
        pitch=req.pitch,
        yaw=req.yaw,
        roll=req.roll,
    )
    return {"message": "Gimbal command sent", "tid": tid}


@router.post("/drc/photo")
async def take_photo(req: DRCModeRequest):
    """Take a photo with the drone camera."""
    tid = DRCCommands.take_photo(req.dock_sn)
    return {"message": "Photo command sent", "tid": tid}


@router.post("/drc/recording/start")
async def start_recording(req: DRCModeRequest):
    """Start video recording."""
    tid = DRCCommands.start_recording(req.dock_sn)
    return {"message": "Recording start command sent", "tid": tid}


@router.post("/drc/recording/stop")
async def stop_recording(req: DRCModeRequest):
    """Stop video recording."""
    tid = DRCCommands.stop_recording(req.dock_sn)
    return {"message": "Recording stop command sent", "tid": tid}
