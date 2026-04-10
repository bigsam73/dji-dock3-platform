"""Livestream control commands.

Start/stop live video streaming from the drone cameras through the dock.
Supports RTMP, RTSP, GB28181, and Agora protocols.
"""

from loguru import logger

from app.mqtt.client import mqtt_client


class LivestreamCommands:
    """Commands for controlling drone camera livestream via dock."""

    @staticmethod
    def start(dock_sn: str, drone_sn: str, video_id: str = "normal-0",
              video_quality: int = 0, url_type: int = 1,
              url: str = "") -> str:
        """Start live video streaming.

        Args:
            dock_sn: Dock serial number.
            drone_sn: Drone serial number.
            video_id: Camera video ID.
                - "normal-0": Default camera
                - "wide-0": Wide-angle camera
                - "zoom-0": Zoom camera
                - "ir-0": Infrared camera
            video_quality: 0=auto, 1=smooth, 2=standard, 3=HD.
            url_type: 0=Agora, 1=RTMP, 2=RTSP, 3=GB28181.
            url: Stream URL (required for RTMP/RTSP).

        Returns:
            Transaction ID.
        """
        data = {
            "video_id": f"{drone_sn}/{video_id}",
            "video_quality": video_quality,
            "url_type": url_type,
        }
        if url:
            data["url"] = url

        tid = mqtt_client.send_service(dock_sn, "live_start_push", data)
        logger.info("Sent live_start_push to {}: video_id={}, url_type={}", dock_sn, video_id, url_type)
        return tid

    @staticmethod
    def stop(dock_sn: str, drone_sn: str, video_id: str = "normal-0") -> str:
        """Stop live video streaming.

        Args:
            dock_sn: Dock serial number.
            drone_sn: Drone serial number.
            video_id: Camera video ID to stop.
        """
        data = {
            "video_id": f"{drone_sn}/{video_id}",
        }
        tid = mqtt_client.send_service(dock_sn, "live_stop_push", data)
        logger.info("Sent live_stop_push to {}: video_id={}", dock_sn, video_id)
        return tid

    @staticmethod
    def set_quality(dock_sn: str, drone_sn: str, video_id: str = "normal-0",
                    video_quality: int = 0) -> str:
        """Change stream quality during a live session.

        Args:
            video_quality: 0=auto, 1=smooth, 2=standard, 3=HD.
        """
        data = {
            "video_id": f"{drone_sn}/{video_id}",
            "video_quality": video_quality,
        }
        tid = mqtt_client.send_service(dock_sn, "live_set_quality", data)
        logger.info("Sent live_set_quality to {}: quality={}", dock_sn, video_quality)
        return tid

    @staticmethod
    def set_lens(dock_sn: str, drone_sn: str, video_id: str = "normal-0",
                 video_type: str = "normal") -> str:
        """Switch camera lens.

        Args:
            video_type: 'normal', 'wide', 'zoom', 'ir'.
        """
        data = {
            "video_id": f"{drone_sn}/{video_id}",
            "video_type": video_type,
        }
        tid = mqtt_client.send_service(dock_sn, "live_lens_change", data)
        logger.info("Sent live_lens_change to {}: type={}", dock_sn, video_type)
        return tid
