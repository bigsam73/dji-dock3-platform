"""MQTT client for DJI Cloud API communication.

Manages connection to EMQX broker, handles subscriptions, and dispatches
incoming messages to the appropriate handler based on topic type.
"""

import json
import time
import uuid
import threading
from typing import Callable, Any
from loguru import logger
import paho.mqtt.client as mqtt

from app.config import get_settings
from app.mqtt.topics import DJITopics


class MqttClient:
    """Singleton MQTT client that bridges DJI Dock3 devices and the platform."""

    def __init__(self):
        self._settings = get_settings()
        self._client: mqtt.Client | None = None
        self._connected = False
        self._handlers: dict[str, Callable] = {}
        self._pending_replies: dict[str, Any] = {}  # tid -> asyncio.Future
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    def connect(self):
        """Establish connection to the MQTT broker."""
        self._client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=self._settings.mqtt_client_id,
            protocol=mqtt.MQTTv5,
        )
        self._client.username_pw_set(
            self._settings.mqtt_username,
            self._settings.mqtt_password,
        )

        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message

        logger.info(
            "Connecting to MQTT broker at {}:{}",
            self._settings.mqtt_broker_host,
            self._settings.mqtt_broker_port,
        )
        self._client.connect(
            self._settings.mqtt_broker_host,
            self._settings.mqtt_broker_port,
            keepalive=60,
        )
        self._client.loop_start()

    def disconnect(self):
        """Cleanly disconnect from the MQTT broker."""
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()
            self._connected = False
            logger.info("Disconnected from MQTT broker")

    @property
    def is_connected(self) -> bool:
        return self._connected

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self._connected = True
            logger.info("Connected to MQTT broker successfully")
            # Subscribe to all DJI Cloud API topics
            topics = DJITopics.subscribe_topics()
            for topic, qos in topics:
                client.subscribe(topic, qos=qos)
                logger.debug("Subscribed to {}", topic)
        else:
            logger.error("MQTT connection failed with code: {}", rc)

    def _on_disconnect(self, client, userdata, flags, rc, properties=None):
        self._connected = False
        if rc != 0:
            logger.warning("Unexpected MQTT disconnection (rc={}). Reconnecting...", rc)

    def _on_message(self, client, userdata, msg: mqtt.MQTTMessage):
        """Dispatch incoming messages to registered handlers."""
        topic = msg.topic
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.error("Failed to decode MQTT message on {}: {}", topic, e)
            return

        topic_type = DJITopics.get_topic_type(topic)
        device_sn = DJITopics.extract_sn_from_topic(topic)

        logger.debug("MQTT [{}] from {}: {}", topic_type, device_sn, payload.get("method", ""))

        # Check for pending reply (service invocation result)
        if topic_type == "services_reply":
            tid = payload.get("tid")
            if tid and tid in self._pending_replies:
                with self._lock:
                    self._pending_replies[tid] = payload

        # Dispatch to registered handler
        handler = self._handlers.get(topic_type)
        if handler:
            try:
                handler(device_sn, payload, topic)
            except Exception as e:
                logger.exception("Handler error for topic_type={}: {}", topic_type, e)
        else:
            logger.debug("No handler registered for topic_type={}", topic_type)

    # ------------------------------------------------------------------
    # Handler registration
    # ------------------------------------------------------------------

    def register_handler(self, topic_type: str, handler: Callable):
        """Register a callback for a specific topic type.

        Args:
            topic_type: One of 'status', 'osd', 'state', 'services_reply',
                        'events', 'requests', 'property_set_reply', 'drc_up'.
            handler: Callable(device_sn: str, payload: dict, topic: str).
        """
        self._handlers[topic_type] = handler
        logger.info("Registered MQTT handler for '{}'", topic_type)

    # ------------------------------------------------------------------
    # Publishing
    # ------------------------------------------------------------------

    def publish(self, topic: str, payload: dict, qos: int = 1):
        """Publish a JSON message to an MQTT topic."""
        if not self._client or not self._connected:
            logger.error("Cannot publish: MQTT client not connected")
            return
        self._client.publish(topic, json.dumps(payload), qos=qos)
        logger.debug("Published to {}: {}", topic, payload.get("method", ""))

    def send_service(self, device_sn: str, method: str, data: dict | None = None) -> str:
        """Send a service command to a device.

        Args:
            device_sn: Target device serial number (gateway/dock SN).
            method: DJI Cloud API service method name.
            data: Payload data dict.

        Returns:
            tid (transaction ID) for tracking the reply.
        """
        tid = str(uuid.uuid4())
        bid = str(uuid.uuid4())
        payload = {
            "tid": tid,
            "bid": bid,
            "timestamp": int(time.time() * 1000),
            "method": method,
            "data": data or {},
        }
        topic = DJITopics.SERVICES.format(sn=device_sn)
        self.publish(topic, payload, qos=1)
        # Register pending reply
        with self._lock:
            self._pending_replies[tid] = None
        return tid

    def send_reply(self, device_sn: str, topic_type: str, tid: str, bid: str,
                   method: str, data: dict | None = None, result: int = 0):
        """Send a reply to a device request or event.

        Args:
            device_sn: Device serial number.
            topic_type: 'status', 'events', 'requests'.
            tid: Transaction ID from the original message.
            bid: Business ID from the original message.
            method: Original method name.
            data: Reply data.
            result: Result code (0 = success).
        """
        reply_topics = {
            "status": DJITopics.STATUS_REPLY,
            "events": DJITopics.EVENTS_REPLY,
            "requests": DJITopics.REQUESTS_REPLY,
            "state": DJITopics.STATE_REPLY,
        }
        topic_template = reply_topics.get(topic_type)
        if not topic_template:
            logger.error("Unknown reply topic type: {}", topic_type)
            return

        payload = {
            "tid": tid,
            "bid": bid,
            "timestamp": int(time.time() * 1000),
            "method": method,
            "data": data or {},
            "result": result,
        }
        topic = topic_template.format(sn=device_sn)
        self.publish(topic, payload, qos=1)

    def get_reply(self, tid: str, timeout: float = 10.0) -> dict | None:
        """Poll for a service reply (blocking, for synchronous use)."""
        start = time.time()
        while time.time() - start < timeout:
            with self._lock:
                reply = self._pending_replies.get(tid)
                if reply is not None:
                    del self._pending_replies[tid]
                    return reply
            time.sleep(0.1)
        # Timeout
        with self._lock:
            self._pending_replies.pop(tid, None)
        return None

    def send_property_set(self, device_sn: str, data: dict) -> str:
        """Set device properties."""
        tid = str(uuid.uuid4())
        bid = str(uuid.uuid4())
        payload = {
            "tid": tid,
            "bid": bid,
            "timestamp": int(time.time() * 1000),
            "data": data,
        }
        topic = DJITopics.PROPERTY_SET.format(sn=device_sn)
        self.publish(topic, payload, qos=1)
        return tid

    def send_drc_command(self, device_sn: str, data: dict):
        """Send DRC (Drone Remote Control) stick command."""
        payload = {
            "timestamp": int(time.time() * 1000),
            "data": data,
        }
        topic = DJITopics.DRC_DOWN.format(sn=device_sn)
        self.publish(topic, payload, qos=0)


# Global singleton
mqtt_client = MqttClient()
