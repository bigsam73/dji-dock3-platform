"""Handler for OSD (telemetry) and State messages.

OSD Topic: thing/product/{gateway_sn}/osd
- Sent at high frequency (1-2 Hz)
- Contains position, attitude, battery, speed, etc.

State Topic: thing/product/{gateway_sn}/state
- Sent less frequently
- Contains device configuration/property state
"""

import asyncio
from loguru import logger
from sqlalchemy import select

from app.database import async_session
from app.models.device import DeviceTelemetry
from app.websocket.manager import ws_manager


def handle_osd(device_sn: str, payload: dict, topic: str):
    """Process OSD telemetry data from devices.

    The gateway (dock) sends OSD for itself and its child (drone).
    Payload structure:
    {
        "tid": "...",
        "bid": "...",
        "timestamp": ...,
        "data": {
            "<gateway_sn>": { ...dock OSD... },
            "<drone_sn>": { ...drone OSD... }
        }
    }
    """
    data = payload.get("data", {})

    for sn, osd_data in data.items():
        if not isinstance(osd_data, dict):
            continue

        # Parse telemetry from OSD payload
        telemetry = _parse_osd(sn, osd_data)

        # Save to database
        asyncio.get_event_loop().call_soon_threadsafe(
            asyncio.ensure_future,
            _save_telemetry(sn, telemetry, osd_data),
        )

        # Push to WebSocket clients in real-time
        asyncio.get_event_loop().call_soon_threadsafe(
            asyncio.ensure_future,
            ws_manager.broadcast({
                "type": "osd",
                "data": {"device_sn": sn, **telemetry},
            }),
        )


def handle_state(device_sn: str, payload: dict, topic: str):
    """Process device state messages."""
    data = payload.get("data", {})
    tid = payload.get("tid", "")
    bid = payload.get("bid", "")

    logger.debug("State update from {}: {}", device_sn, list(data.keys()))

    # Broadcast state update
    asyncio.get_event_loop().call_soon_threadsafe(
        asyncio.ensure_future,
        ws_manager.broadcast({
            "type": "state",
            "data": {"device_sn": device_sn, "state": data},
        }),
    )


def _parse_osd(sn: str, osd: dict) -> dict:
    """Extract normalized telemetry from raw OSD payload.

    DJI OSD structures differ between docks and drones.
    This normalizes the key fields.
    """
    # Drone OSD fields
    telemetry = {
        "device_sn": sn,
        "latitude": osd.get("latitude"),
        "longitude": osd.get("longitude"),
        "altitude": osd.get("altitude") or osd.get("elevation"),
        "height": osd.get("height"),
        "heading": osd.get("attitude_head") or osd.get("heading"),
        "pitch": osd.get("attitude_pitch"),
        "roll": osd.get("attitude_roll"),
        "horizontal_speed": osd.get("horizontal_speed"),
        "vertical_speed": osd.get("vertical_speed"),
        "battery_percent": _extract_battery(osd),
        "battery_voltage": osd.get("battery", {}).get("voltage") if isinstance(osd.get("battery"), dict) else None,
        "battery_temperature": osd.get("battery", {}).get("temperature") if isinstance(osd.get("battery"), dict) else None,
        "flight_mode": osd.get("mode_code"),
        "is_flying": osd.get("mode_code", 0) not in (0, 12, 14, 15),  # rough check
        "wind_speed": osd.get("wind_speed"),
        "wind_direction": osd.get("wind_direction"),
    }

    # Gimbal
    gimbal = osd.get("gimbal", {})
    if isinstance(gimbal, dict):
        telemetry["gimbal_pitch"] = gimbal.get("gimbal_pitch")
        telemetry["gimbal_roll"] = gimbal.get("gimbal_roll")
        telemetry["gimbal_yaw"] = gimbal.get("gimbal_yaw")

    # Dock-specific fields
    telemetry["cover_state"] = osd.get("cover_state")
    telemetry["putter_state"] = osd.get("putter_state")
    telemetry["charge_state"] = osd.get("drone_charge_state", {}).get("state") if isinstance(osd.get("drone_charge_state"), dict) else osd.get("charge_state")
    telemetry["temperature"] = osd.get("environment_temperature") or osd.get("temperature")
    telemetry["humidity"] = osd.get("environment_humidity") or osd.get("humidity")

    return telemetry


def _extract_battery(osd: dict) -> int | None:
    """Extract battery percentage from various OSD structures."""
    # Drone: battery.capacity_percent
    battery = osd.get("battery")
    if isinstance(battery, dict):
        return battery.get("capacity_percent")
    # Dock: drone_battery_maintenance_info or direct field
    return osd.get("battery_percent") or osd.get("remain_flight_energy")


async def _save_telemetry(sn: str, telemetry: dict, raw_osd: dict):
    """Upsert telemetry record in the database."""
    async with async_session() as session:
        result = await session.execute(
            select(DeviceTelemetry).where(DeviceTelemetry.device_sn == sn)
        )
        record = result.scalar_one_or_none()

        if record:
            for key, value in telemetry.items():
                if value is not None and hasattr(record, key):
                    setattr(record, key, value)
            record.raw_osd = raw_osd
        else:
            record = DeviceTelemetry(
                device_sn=sn,
                raw_osd=raw_osd,
                **{k: v for k, v in telemetry.items() if v is not None and k != "device_sn"},
            )
            session.add(record)

        await session.commit()
