"""Main entry point for ComptaScan Cabinet Service."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from app.api.routes import (
    cabinets_router,
    clients_router,
    comptables_router,
    health_router,
)
from app.core import database as db_module
from app.core.config import settings
from app.models.outbox import OutboxEvent
from fastapi import FastAPI
from shared.http import add_cors
from shared.logging import get_logger, setup_logging
from shared.outbox import relay_forever

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("cabinet-service")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("cabinet_service_starting", service=settings.SERVICE_NAME)
    # Publie en continu les événements enregistrés dans l'outbox
    relay = asyncio.create_task(relay_forever(db_module.async_session_maker, OutboxEvent))
    yield
    relay.cancel()
    logger.info("cabinet_service_stopping")


app = FastAPI(
    title="ComptaScan Cabinet Service",
    description="Gestion des cabinets, comptables, clients et statuts d'accès ComptaScan",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS : origines lues dans CORS_ORIGINS
add_cors(app)

# Routers
app.include_router(health_router)
app.include_router(cabinets_router, prefix="/api")
app.include_router(comptables_router, prefix="/api")
app.include_router(clients_router, prefix="/api")

