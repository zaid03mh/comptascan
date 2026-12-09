"""Main entry point for ComptaScan Notification Service."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from app.api.deps import _fcm_client, _ws_manager
from app.api.routes import devices_router, health_router, ws_router
from app.config import settings
from app.consumer import NotificationConsumer
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from shared.logging import get_logger, setup_logging

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("notification-service")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("notification_service_starting", service=settings.SERVICE_NAME)
    await _ws_manager.connect_redis()

    consumer = NotificationConsumer(ws_manager=_ws_manager, fcm_client=_fcm_client)
    consumer_task = asyncio.create_task(consumer.start())

    yield

    consumer_task.cancel()
    logger.info("notification_service_stopping")


app = FastAPI(
    title="ComptaScan Notification Service",
    description="Gestion des flux WebSocket temps réel et notifications push FCM",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(devices_router, prefix="/api")
app.include_router(ws_router)

