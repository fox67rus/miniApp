"""Application settings loaded from environment variables and optional .env."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Secrets must never be logged."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str = Field(default="", alias="BOT_TOKEN")
    admin_telegram_ids: str = Field(default="", alias="ADMIN_TELEGRAM_IDS")
    webapp_url: str = Field(default="", alias="WEBAPP_URL")
    init_data_max_age_seconds: int = Field(default=3600, alias="INIT_DATA_MAX_AGE_SECONDS")

    database_url: str = Field(
        default="postgresql+asyncpg://miniapp:change-me@localhost:5432/miniapp",
        alias="DATABASE_URL",
    )
    postgres_db: str = Field(default="miniapp", alias="POSTGRES_DB")
    postgres_user: str = Field(default="miniapp", alias="POSTGRES_USER")
    postgres_password: str = Field(default="", alias="POSTGRES_PASSWORD")

    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    domain: str = Field(default="localhost", alias="DOMAIN")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    def parsed_admin_telegram_ids(self) -> list[int]:
        """Return admin Telegram IDs parsed from a comma-separated string."""
        if not self.admin_telegram_ids.strip():
            return []
        return [int(item.strip()) for item in self.admin_telegram_ids.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
