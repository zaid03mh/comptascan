"""Schemas package for cabinet-service."""

from app.schemas.cabinet import (
    CabinetBase,
    CabinetCreate,
    CabinetRead,
    CabinetUpdate,
)
from app.schemas.client import (
    ClientBase,
    ClientCreate,
    ClientRead,
    ClientStatusUpdate,
    ClientUpdate,
)
from app.schemas.comptable import (
    ComptableBase,
    ComptableCreate,
    ComptableRead,
    ComptableUpdate,
)

__all__ = [
    "CabinetBase",
    "CabinetCreate",
    "CabinetRead",
    "CabinetUpdate",
    "ComptableBase",
    "ComptableCreate",
    "ComptableRead",
    "ComptableUpdate",
    "ClientBase",
    "ClientCreate",
    "ClientRead",
    "ClientUpdate",
    "ClientStatusUpdate",
]

