"""Main entry point for ComptaScan Invoice Service."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from app.api.routes import factures_router, health_router
from app.core.config import settings
from app.core import database as db_module
from app.events.consumers import start_extracted_consumer
from app.models.outbox import OutboxEvent
from app.services.recovery import mark_stuck_invoices
from fastapi import FastAPI
from shared.http import add_cors
from shared.logging import get_logger, setup_logging
from shared.outbox import relay_forever

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("invoice-service")


def _every(seconds: float, job):
    """Exécute ``job`` au plus une fois toutes les ``seconds`` secondes (appelé à chaque tour)."""
    last = 0.0

    async def tick() -> None:
        nonlocal last
        now = asyncio.get_running_loop().time()
        if now - last >= seconds:
            last = now
            await job()

    return tick


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("invoice_service_starting", service=settings.SERVICE_NAME)
    async def check_stuck() -> None:
        async with db_module.async_session_maker() as session:
            await mark_stuck_invoices(session, settings.STUCK_AFTER_MINUTES)

    tasks = [
        asyncio.create_task(start_extracted_consumer()),
        # Publie les événements enregistrés dans l'outbox ; vérifie aussi les factures bloquées
        asyncio.create_task(
            relay_forever(db_module.async_session_maker, OutboxEvent, on_tick=_every(30, check_stuck))
        ),
    ]
    yield
    for task in tasks:
        task.cancel()
    logger.info("invoice_service_stopping")


app = FastAPI(
    title="ComptaScan Invoice Service",
    description="Gestion des factures, pièces justificatives, validation comptable et exports",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS : origines lues dans CORS_ORIGINS
add_cors(app)

# Routers
app.include_router(health_router)
app.include_router(factures_router, prefix="/api")

