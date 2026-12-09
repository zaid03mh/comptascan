"""Routes package for cabinet-service."""

from app.api.routes.cabinets import router as cabinets_router
from app.api.routes.clients import router as clients_router
from app.api.routes.comptables import router as comptables_router
from app.api.routes.health import router as health_router

__all__ = [
    "cabinets_router",
    "comptables_router",
    "clients_router",
    "health_router",
]

