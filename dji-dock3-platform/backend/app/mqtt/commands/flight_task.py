"""Flight task commands for DJI Cloud API.

Service methods for managing autonomous flight missions via Dock3.
"""

import uuid
import time
from loguru import logger

from app.mqtt.client import mqtt_client


class FlightTaskCommands:
    """Commands for flight task lifecycle management."""

    @staticmethod
    def prepare(dock_sn: str, flight_id: str, execute_time: int | None = None,
                task_type: int = 0, wayline_file_url: str = "") -> str:
        """Prepare a flight task.

        This is the first step before executing. Uploads the mission plan to the dock.

        Args:
            dock_sn: Dock serial number.
            flight_id: Unique flight task identifier.
            execute_time: Scheduled execution time (Unix timestamp ms). None = immediate.
            task_type: 0=immediate, 1=scheduled.
            wayline_file_url: URL to the KMZ wayline file.

        Returns:
            Transaction ID for tracking the reply.
        """
        data = {
            "flight_id": flight_id,
            "type": task_type,
            "file": {
                "url": wayline_file_url,
                "fingerprint": "",
            },
        }
        if execute_time:
            data["execute_time"] = execute_time

        tid = mqtt_client.send_service(dock_sn, "flighttask_prepare", data)
        logger.info("Sent flighttask_prepare to {}: flight_id={}", dock_sn, flight_id)
        return tid

    @staticmethod
    def execute(dock_sn: str, flight_id: str) -> str:
        """Execute a previously prepared flight task.

        Args:
            dock_sn: Dock serial number.
            flight_id: Flight task ID (must be prepared first).

        Returns:
            Transaction ID.
        """
        data = {"flight_id": flight_id}
        tid = mqtt_client.send_service(dock_sn, "flighttask_execute", data)
        logger.info("Sent flighttask_execute to {}: flight_id={}", dock_sn, flight_id)
        return tid

    @staticmethod
    def cancel(dock_sn: str, flight_ids: list[str]) -> str:
        """Cancel one or more flight tasks.

        Args:
            dock_sn: Dock serial number.
            flight_ids: List of flight task IDs to cancel.
        """
        data = {"flight_ids": flight_ids}
        tid = mqtt_client.send_service(dock_sn, "flighttask_cancel", data)
        logger.info("Sent flighttask_cancel to {}: ids={}", dock_sn, flight_ids)
        return tid

    @staticmethod
    def pause(dock_sn: str) -> str:
        """Pause the currently executing flight task."""
        tid = mqtt_client.send_service(dock_sn, "flighttask_pause", {})
        logger.info("Sent flighttask_pause to {}", dock_sn)
        return tid

    @staticmethod
    def resume(dock_sn: str) -> str:
        """Resume a paused flight task."""
        tid = mqtt_client.send_service(dock_sn, "flighttask_resume", {})
        logger.info("Sent flighttask_resume to {}", dock_sn)
        return tid

    @staticmethod
    def return_home(dock_sn: str) -> str:
        """Command the drone to return to home (dock)."""
        tid = mqtt_client.send_service(dock_sn, "return_home", {})
        logger.info("Sent return_home to {}", dock_sn)
        return tid
