"""Settings for the cloud monitoring service (environment variables / .env)."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class CloudSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    storage_backend: Literal["dynamodb", "memory"] = "dynamodb"
    aws_region: str = "ap-south-1"
    ddb_endpoint_url: str | None = None  # set for DynamoDB Local; empty on AWS
    ddb_table_farms: str = "agri_farms"
    ddb_table_readings: str = "agri_readings"
    ddb_table_alerts: str = "agri_alerts"
    readings_ttl_days: int = 90

    ingest_max_batch: int = 100
    ingest_max_body_bytes: int = 65536
    ingest_rate_per_minute: int = 120
    device_cache_seconds: int = 60
    node_offline_multiplier: int = 3

    admin_token: str = ""  # empty disables admin endpoints (fail closed)
    log_format: Literal["json", "text"] = "json"
    emf_namespace: str = "AgriMonitor/Ingest"
    service_name: str = "backend"
    service_version: str = "3.0.0"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = []


@lru_cache
def get_settings() -> CloudSettings:
    return CloudSettings()
