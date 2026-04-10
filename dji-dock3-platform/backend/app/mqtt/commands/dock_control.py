"""Dock hardware control commands.

Control Dock3 physical components: cover, putter, charging, reboot, etc.
"""

from loguru import logger

from app.mqtt.client import mqtt_client


class DockControlCommands:
    """Commands for controlling Dock3 hardware."""

    @staticmethod
    def open_cover(dock_sn: str) -> str:
        """Open the dock cover."""
        tid = mqtt_client.send_service(dock_sn, "cover_open", {})
        logger.info("Sent cover_open to {}", dock_sn)
        return tid

    @staticmethod
    def close_cover(dock_sn: str) -> str:
        """Close the dock cover."""
        tid = mqtt_client.send_service(dock_sn, "cover_close", {})
        logger.info("Sent cover_close to {}", dock_sn)
        return tid

    @staticmethod
    def open_putter(dock_sn: str) -> str:
        """Extend the putter (release drone)."""
        tid = mqtt_client.send_service(dock_sn, "putter_open", {})
        logger.info("Sent putter_open to {}", dock_sn)
        return tid

    @staticmethod
    def close_putter(dock_sn: str) -> str:
        """Retract the putter (secure drone)."""
        tid = mqtt_client.send_service(dock_sn, "putter_close", {})
        logger.info("Sent putter_close to {}", dock_sn)
        return tid

    @staticmethod
    def start_charge(dock_sn: str) -> str:
        """Start charging the drone."""
        tid = mqtt_client.send_service(dock_sn, "charge_open", {})
        logger.info("Sent charge_open to {}", dock_sn)
        return tid

    @staticmethod
    def stop_charge(dock_sn: str) -> str:
        """Stop charging the drone."""
        tid = mqtt_client.send_service(dock_sn, "charge_close", {})
        logger.info("Sent charge_close to {}", dock_sn)
        return tid

    @staticmethod
    def reboot(dock_sn: str) -> str:
        """Reboot the dock."""
        tid = mqtt_client.send_service(dock_sn, "device_reboot", {})
        logger.info("Sent device_reboot to {}", dock_sn)
        return tid

    @staticmethod
    def enable_debug_mode(dock_sn: str) -> str:
        """Enable dock debug mode (for maintenance)."""
        tid = mqtt_client.send_service(dock_sn, "debug_mode_open", {})
        logger.info("Sent debug_mode_open to {}", dock_sn)
        return tid

    @staticmethod
    def disable_debug_mode(dock_sn: str) -> str:
        """Disable dock debug mode."""
        tid = mqtt_client.send_service(dock_sn, "debug_mode_close", {})
        logger.info("Sent debug_mode_close to {}", dock_sn)
        return tid

    @staticmethod
    def format_storage(dock_sn: str) -> str:
        """Format the dock/drone storage."""
        tid = mqtt_client.send_service(dock_sn, "device_format", {})
        logger.info("Sent device_format to {}", dock_sn)
        return tid

    @staticmethod
    def set_supplement_light(dock_sn: str, enabled: bool) -> str:
        """Toggle the dock supplement light."""
        data = {"supplement_light_state": 1 if enabled else 0}
        tid = mqtt_client.send_property_set(dock_sn, data)
        logger.info("Set supplement_light to {} for {}", enabled, dock_sn)
        return tid

    @staticmethod
    def set_alarm(dock_sn: str, enabled: bool) -> str:
        """Toggle the dock alarm/siren."""
        method = "alarm_state_switch" if enabled else "alarm_state_switch"
        data = {"action": 1 if enabled else 0}
        tid = mqtt_client.send_service(dock_sn, method, data)
        logger.info("Set alarm to {} for {}", enabled, dock_sn)
        return tid
