"""Table outbox_events de cabinet-service (cf. shared.outbox)."""

from app.core.database import Base
from shared.outbox import outbox_model

OutboxEvent = outbox_model(Base)
