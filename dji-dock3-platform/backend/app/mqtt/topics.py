"""DJI Cloud API MQTT topic definitions.

Topic structure follows the DJI Cloud API specification:
- sys/product/{gateway_sn}/status          -> Device online/offline
- thing/product/{gateway_sn}/osd           -> OSD telemetry data
- thing/product/{gateway_sn}/state         -> Device state properties
- thing/product/{gateway_sn}/services      -> Service invocation (cloud -> device)
- thing/product/{gateway_sn}/services_reply -> Service response (device -> cloud)
- thing/product/{gateway_sn}/events        -> Device events
- thing/product/{gateway_sn}/requests      -> Device requests to cloud
"""


class DJITopics:
    """DJI Cloud API MQTT topic builder and patterns."""

    # ---- Subscribe patterns (from device to cloud) ----
    # Use '+' as wildcard for device SN when subscribing

    # Status: device online/offline
    STATUS = "sys/product/{sn}/status"
    STATUS_WILDCARD = "sys/product/+/status"

    # OSD: real-time telemetry
    OSD = "thing/product/{sn}/osd"
    OSD_WILDCARD = "thing/product/+/osd"

    # State: device state properties
    STATE = "thing/product/{sn}/state"
    STATE_WILDCARD = "thing/product/+/state"

    # Service reply: response to commands sent to device
    SERVICES_REPLY = "thing/product/{sn}/services_reply"
    SERVICES_REPLY_WILDCARD = "thing/product/+/services_reply"

    # Events: device-initiated events (flight progress, file upload, etc.)
    EVENTS = "thing/product/{sn}/events"
    EVENTS_WILDCARD = "thing/product/+/events"

    # Requests: device requests (config, upload credentials, etc.)
    REQUESTS = "thing/product/{sn}/requests"
    REQUESTS_WILDCARD = "thing/product/+/requests"

    # ---- Publish topics (from cloud to device) ----

    # Status reply
    STATUS_REPLY = "sys/product/{sn}/status_reply"

    # Services: send commands to device
    SERVICES = "thing/product/{sn}/services"

    # State reply
    STATE_REPLY = "thing/product/{sn}/state_reply"

    # Events reply
    EVENTS_REPLY = "thing/product/{sn}/events_reply"

    # Requests reply
    REQUESTS_REPLY = "thing/product/{sn}/requests_reply"

    # Property set: configure device properties
    PROPERTY_SET = "thing/product/{sn}/property/set"
    PROPERTY_SET_REPLY = "thing/product/{sn}/property/set_reply"
    PROPERTY_SET_REPLY_WILDCARD = "thing/product/+/property/set_reply"

    # DRC (Drone Remote Control)
    DRC_UP = "thing/product/{sn}/drc/up"
    DRC_UP_WILDCARD = "thing/product/+/drc/up"
    DRC_DOWN = "thing/product/{sn}/drc/down"

    @classmethod
    def subscribe_topics(cls) -> list[tuple[str, int]]:
        """Return list of (topic, qos) tuples for subscribing to all device messages."""
        return [
            (cls.STATUS_WILDCARD, 1),
            (cls.OSD_WILDCARD, 0),
            (cls.STATE_WILDCARD, 1),
            (cls.SERVICES_REPLY_WILDCARD, 1),
            (cls.EVENTS_WILDCARD, 1),
            (cls.REQUESTS_WILDCARD, 1),
            (cls.PROPERTY_SET_REPLY_WILDCARD, 0),
            (cls.DRC_UP_WILDCARD, 0),
        ]

    @classmethod
    def extract_sn_from_topic(cls, topic: str) -> str | None:
        """Extract the device serial number from a topic string."""
        parts = topic.split("/")
        if len(parts) >= 3:
            return parts[2]  # sys/product/{sn}/... or thing/product/{sn}/...
        return None

    @classmethod
    def get_topic_type(cls, topic: str) -> str:
        """Identify topic type from the topic string."""
        if "/status" in topic and "/status_reply" not in topic:
            return "status"
        elif "/osd" in topic:
            return "osd"
        elif "/state" in topic and "/state_reply" not in topic:
            return "state"
        elif "/services_reply" in topic:
            return "services_reply"
        elif "/events" in topic and "/events_reply" not in topic:
            return "events"
        elif "/requests" in topic and "/requests_reply" not in topic:
            return "requests"
        elif "/property/set_reply" in topic:
            return "property_set_reply"
        elif "/drc/up" in topic:
            return "drc_up"
        return "unknown"
