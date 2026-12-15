"""Configuration for invoice-service using Pydantic Settings."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    POSTGRES_USER: str = "comptascan"
    POSTGRES_PASSWORD: str = "changeme"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "invoice_db"
    DATABASE_URL: str | None = None

    @property
    def async_database_url(self) -> str:
        if self.DATABASE_URL:
            url = self.DATABASE_URL
            if url.startswith("postgresql://"):
                url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
            return url

        try:
            import asyncpg  # noqa: F401
            driver = "postgresql+asyncpg"
        except ImportError:
            driver = "postgresql+psycopg"

        return (
            f"{driver}://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # Stockage des justificatifs : "minio" (Docker / production) ou "local" (dev, tests)
    STORAGE_BACKEND: str = "local"

    # MinIO / S3 Storage
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "factures"
    MINIO_SECURE: bool = False
    LOCAL_STORAGE_PATH: str = "./storage/factures"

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

    # JWT
    JWT_PUBLIC_KEY_PATH: str = "./infra/keys/public.pem"
    JWT_PUBLIC_KEY: str | None = None
    JWT_ALGORITHM: str = "RS256"

    # Appels inter-services
    CABINET_SERVICE_URL: str = "http://localhost:8002"

    # Téléversement : taille maximale d'une pièce (Mo)
    MAX_UPLOAD_MB: int = 10
    # Au-delà, une facture toujours « reçue » est déclarée en échec (visible et relançable)
    STUCK_AFTER_MINUTES: int = 15

    # Service info
    SERVICE_NAME: str = "invoice-service"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"


settings = Settings()

