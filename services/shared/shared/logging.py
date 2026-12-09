"""JSON structured logging with structlog, falling back to standard library logging."""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

try:
    import structlog

    def setup_logging(*, log_level: str = "INFO") -> None:
        """Configure structlog for JSON output."""
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(
                getattr(logging, log_level.upper(), logging.INFO),
            ),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
            cache_logger_on_first_use=True,
        )

    def get_logger(name: str | None = None) -> Any:
        """Return a bound structlog logger, optionally scoped to *name*."""
        log = structlog.get_logger()
        if name:
            log = log.bind(logger=name)
        return log

except ImportError:
    class _FallbackLogger:
        def __init__(self, logger: logging.Logger) -> None:
            self._logger = logger

        def bind(self, **kwargs: Any) -> "_FallbackLogger":
            return self

        def info(self, msg: str, **kwargs: Any) -> None:
            extra_str = (" " + json.dumps(kwargs, default=str)) if kwargs else ""
            self._logger.info(f"{msg}{extra_str}")

        def warning(self, msg: str, **kwargs: Any) -> None:
            extra_str = (" " + json.dumps(kwargs, default=str)) if kwargs else ""
            self._logger.warning(f"{msg}{extra_str}")

        def error(self, msg: str, **kwargs: Any) -> None:
            extra_str = (" " + json.dumps(kwargs, default=str)) if kwargs else ""
            self._logger.error(f"{msg}{extra_str}")

        def debug(self, msg: str, **kwargs: Any) -> None:
            extra_str = (" " + json.dumps(kwargs, default=str)) if kwargs else ""
            self._logger.debug(f"{msg}{extra_str}")

    def setup_logging(*, log_level: str = "INFO") -> None:
        logging.basicConfig(
            level=getattr(logging, log_level.upper(), logging.INFO),
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            stream=sys.stdout,
        )

    def get_logger(name: str | None = None) -> Any:
        std_log = logging.getLogger(name or "comptascan")
        return _FallbackLogger(std_log)
