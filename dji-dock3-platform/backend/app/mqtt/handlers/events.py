"""Handler for device event messages.

Topic: thing/product/{gateway_sn}/events
Events include:
- flighttask_progress: Flight mission execution progress
- file_upload_callback: Media file uploaded
- hms: Health Management System alerts
- device_exit_homing_notify: Drone returned to dock
- flight_areas_sync_progress: Geo-fence sync progress
"""

import asyncio
from loguru import logger
from sqlalchemy import select

from app.database import async_session
from app.models.waypoint import FlightMission
from app.models.media import MediaFile, MediaType
from app.mqtt.client import mqtt_client
from app.websocket.manager import ws_manager
from app.services.webodm_pipeline import auto_process_mission


def handle_events(device_sn: str, payload: dict, topic: str):
    """Dispatch device events to specific handlers."""
    method = payload.get("method", "")
    data = payload.get("data", {})
    tid = payload.get("tid", "")
    bid = payload.get("bid", "")
    need_reply = payload.get("need_reply", 0)

    logger.info("Event from {}: method={}", device_sn, method)

    if method == "flighttask_progress":
        _handle_flight_progress(device_sn, data)
    elif method == "file_upload_callback":
        _handle_file_upload(device_sn, data)
    elif method == "hms":
        _handle_hms(device_sn, data)
    elif method == "device_exit_homing_notify":
        _handle_homing(device_sn, data)
    elif method == "fly_to_point_progress":
        _handle_flyto_progress(device_sn, data)
    elif method == "take_off_to_point_progress":
        _handle_takeoff_progress(device_sn, data)
    else:
        logger.debug("Unhandled event method: {}", method)

    # Broadcast all events to WebSocket
    asyncio.get_event_loop().call_soon_threadsafe(
        asyncio.ensure_future,
        ws_manager.broadcast({
            "type": "event",
            "data": {"device_sn": device_sn, "method": method, "payload": data},
        }),
    )

    # Reply to device if needed
    if need_reply == 1:
        mqtt_client.send_reply(
            device_sn=device_sn,
            topic_type="events",
            tid=tid,
            bid=bid,
            method=method,
            data={},
            result=0,
        )


def _handle_flight_progress(device_sn: str, data: dict):
    """Handle flight task progress updates."""
    output = data.get("output", {})
    flight_id = data.get("flight_id", "")
    status = output.get("status", "")
    progress = output.get("progress", {})
    percent = progress.get("percent", 0)
    current_step = progress.get("current_step", 0)
    result = data.get("result", 0)

    logger.info(
        "Flight progress: flight_id={}, status={}, percent={}%, step={}",
        flight_id, status, percent, current_step,
    )

    # Update mission in database
    asyncio.get_event_loop().call_soon_threadsafe(
        asyncio.ensure_future,
        _update_mission_progress(flight_id, status, percent, result),
    )

    # Auto-trigger WebODM processing when mission completes successfully
    if status == "ok" and flight_id:
        asyncio.get_event_loop().call_soon_threadsafe(
            asyncio.ensure_future,
            _trigger_auto_processing(flight_id, device_sn),
        )


def _handle_file_upload(device_sn: str, data: dict):
    """Handle media file upload completion notification."""
    file_info = data.get("file", {})
    logger.info("File uploaded from {}: {}", device_sn, file_info.get("name", "unknown"))

    asyncio.get_event_loop().call_soon_threadsafe(
        asyncio.ensure_future,
        _save_media_record(device_sn, file_info),
    )


def _handle_hms(device_sn: str, data: dict):
    """Handle Health Management System alerts."""
    hms_list = data.get("list", [])
    for alert in hms_list:
        level = alert.get("level", 0)  # 0=notice, 1=caution, 2=warning
        code = alert.get("code", "")
        module = alert.get("module", 0)
        logger.warning("HMS Alert from {}: level={}, code={}, module={}", device_sn, level, code, module)


def _handle_homing(device_sn: str, data: dict):
    """Handle drone return-to-dock notification."""
    reason = data.get("reason", 0)
    logger.info("Drone homing complete for dock {}: reason={}", device_sn, reason)


def _handle_flyto_progress(device_sn: str, data: dict):
    """Handle fly-to-point progress."""
    result = data.get("result", 0)
    status = data.get("status", "")
    logger.info("FlyTo progress from {}: status={}, result={}", device_sn, status, result)


def _handle_takeoff_progress(device_sn: str, data: dict):
    """Handle take-off-to-point progress."""
    result = data.get("result", 0)
    status = data.get("status", "")
    logger.info("TakeOff progress from {}: status={}, result={}", device_sn, status, result)


async def _update_mission_progress(flight_id: str, status: str, percent: int, result: int):
    """Update flight mission progress in database."""
    if not flight_id:
        return

    status_map = {
        "sent": "uploading",
        "in_progress": "executing",
        "paused": "paused",
        "ok": "completed",
        "failed": "failed",
        "canceled": "cancelled",
        "timeout": "failed",
        "rejected": "failed",
    }

    async with async_session() as session:
        res = await session.execute(
            select(FlightMission).where(FlightMission.flight_id == flight_id)
        )
        mission = res.scalar_one_or_none()
        if mission:
            mapped_status = status_map.get(status, status)
            mission.status = mapped_status
            mission.progress = percent
            if result != 0:
                mission.result_code = result
            await session.commit()


async def _save_media_record(device_sn: str, file_info: dict):
    """Create media file record from upload callback."""
    import uuid

    file_name = file_info.get("name", "unknown")
    file_path = file_info.get("path", "")
    object_key = file_info.get("object_key", file_path)
    file_size = file_info.get("size", 0)

    # Extract metadata from DJI Cloud API callback
    ext_info = file_info.get("ext", {})
    flight_id = ext_info.get("flight_id", "")
    metadata = file_info.get("metadata", {})
    latitude = None
    longitude = None
    altitude = None
    if metadata:
        shoot_pos = metadata.get("shoot_position", {})
        latitude = shoot_pos.get("lat")
        longitude = shoot_pos.get("lng")
        altitude = metadata.get("absolute_altitude")

    # Determine media type from extension
    ext = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
    if ext in ("jpg", "jpeg", "png", "dng", "raw"):
        media_type = MediaType.PHOTO
    elif ext in ("mp4", "mov", "avi"):
        media_type = MediaType.VIDEO
    else:
        media_type = MediaType.PHOTO

    async with async_session() as session:
        media = MediaFile(
            file_id=str(uuid.uuid4()),
            file_name=file_name,
            file_path=object_key or file_path,
            media_type=media_type,
            file_size=file_size,
            drone_sn=device_sn,
            mission_id=flight_id or None,
            latitude=latitude,
            longitude=longitude,
            altitude=altitude,
            is_uploaded=True,
            upload_progress=100,
            exif_data=metadata or None,
        )
        session.add(media)
        await session.commit()


async def _trigger_auto_processing(flight_id: str, device_sn: str):
    """Trigger auto WebODM processing after mission completes.

    Waits a short delay to allow remaining file uploads to finish,
    then triggers the auto_process_mission pipeline.
    """
    # Wait for media uploads to settle (files may still be uploading after mission "ok")
    await asyncio.sleep(30)

    try:
        # Look up the mission to find the mission_id
        async with async_session() as session:
            result = await session.execute(
                select(FlightMission).where(FlightMission.flight_id == flight_id)
            )
            mission = result.scalar_one_or_none()
            mission_id = mission.mission_id if mission else flight_id

        await auto_process_mission(mission_id, drone_sn=device_sn)
    except Exception as e:
        logger.error("Auto-processing trigger failed for flight {}: {}", flight_id, e)
