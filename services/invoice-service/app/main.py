"""Main entry point for ComptaScan Invoice Service."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from app.api.routes import factures_router, health_router
from app.core.config import settings
from app.events.consumers import start_extracted_consumer
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from shared.logging import get_logger, setup_logging

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("invoice-service")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("invoice_service_starting", service=settings.SERVICE_NAME)
    consumer_task = asyncio.create_task(start_extracted_consumer())
    yield
    consumer_task.cancel()
    logger.info("invoice_service_stopping")


app = FastAPI(
    title="ComptaScan Invoice Service",
    description="Gestion des factures, pièces justificatives, validation comptable et exports",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router)
app.include_router(factures_router, prefix="/api")

