"""Models package for cabinet-service."""

from app.models.cabinet import Cabinet
from app.models.client import Client, StatutClient
from app.models.comptable import Comptable
from app.models.outbox import OutboxEvent

__all__ = ["Base", "Cabinet", "Comptable", "Client", "StatutClient", "OutboxEvent"]

