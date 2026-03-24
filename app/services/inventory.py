from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import InventoryEvent, InventoryEventType, NFCTag, Product, TagUsage


class InventoryError(Exception):
    pass


class ProductNotFoundError(InventoryError):
    pass


class TagUsageNotFoundError(InventoryError):
    pass


class TagAlreadyInUseError(InventoryError):
    pass


class TagUsageClosedError(InventoryError):
    pass


class InvalidMovementQuantityError(InventoryError):
    pass


async def get_tag_by_uid(session: AsyncSession, tag_uid: UUID) -> NFCTag | None:
    result = await session.execute(select(NFCTag).where(NFCTag.uid == tag_uid))
    return result.scalar_one_or_none()


async def get_active_usage_for_tag(session: AsyncSession, tag_id: int) -> TagUsage | None:
    result = await session.execute(
        select(TagUsage).where(
            TagUsage.tag_id == tag_id,
            TagUsage.closed_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def get_usage_by_id(session: AsyncSession, usage_id: int) -> TagUsage | None:
    result = await session.execute(
        select(TagUsage)
        .options(
            selectinload(TagUsage.product),
            selectinload(TagUsage.tag),
            selectinload(TagUsage.events),
        )
        .where(TagUsage.id == usage_id)
    )
    return result.scalar_one_or_none()


async def get_active_usage_by_tag_uid(session: AsyncSession, tag_uid: UUID) -> TagUsage:
    result = await session.execute(
        select(TagUsage)
        .join(TagUsage.tag)
        .options(
            selectinload(TagUsage.product),
            selectinload(TagUsage.tag),
            selectinload(TagUsage.events),
        )
        .where(
            NFCTag.uid == tag_uid,
            TagUsage.closed_at.is_(None),
        )
    )
    usage = result.scalar_one_or_none()
    if usage is None:
        raise TagUsageNotFoundError(f"Active tag usage for {tag_uid} was not found.")
    return usage


async def list_active_tag_usages(session: AsyncSession) -> list[TagUsage]:
    result = await session.execute(
        select(TagUsage)
        .options(
            selectinload(TagUsage.product),
            selectinload(TagUsage.tag),
        )
        .where(TagUsage.closed_at.is_(None))
        .order_by(desc(TagUsage.arrived_at), desc(TagUsage.id))
    )
    return list(result.scalars())


async def get_tag_history(session: AsyncSession, tag_uid: UUID) -> tuple[NFCTag, list[TagUsage]]:
    tag = await get_tag_by_uid(session, tag_uid)
    if tag is None:
        raise TagUsageNotFoundError(f"Tag {tag_uid} was not found.")

    result = await session.execute(
        select(TagUsage)
        .options(
            selectinload(TagUsage.product),
            selectinload(TagUsage.tag),
            selectinload(TagUsage.events),
        )
        .where(TagUsage.tag_id == tag.id)
        .order_by(TagUsage.arrived_at.asc(), TagUsage.id.asc())
    )
    return tag, list(result.scalars())


async def receive_product(
    session: AsyncSession,
    *,
    product_id: int,
    tag_uid: UUID,
    quantity: int,
    arrived_at: datetime | None = None,
    warehouse_location: str | None = None,
    note: str | None = None,
) -> TagUsage:
    if quantity <= 0:
        raise InvalidMovementQuantityError("Receipt quantity must be greater than zero.")

    product = await session.get(Product, product_id)
    if product is None:
        raise ProductNotFoundError(f"Product {product_id} was not found.")

    tag = await get_tag_by_uid(session, tag_uid)
    if tag is None:
        tag = NFCTag(uid=tag_uid)
        session.add(tag)
        await session.flush()

    active_usage = await get_active_usage_for_tag(session, tag.id)
    if active_usage is not None:
        raise TagAlreadyInUseError(f"Tag {tag_uid} already has an active assignment.")

    event_time = arrived_at or datetime.now(UTC)
    usage = TagUsage(
        tag=tag,
        product=product,
        product_name_snapshot=product.name,
        quantity_initial=quantity,
        quantity_current=quantity,
        arrived_at=event_time,
        warehouse_location=warehouse_location,
    )
    product.quantity_on_hand += quantity
    usage.events.append(
        InventoryEvent(
            event_type=InventoryEventType.RECEIPT,
            quantity=quantity,
            occurred_at=event_time,
            note=note,
        )
    )
    session.add(usage)
    await session.flush()
    return usage


async def ship_partial(
    session: AsyncSession,
    *,
    usage_id: int,
    quantity: int,
    occurred_at: datetime | None = None,
    note: str | None = None,
) -> TagUsage:
    usage = await get_usage_by_id(session, usage_id)
    if usage is None:
        raise TagUsageNotFoundError(f"Tag usage {usage_id} was not found.")
    if usage.closed_at is not None:
        raise TagUsageClosedError("Closed tag usage cannot be shipped again.")
    if quantity <= 0 or quantity >= usage.quantity_current:
        raise InvalidMovementQuantityError(
            "Partial shipment quantity must be greater than zero and less than the remaining quantity."
        )
    if usage.product.quantity_on_hand < quantity:
        raise InvalidMovementQuantityError("Shipment quantity exceeds product stock on hand.")

    event_time = occurred_at or datetime.now(UTC)
    usage.quantity_current -= quantity
    usage.product.quantity_on_hand -= quantity
    usage.events.append(
        InventoryEvent(
            event_type=InventoryEventType.SHIPMENT_PARTIAL,
            quantity=quantity,
            occurred_at=event_time,
            note=note,
        )
    )
    await session.flush()
    return usage


async def ship_full(
    session: AsyncSession,
    *,
    usage_id: int,
    occurred_at: datetime | None = None,
    note: str | None = None,
) -> TagUsage:
    usage = await get_usage_by_id(session, usage_id)
    if usage is None:
        raise TagUsageNotFoundError(f"Tag usage {usage_id} was not found.")
    if usage.closed_at is not None or usage.quantity_current == 0:
        raise TagUsageClosedError("Tag usage is already closed.")
    if usage.product.quantity_on_hand < usage.quantity_current:
        raise InvalidMovementQuantityError("Shipment quantity exceeds product stock on hand.")

    event_time = occurred_at or datetime.now(UTC)
    remaining_quantity = usage.quantity_current
    usage.product.quantity_on_hand -= remaining_quantity
    usage.quantity_current = 0
    usage.closed_at = event_time
    usage.events.append(
        InventoryEvent(
            event_type=InventoryEventType.SHIPMENT_FULL,
            quantity=remaining_quantity,
            occurred_at=event_time,
            note=note,
        )
    )
    await session.flush()
    return usage


async def ship_partial_by_tag_uid(
    session: AsyncSession,
    *,
    tag_uid: UUID,
    quantity: int,
    occurred_at: datetime | None = None,
    note: str | None = None,
) -> TagUsage:
    active_usage = await get_active_usage_by_tag_uid(session, tag_uid)
    return await ship_partial(
        session,
        usage_id=active_usage.id,
        quantity=quantity,
        occurred_at=occurred_at,
        note=note,
    )


async def ship_full_by_tag_uid(
    session: AsyncSession,
    *,
    tag_uid: UUID,
    occurred_at: datetime | None = None,
    note: str | None = None,
) -> TagUsage:
    active_usage = await get_active_usage_by_tag_uid(session, tag_uid)
    return await ship_full(
        session,
        usage_id=active_usage.id,
        occurred_at=occurred_at,
        note=note,
    )
