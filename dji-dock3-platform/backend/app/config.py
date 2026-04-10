"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Global application settings loaded from environment variables."""

    # Server
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_env: str = "development"
    secret_key: str = "change-me-in-production"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/dji_dock3"

    # MQTT Broker (EMQX)
    mqtt_broker_host: str = "localhost"
    mqtt_broker_port: int = 1883
    mqtt_username: str = "admin"
    mqtt_password: str = "public"
    mqtt_client_id: str = "dji-dock3-platform"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Object Storage (MinIO / S3)
    s3_endpoint: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket_name: str = "dji-media"
    s3_region: str = "us-east-1"

    # DJI Cloud API
    dji_app_id: str = ""
    dji_app_key: str = ""
    dji_app_license: str = ""

    # WebODM
    webodm_url: str = "http://localhost:8001"
    webodm_username: str = "admin"
    webodm_password: str = "admin"
    webodm_auto_process: bool = True  # Auto-trigger processing on mission completion
    webodm_default_options: str = "[]"  # JSON string of default processing options

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
