from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://recon:recon_dev_password@db:5432/recon"
    database_url_sync: str = "postgresql://recon:recon_dev_password@db:5432/recon"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # External APIs
    sam_gov_api_key: str = ""
    mapbox_token: str = ""

    # App
    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Celery
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"

    # Polling intervals (seconds)
    fema_poll_interval: int = 300
    noaa_poll_interval: int = 300
    usgs_poll_interval: int = 300
    sam_poll_interval: int = 900
    usaspending_poll_interval: int = 3600

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
