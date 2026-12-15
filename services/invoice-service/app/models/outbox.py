"""Table outbox_events d'invoice-service (cf. shared.outbox)."""

from app.core.database import Base
from shared.outbox import outbox_model

OutboxEvent = outbox_model(Base)
