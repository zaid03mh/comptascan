"""Repositories package for cabinet-service."""

from app.repositories.cabinet_repository import CabinetRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.comptable_repository import ComptableRepository

__all__ = ["CabinetRepository", "ComptableRepository", "ClientRepository"]

