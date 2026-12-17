from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application configuration
    app_name: str = "email-service-api"
    app_env: Literal["local", "development", "production"] = "local"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Database credentials
    db_user: str = Field(min_length=1)
    db_password: SecretStr
    db_host: str = Field(default="localhost", min_length=1)
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = Field(min_length=1)

    # Database connection pool
    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=10, ge=0)
    db_pool_timeout: int = Field(default=30, gt=0)
    db_pool_recycle: int = Field(default=1800, gt=0)

    # Database retry configuration
    db_retry_attempts: int = Field(default=3, ge=1, le=3)
    db_retry_min_seconds: float = Field(default=1, gt=0)
    db_retry_max_seconds: float = Field(default=4, gt=0)
    db_retry_multiplier: float = Field(default=1, gt=0)

    # AI and confirmed-commit retry configuration
    ai_retry_attempts: int = Field(default=3, ge=1, le=3)
    db_commit_retry_attempts: int = Field(default=3, ge=1, le=3)
    max_refinement_count: int = Field(default=3, ge=1, le=3)

    @model_validator(mode="after")
    def validate_retry_bounds(self) -> "Settings":
        """Require retry maximum to be at least the retry minimum."""
        if self.db_retry_max_seconds < self.db_retry_min_seconds:
            raise ValueError(
                "DB_RETRY_MAX_SECONDS must be greater than or equal "
                "to DB_RETRY_MIN_SECONDS"
            )
        return self

    # AI provider configuration
    openai_api_key: SecretStr
    openai_model: str = Field(min_length=1)


settings = Settings()  # type: ignore[call-arg]
