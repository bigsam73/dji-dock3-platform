"""Device management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.device import DeviceInfo, DeviceOSD, DeviceListResponse, DeviceUpdateRequest, DockStateResponse
from app.services.device_service import (
    get_all_devices,
    get_device_by_sn,
    get_device_telemetry,
    get_online_devices,
    update_device,
    delete_device,
)

router = APIRouter(prefix="/devices", tags=["Devices"])


@router.get("", response_model=DeviceListResponse)
async def list_devices(db: AsyncSession = Depends(get_db)):
    """Get all registered devices (docks and drones)."""
    devices = await get_all_devices(db)
    return DeviceListResponse(
        total=len(devices),
        devices=[DeviceInfo.model_validate(d) for d in devices],
    )


@router.get("/online", response_model=DeviceListResponse)
async def list_online_devices(db: AsyncSession = Depends(get_db)):
    """Get all currently online devices."""
    devices = await get_online_devices(db)
    return DeviceListResponse(
        total=len(devices),
        devices=[DeviceInfo.model_validate(d) for d in devices],
    )


@router.get("/{sn}", response_model=DeviceInfo)
async def get_device(sn: str, db: AsyncSession = Depends(get_db)):
    """Get device details by serial number."""
    device = await get_device_by_sn(db, sn)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {sn} not found")
    return DeviceInfo.model_validate(device)


@router.get("/{sn}/osd", response_model=DeviceOSD)
async def get_device_osd(sn: str, db: AsyncSession = Depends(get_db)):
    """Get latest OSD telemetry for a device."""
    telemetry = await get_device_telemetry(db, sn)
    if not telemetry:
        raise HTTPException(status_code=404, detail=f"No telemetry data for {sn}")
    return DeviceOSD.model_validate(telemetry)


@router.get("/{sn}/dock-state", response_model=DockStateResponse)
async def get_dock_state(sn: str, db: AsyncSession = Depends(get_db)):
    """Get comprehensive dock state including associated drone status."""
    device = await get_device_by_sn(db, sn)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {sn} not found")

    telemetry = await get_device_telemetry(db, sn)

    response = DockStateResponse(
        sn=device.sn,
        name=device.name,
        status=device.status.value if device.status else "offline",
        cover_state=telemetry.cover_state if telemetry else None,
        putter_state=telemetry.putter_state if telemetry else None,
        charge_state=telemetry.charge_state if telemetry else None,
        temperature=telemetry.temperature if telemetry else None,
        humidity=telemetry.humidity if telemetry else None,
        drone_sn=device.child_sn,
    )

    # Get drone status if associated
    if device.child_sn:
        drone = await get_device_by_sn(db, device.child_sn)
        if drone:
            response.drone_status = drone.status.value if drone.status else "offline"
        drone_telem = await get_device_telemetry(db, device.child_sn)
        if drone_telem:
            response.drone_battery = drone_telem.battery_percent
            response.drone_is_flying = drone_telem.is_flying

    return response


@router.put("/{sn}", response_model=DeviceInfo)
async def update_device_info(sn: str, data: DeviceUpdateRequest, db: AsyncSession = Depends(get_db)):
    """Update device name or workspace."""
    device = await update_device(db, sn, **data.model_dump(exclude_unset=True))
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {sn} not found")
    return DeviceInfo.model_validate(device)


@router.delete("/{sn}")
async def remove_device(sn: str, db: AsyncSession = Depends(get_db)):
    """Delete a device from the platform."""
    success = await delete_device(db, sn)
    if not success:
        raise HTTPException(status_code=404, detail=f"Device {sn} not found")
    return {"message": f"Device {sn} deleted"}
