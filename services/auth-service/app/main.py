"""Main entry point for ComptaScan Auth Service."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from app.api.routes import auth_router, health_router
from app.core.config import settings
from app.events.consumers import start_status_consumer
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from shared.logging import get_logger, setup_logging

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("auth-service")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("auth_service_starting", service=settings.SERVICE_NAME)
    consumer_task = asyncio.create_task(start_status_consumer())
    yield
    consumer_task.cancel()
    logger.info("auth_service_stopping")


app = FastAPI(
    title="ComptaScan Auth Service",
    description="Gestion des identités, JWT RS256, sessions et invitations ComptaScan",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Paramétrable en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router)
app.include_router(auth_router, prefix="/api")

