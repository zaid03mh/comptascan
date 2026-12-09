"""Routes package for notification-service."""

from app.api.routes.devices import router as devices_router
from app.api.routes.health import router as health_router
from app.api.routes.ws import router as ws_router

__all__ = ["devices_router", "ws_router", "health_router"]

