"""Main entry point for extraction-service worker."""

from __future__ import annotations

import asyncio

from app.config import settings
from app.consumer import ExtractionConsumer
from shared.logging import get_logger, setup_logging

setup_logging(log_level=settings.LOG_LEVEL)
logger = get_logger("extraction-service")


async def main() -> None:
    logger.info("starting_extraction_service_worker")
    consumer = ExtractionConsumer()
    await consumer.start()


if __name__ == "__main__":
    asyncio.run(main())

