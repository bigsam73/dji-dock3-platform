"""Handler for device online/offline status messages.

Topic: sys/product/{gateway_sn}/status
Payload example:
{
    "tid": "xxx",
    "bid": "xxx",
    "timestamp": 1234567890,
    "data": {
        "online": [
            {
                "sn": "DOCK3_SN",
                "domain": 3,            # 3 = dock
                "type": 144,
                "sub_type": 0,
                "device_secret": "xxx",
                "nonce": "xxx",
                "version": {
                    "firmware": "01.00.0000"
                }
            }
        ]
    }
}
"""

import asyncio
from loguru import logger
from sqlalchemy import select

from app.database import async_session
from app.models.device import Device, DeviceStatus, DeviceType
from app.mqtt.client import mqtt_client
from app.websocket.manager import ws_manager


def handle_device_status(device_sn: str, payload: dict, topic: str):
    """Process device status (online/offline) updates."""
    data = payload.get("data", {})
    tid = payload.get("tid", "")
    bid = payload.get("bid", "")

    # Process online devices
    online_list = data.get("online", [])
    for device_info in online_list:
        sn = device_info.get("sn", "")
        domain = device_info.get("domain", 0)
        device_type_val = device_info.get("type", 0)
        sub_type = device_info.get("sub_type", 0)
        firmware = device_info.get("version", {}).get("firmware", "")

        logger.info("Device ONLINE: sn={}, domain={}, type={}", sn, domain, device_type_val)

        # Determine device type
        dev_type = DeviceType.DOCK if domain in (3,) else DeviceType.DRONE

        # Update device in DB (fire and forget coroutine)
        asyncio.get_event_loop().call_soon_threadsafe(
            asyncio.ensure_future,
            _update_device_status(
                sn=sn,
                status=DeviceStatus.ONLINE,
                device_type=dev_type,
                sub_type=sub_type,
                firmware=firmware,
                parent_sn=device_sn if sn != device_sn else None,
            ),
        )

        # Notify WebSocket clients
        asyncio.get_event_loop().call_soon_threadsafe(
            asyncio.ensure_future,
            ws_manager.broadcast({
                "type": "device_status",
                "data": {"sn": sn, "status": "online", "domain": domain},
            }),
        )

    # Process offline devices
    offline_list = data.get("offline", [])
    for device_info in offline_list:
        sn = device_info.get("sn", "")
        logger.info("Device OFFLINE: sn={}", sn)
        asyncio.get_event_loop().call_soon_threadsafe(
            asyncio.ensure_future,
            _update_device_status(sn=sn, status=DeviceStatus.OFFLINE),
        )
        asyncio.get_event_loop().call_soon_threadsafe(
            asyncio.ensure_future,
            ws_manager.broadcast({
                "type": "device_status",
                "data": {"sn": sn, "status": "offline"},
            }),
        )

    # Send reply to device
    mqtt_client.send_reply(
        device_sn=device_sn,
        topic_type="status",
        tid=tid,
        bid=bid,
        method="update_topo",
        data={},
        result=0,
    )


async def _update_device_status(
    sn: str,
    status: DeviceStatus,
    device_type: DeviceType | None = None,
    sub_type: int | None = None,
    firmware: str | None = None,
    parent_sn: str | None = None,
):
    """Upsert device record in database."""
    async with async_session() as session:
        result = await session.execute(select(Device).where(Device.sn == sn))
        device = result.scalar_one_or_none()

        if device:
            device.status = status
            if firmware:
                device.firmware_version = firmware
            if parent_sn:
                # This is a drone under a dock
                device.child_sn = None  # drones don't have children
        else:
            # Auto-register new device
            model_name = _resolve_model_name(sub_type, device_type)
            device = Device(
                sn=sn,
                name=f"{model_name} ({sn[-6:]})",
                device_type=device_type or DeviceType.DOCK,
                sub_type=sub_type or 0,
                model=model_name,
                firmware_version=firmware or "",
                status=status,
                domain=3 if device_type == DeviceType.DOCK else 0,
            )
            session.add(device)

        # If this is a dock, update child_sn
        if parent_sn and device_type == DeviceType.DRONE:
            parent_result = await session.execute(select(Device).where(Device.sn == parent_sn))
            parent = parent_result.scalar_one_or_none()
            if parent:
                parent.child_sn = sn

        await session.commit()


def _resolve_model_name(sub_type: int | None, device_type: DeviceType | None) -> str:
    """Map DJI device sub_type codes to human-readable model names."""
    dock_models = {
        0: "DJI Dock",
        1: "DJI Dock 2",
        2: "DJI Dock 3",
    }
    drone_models = {
        0: "Unknown Drone",
        1: "Matrice 30",
        2: "Matrice 30T",
        3: "Matrice 3D",
        4: "Matrice 3TD",
        5: "Matrice 4T",
        6: "Matrice 4E",
    }
    if device_type == DeviceType.DOCK:
        return dock_models.get(sub_type, "DJI Dock")
    return drone_models.get(sub_type, "DJI Drone")
