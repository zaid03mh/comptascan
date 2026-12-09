"""Configuration for notification-service using Pydantic Settings."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # RabbitMQ
    RABBITMQ_HOST: str = "localhost"
    RABBITMQ_PORT: int = 5672
    RABBITMQ_USER: str = "guest"
    RABBITMQ_PASSWORD: str = "guest"
    RABBITMQ_URL: str | None = None

    @property
    def broker_url(self) -> str:
        if self.RABBITMQ_URL:
            return self.RABBITMQ_URL
        return (
            f"amqp://{self.RABBITMQ_USER}:{self.RABBITMQ_PASSWORD}"
            f"@{self.RABBITMQ_HOST}:{self.RABBITMQ_PORT}/"
        )

    # Redis (pub/sub & sessions)
    REDIS_URL: str = "redis://localhost:6379/0"

    # Firebase Cloud Messaging (FCM)
    FCM_SERVER_KEY: str | None = None
    FCM_CREDENTIALS_PATH: str | None = None
    FCM_ENABLED: bool = True

    # JWT RS256 for WS & API authentication
    JWT_PUBLIC_KEY_PATH: str = "./infra/keys/public.pem"
    JWT_PUBLIC_KEY: str | None = None
    JWT_ALGORITHM: str = "RS256"

    SERVICE_NAME: str = "notification-service"
    LOG_LEVEL: str = "INFO"


settings = Settings()

