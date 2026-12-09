"""Main entry point for ComptaScan Cabinet Service."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from app.api.routes import (
    cabinets_router,
    clients_router,
    comptables_router,
    health_router,
)
from app.core.config import settings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from shared.logging import get_logger, setup_logging

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("cabinet-service")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("cabinet_service_starting", service=settings.SERVICE_NAME)
    yield
    logger.info("cabinet_service_stopping")


app = FastAPI(
    title="ComptaScan Cabinet Service",
    description="Gestion des cabinets, comptables, clients et statuts d'accès ComptaScan",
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
app.include_router(cabinets_router, prefix="/api")
app.include_router(comptables_router, prefix="/api")
app.include_router(clients_router, prefix="/api")

