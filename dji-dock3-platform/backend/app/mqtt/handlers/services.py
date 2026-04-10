"""Handler for service reply messages.

Topic: thing/product/{gateway_sn}/services_reply
Received when a device responds to a service command (e.g., flight task, dock control).
"""

import asyncio
from loguru import logger

from app.websocket.manager import ws_manager


def handle_services_reply(device_sn: str, payload: dict, topic: str):
    """Process service reply from device."""
    method = payload.get("method", "")
    tid = payload.get("tid", "")
    data = payload.get("data", {})
    result = data.get("result", payload.get("result", 0))

    logger.info(
        "Service reply from {}: method={}, tid={}, result={}",
        device_sn, method, tid, result,
    )

    # Broadcast to WebSocket for UI feedback
    asyncio.get_event_loop().call_soon_threadsafe(
        asyncio.ensure_future,
        ws_manager.broadcast({
            "type": "service_reply",
            "data": {
                "device_sn": device_sn,
                "method": method,
                "tid": tid,
                "result": result,
                "payload": data,
            },
        }),
    )
