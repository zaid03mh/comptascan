"""Configuration for ocr-service using Pydantic Settings."""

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

    # Stockage des justificatifs : "minio" (Docker / production) ou "local" (dev, tests)
    STORAGE_BACKEND: str = "local"

    # MinIO / S3 Storage
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "factures"
    MINIO_SECURE: bool = False
    LOCAL_STORAGE_PATH: str = "./storage/factures"

    # OCR settings
    # Moteur : "auto" (PaddleOCR s'il est installé, sinon Tesseract), "paddle" ou "tesseract"
    OCR_ENGINE: str = "auto"
    OCR_LANG: str = "fr"
    # Détecteur PaddleOCR léger, adapté à un serveur sans carte graphique ("" = choix par défaut)
    OCR_DET_MODEL: str = "PP-OCRv5_mobile_det"
    # Reconnaissance multilingue (accents français, chiffres) ; "" = choix selon OCR_LANG
    OCR_REC_MODEL: str = "PP-OCRv6_medium_rec"
    OCR_ENABLE_MKLDNN: bool = False
    TESSERACT_LANG: str = "fra+eng"
    USE_GPU: bool = False

    SERVICE_NAME: str = "ocr-service"
    LOG_LEVEL: str = "INFO"


settings = Settings()

