"""DJI Dock3 Control Platform - FastAPI Application Entry Point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import get_settings
from app.database import init_db
from app.api import api_router
from app.mqtt.client import mqtt_client
from app.mqtt.handlers import (
    handle_device_status,
    handle_osd,
    handle_state,
    handle_events,
    handle_services_reply,
    handle_requests,
)
from app.websocket.manager import ws_manager

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup and shutdown."""
    # -- Startup --
    logger.info("Starting DJI Dock3 Control Platform...")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Register MQTT handlers
    mqtt_client.register_handler("status", handle_device_status)
    mqtt_client.register_handler("osd", handle_osd)
    mqtt_client.register_handler("state", handle_state)
    mqtt_client.register_handler("events", handle_events)
    mqtt_client.register_handler("services_reply", handle_services_reply)
    mqtt_client.register_handler("requests", handle_requests)

    # Connect to MQTT broker
    try:
        mqtt_client.connect()
        logger.info("MQTT client connected")
    except Exception as e:
        logger.error("Failed to connect to MQTT broker: {}. Platform will run without MQTT.", e)

    yield

    # -- Shutdown --
    logger.info("Shutting down DJI Dock3 Control Platform...")
    mqtt_client.disconnect()


app = FastAPI(
    title="DJI Dock3 Control Platform",
    description="Cloud platform for controlling DJI Dock3 and associated drones via DJI Cloud API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router)


# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time device telemetry and events."""
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive, receive client messages if any
            data = await websocket.receive_text()
            # Client can send commands via WebSocket too
            logger.debug("WebSocket received: {}", data)
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "mqtt_connected": mqtt_client.is_connected,
        "ws_connections": ws_manager.connection_count,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_env == "development",
    )
