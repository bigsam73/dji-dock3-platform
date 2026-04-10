"""Business logic for device management."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device, DeviceTelemetry, DeviceStatus


async def get_all_devices(db: AsyncSession) -> list[Device]:
    """Get all registered devices."""
    result = await db.execute(select(Device).order_by(Device.updated_at.desc()))
    return list(result.scalars().all())


async def get_device_by_sn(db: AsyncSession, sn: str) -> Device | None:
    """Get a device by serial number."""
    result = await db.execute(select(Device).where(Device.sn == sn))
    return result.scalar_one_or_none()


async def get_device_telemetry(db: AsyncSession, sn: str) -> DeviceTelemetry | None:
    """Get latest telemetry for a device."""
    result = await db.execute(
        select(DeviceTelemetry).where(DeviceTelemetry.device_sn == sn)
    )
    return result.scalar_one_or_none()


async def get_online_devices(db: AsyncSession) -> list[Device]:
    """Get all online devices."""
    result = await db.execute(
        select(Device).where(Device.status == DeviceStatus.ONLINE)
    )
    return list(result.scalars().all())


async def update_device(db: AsyncSession, sn: str, **kwargs) -> Device | None:
    """Update device fields."""
    device = await get_device_by_sn(db, sn)
    if not device:
        return None
    for key, value in kwargs.items():
        if hasattr(device, key) and value is not None:
            setattr(device, key, value)
    await db.commit()
    await db.refresh(device)
    return device


async def delete_device(db: AsyncSession, sn: str) -> bool:
    """Delete a device by SN."""
    device = await get_device_by_sn(db, sn)
    if not device:
        return False
    await db.delete(device)
    await db.commit()
    return True
