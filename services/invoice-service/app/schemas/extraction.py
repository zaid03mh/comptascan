"""Pydantic schemas for Extraction."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict

from pydantic import BaseModel, ConfigDict


class ExtractionBase(BaseModel):
    raw_text: str
    confidence_score: float = 0.0
    donnees_extraites: Dict[str, Any] = {}


class ExtractionCreate(ExtractionBase):
    facture_id: uuid.UUID
    cabinet_id: uuid.UUID


class ExtractionRead(ExtractionBase):
    id: uuid.UUID
    facture_id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

