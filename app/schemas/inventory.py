from datetime import datetime
from uuid import UUID

from pydantic import AliasPath, BaseModel, ConfigDict, Field

from app.models import InventoryEventType


class ReceiptCreate(BaseModel):
    product_id: int
    tag_uid: UUID
    quantity: int = Field(gt=0)
    arrived_at: datetime | None = None
    warehouse_location: str | None = Field(default=None, max_length=255)
    note: str | None = None


class PartialShipmentCreate(BaseModel):
    quantity: int = Field(gt=0)
    occurred_at: datetime | None = None
    note: str | None = None


class FullShipmentCreate(BaseModel):
    occurred_at: datetime | None = None
    note: str | None = None


class InventoryEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: InventoryEventType
    quantity: int
    occurred_at: datetime
    note: str | None


class TagUsageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tag_uid: UUID = Field(validation_alias=AliasPath("tag", "uid"))
    product_id: int
    product_name_snapshot: str
    quantity_initial: int
    quantity_current: int
    arrived_at: datetime
    warehouse_location: str | None
    closed_at: datetime | None
    events: list[InventoryEventRead] = Field(default_factory=list)


class ActiveTagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tag_uid: UUID = Field(validation_alias=AliasPath("tag", "uid"))
    product_id: int
    product_name_snapshot: str
    quantity_initial: int
    quantity_current: int
    arrived_at: datetime
    warehouse_location: str | None


class TagHistoryRead(BaseModel):
    tag_uid: UUID
    usages: list[TagUsageRead]
