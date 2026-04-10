"""DRC (Drone Remote Control) commands.

Enables manual real-time control of the drone via the dock.
Must enter DRC mode before sending stick/gimbal commands.
"""

from loguru import logger

from app.mqtt.client import mqtt_client


class DRCCommands:
    """Drone Remote Control mode commands."""

    @staticmethod
    def enter_drc_mode(dock_sn: str, mqtt_broker: str = "", mqtt_username: str = "",
                       mqtt_password: str = "") -> str:
        """Enter DRC (remote control) mode.

        The drone must be airborne before entering DRC mode.
        Once in DRC mode, you can send stick commands for manual flight.

        Args:
            dock_sn: Dock serial number.
            mqtt_broker: MQTT broker address for DRC channel (if separate).
            mqtt_username: DRC MQTT username.
            mqtt_password: DRC MQTT password.
        """
        data = {}
        if mqtt_broker:
            data["mqtt_broker"] = mqtt_broker
            data["mqtt_username"] = mqtt_username
            data["mqtt_password"] = mqtt_password

        tid = mqtt_client.send_service(dock_sn, "drc_mode_enter", data)
        logger.info("Sent drc_mode_enter to {}", dock_sn)
        return tid

    @staticmethod
    def exit_drc_mode(dock_sn: str) -> str:
        """Exit DRC mode and return to autonomous flight."""
        tid = mqtt_client.send_service(dock_sn, "drc_mode_exit", {})
        logger.info("Sent drc_mode_exit to {}", dock_sn)
        return tid

    @staticmethod
    def send_stick_command(dock_sn: str, x: float = 0, y: float = 0,
                           z: float = 0, w: float = 0):
        """Send stick (joystick) control command.

        This should be sent at ~10 Hz for smooth control.

        Args:
            dock_sn: Dock serial number.
            x: Left/Right [-1.0, 1.0]. Positive = right.
            y: Forward/Backward [-1.0, 1.0]. Positive = forward.
            z: Up/Down [-1.0, 1.0]. Positive = up.
            w: Yaw rotation [-1.0, 1.0]. Positive = clockwise.
        """
        data = {
            "x": max(-1.0, min(1.0, x)),
            "y": max(-1.0, min(1.0, y)),
            "z": max(-1.0, min(1.0, z)),
            "w": max(-1.0, min(1.0, w)),
            "seq": 0,  # Sequence number (can increment)
        }
        mqtt_client.send_drc_command(dock_sn, data)

    @staticmethod
    def fly_to_point(dock_sn: str, latitude: float, longitude: float,
                     altitude: float, speed: float = 5.0) -> str:
        """Command drone to fly to a specific point (within DRC or flight control).

        Args:
            dock_sn: Dock serial number.
            latitude: Target latitude.
            longitude: Target longitude.
            altitude: Target altitude (relative, meters).
            speed: Flight speed in m/s.
        """
        data = {
            "max_speed": speed,
            "points": [{
                "latitude": latitude,
                "longitude": longitude,
                "height": altitude,
            }],
        }
        tid = mqtt_client.send_service(dock_sn, "fly_to_point", data)
        logger.info("Sent fly_to_point to {}: lat={}, lon={}, alt={}", dock_sn, latitude, longitude, altitude)
        return tid

    @staticmethod
    def stop_fly_to_point(dock_sn: str) -> str:
        """Stop fly-to-point command."""
        tid = mqtt_client.send_service(dock_sn, "fly_to_point_stop", {})
        logger.info("Sent fly_to_point_stop to {}", dock_sn)
        return tid

    @staticmethod
    def control_gimbal(dock_sn: str, pitch: float = 0, yaw: float = 0,
                       roll: float = 0) -> str:
        """Control the drone gimbal.

        Args:
            pitch: Gimbal pitch angle (-120 to 45 degrees).
            yaw: Gimbal yaw angle (-180 to 180 degrees).
            roll: Gimbal roll angle.
        """
        data = {
            "gimbal_pitch": pitch,
            "gimbal_yaw": yaw,
            "gimbal_roll": roll,
        }
        tid = mqtt_client.send_service(dock_sn, "gimbal_rotate", data)
        logger.info("Sent gimbal_rotate to {}: pitch={}, yaw={}", dock_sn, pitch, yaw)
        return tid

    @staticmethod
    def take_photo(dock_sn: str) -> str:
        """Take a photo with the drone camera."""
        tid = mqtt_client.send_service(dock_sn, "camera_photo_take", {})
        logger.info("Sent camera_photo_take to {}", dock_sn)
        return tid

    @staticmethod
    def start_recording(dock_sn: str) -> str:
        """Start video recording."""
        tid = mqtt_client.send_service(dock_sn, "camera_recording_start", {})
        logger.info("Sent camera_recording_start to {}", dock_sn)
        return tid

    @staticmethod
    def stop_recording(dock_sn: str) -> str:
        """Stop video recording."""
        tid = mqtt_client.send_service(dock_sn, "camera_recording_stop", {})
        logger.info("Sent camera_recording_stop to {}", dock_sn)
        return tid
