from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Secrets belong in environment variables, never source control."""

    app_name: str = "CivicSync API"
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./civicsync.db"
    jwt_secret: str = Field("replace-this-in-production", min_length=16)
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 24
    cors_origins: list[str] = ["http://localhost:5500", "http://127.0.0.1:5500"]
    trusted_upload_types: list[str] = ["image/jpeg", "image/png", "image/webp", "video/mp4"]
    max_upload_mb: int = 10
    sample_data_label: str = "sample"
    seed_demo_data: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def sqlalchemy_database_url(self) -> str:
        """Accept Render's common postgres URL form while using the psycopg driver."""
        if self.database_url.startswith("postgres://"):
            return self.database_url.replace("postgres://", "postgresql+psycopg://", 1)
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
