"""Configuration for auth-service using Pydantic Settings."""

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
    POSTGRES_DB: str = "auth_db"
    DATABASE_URL: str | None = None

    @property
    def async_database_url(self) -> str:
        if self.DATABASE_URL:
            url = self.DATABASE_URL
            if url.startswith("postgresql://"):
                url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
            return url

        # Check which postgres driver is available if default
        try:
            import asyncpg  # noqa: F401
            driver = "postgresql+asyncpg"
        except ImportError:
            driver = "postgresql+psycopg"

        return (
            f"{driver}://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # JWT RS256
    JWT_PRIVATE_KEY_PATH: str = "./infra/keys/private.pem"
    JWT_PUBLIC_KEY_PATH: str = "./infra/keys/public.pem"
    JWT_PRIVATE_KEY: str | None = None
    JWT_PUBLIC_KEY: str | None = None
    JWT_ALGORITHM: str = "RS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    # Cookie du refresh token pour le web (HttpOnly : illisible par JavaScript, donc par une XSS)
    REFRESH_COOKIE_SECURE: bool = True
    INVITATION_TOKEN_EXPIRE_DAYS: int = 7

    # Service info
    SERVICE_NAME: str = "auth-service"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"


settings = Settings()
