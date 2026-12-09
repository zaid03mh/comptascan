"""Routes package for invoice-service."""

from app.api.routes.factures import router as factures_router
from app.api.routes.health import router as health_router

__all__ = ["factures_router", "health_router"]

