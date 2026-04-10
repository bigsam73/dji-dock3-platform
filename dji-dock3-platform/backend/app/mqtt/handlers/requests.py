"""Handler for device request messages.

Topic: thing/product/{gateway_sn}/requests
Devices send requests to the cloud for:
- config: Request platform configuration
- storage_config_get: Request object storage credentials for upload
- flighttask_resource_get: Request wayline file download URL
- airport_bind_status: Check dock binding status
- airport_organization_get: Get organization info
"""

import time
import uuid
from loguru import logger

from app.config import get_settings
from app.mqtt.client import mqtt_client


def handle_requests(device_sn: str, payload: dict, topic: str):
    """Dispatch device requests and send appropriate replies."""
    method = payload.get("method", "")
    data = payload.get("data", {})
    tid = payload.get("tid", "")
    bid = payload.get("bid", "")

    logger.info("Request from {}: method={}", device_sn, method)

    if method == "storage_config_get":
        _handle_storage_config(device_sn, tid, bid, data)
    elif method == "config":
        _handle_config_request(device_sn, tid, bid, data)
    elif method == "flighttask_resource_get":
        _handle_flighttask_resource(device_sn, tid, bid, data)
    elif method == "airport_bind_status":
        _handle_bind_status(device_sn, tid, bid, data)
    elif method == "airport_organization_get":
        _handle_organization_get(device_sn, tid, bid, data)
    else:
        logger.debug("Unhandled request method: {}", method)
        # Send generic success reply
        mqtt_client.send_reply(
            device_sn=device_sn,
            topic_type="requests",
            tid=tid,
            bid=bid,
            method=method,
            data={},
            result=0,
        )


def _handle_storage_config(device_sn: str, tid: str, bid: str, data: dict):
    """Provide object storage (MinIO/S3) credentials to the device for media upload."""
    settings = get_settings()

    reply_data = {
        "bucket": settings.s3_bucket_name,
        "credentials": {
            "access_key_id": settings.s3_access_key,
            "access_key_secret": settings.s3_secret_key,
            "expire": 3600,
            "security_token": "",
        },
        "endpoint": settings.s3_endpoint,
        "provider": "minio",  # or "aws", "ali"
        "region": settings.s3_region,
        "object_key_prefix": f"media/{device_sn}/",
    }

    mqtt_client.send_reply(
        device_sn=device_sn,
        topic_type="requests",
        tid=tid,
        bid=bid,
        method="storage_config_get",
        data=reply_data,
        result=0,
    )
    logger.info("Sent storage config to {}", device_sn)


def _handle_config_request(device_sn: str, tid: str, bid: str, data: dict):
    """Provide platform configuration to the device."""
    reply_data = {
        "ntp_server_host": "ntp.aliyun.com",
        "app_id": get_settings().dji_app_id,
        "app_key": get_settings().dji_app_key,
        "app_license": get_settings().dji_app_license,
    }

    mqtt_client.send_reply(
        device_sn=device_sn,
        topic_type="requests",
        tid=tid,
        bid=bid,
        method="config",
        data=reply_data,
        result=0,
    )


def _handle_flighttask_resource(device_sn: str, tid: str, bid: str, data: dict):
    """Provide wayline file download URL for a flight task.

    The device requests the wayline KMZ file before executing a mission.
    """
    flight_id = data.get("flight_id", "")
    logger.info("Flight task resource request: flight_id={}", flight_id)

    # In production, look up the mission and return the actual wayline file URL
    reply_data = {
        "file": {
            "url": "",  # Placeholder: fill with actual wayline file URL
            "fingerprint": "",
        }
    }

    mqtt_client.send_reply(
        device_sn=device_sn,
        topic_type="requests",
        tid=tid,
        bid=bid,
        method="flighttask_resource_get",
        data=reply_data,
        result=0,
    )


def _handle_bind_status(device_sn: str, tid: str, bid: str, data: dict):
    """Reply to dock binding status check."""
    mqtt_client.send_reply(
        device_sn=device_sn,
        topic_type="requests",
        tid=tid,
        bid=bid,
        method="airport_bind_status",
        data={"is_bindable": True},
        result=0,
    )


def _handle_organization_get(device_sn: str, tid: str, bid: str, data: dict):
    """Reply with organization information."""
    mqtt_client.send_reply(
        device_sn=device_sn,
        topic_type="requests",
        tid=tid,
        bid=bid,
        method="airport_organization_get",
        data={
            "organization_name": "DJI Dock3 Platform",
            "organization_id": "default-org",
        },
        result=0,
    )
