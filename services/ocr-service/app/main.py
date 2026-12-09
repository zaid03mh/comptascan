"""Main entry point for ocr-service worker."""

from __future__ import annotations

import asyncio

from app.config import settings
from app.consumer import OcrConsumer
from shared.logging import get_logger, setup_logging

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("ocr-service")


async def main() -> None:
    logger.info("starting_ocr_service_worker")
    consumer = OcrConsumer()
    await consumer.start()


if __name__ == "__main__":
    asyncio.run(main())

