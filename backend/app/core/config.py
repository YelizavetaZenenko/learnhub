from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Налаштування застосунку. Значення беруться зі змінних середовища або файлу .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "LearnHub"
    database_url: str = "postgresql+psycopg://learnhub:learnhub@localhost:5432/learnhub"

    jwt_secret: str = "change-me-in-production-0123456789abcdef"
    access_ttl_min: int = 15
    refresh_ttl_days: int = 7

    minio_endpoint: str = "localhost:9000"
    minio_public_endpoint: str = "localhost:9000"
    minio_access_key: str = "learnhub"
    minio_secret_key: str = "learnhub-secret"
    minio_bucket: str = "files"
    minio_secure: bool = False
    file_max_mb: int = 50

    redis_url: str | None = None
    smtp_host: str | None = None
    smtp_port: int = 1025
    mail_from: str = "LearnHub <noreply@learnhub.local>"
    public_url: str = "http://localhost"


@lru_cache
def get_settings() -> Settings:
    return Settings()
