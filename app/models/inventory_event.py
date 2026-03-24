from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class InventoryEventType(StrEnum):
    RECEIPT = "receipt"
    SHIPMENT_PARTIAL = "shipment_partial"
    SHIPMENT_FULL = "shipment_full"


class InventoryEvent(Base):
    __tablename__ = "inventory_events"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_inventory_events_quantity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usage_id: Mapped[int] = mapped_column(ForeignKey("tag_usages.id"), nullable=False)
    event_type: Mapped[InventoryEventType] = mapped_column(
        Enum(InventoryEventType, name="inventory_event_type"),
        nullable=False,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    usage: Mapped["TagUsage"] = relationship(back_populates="events")
