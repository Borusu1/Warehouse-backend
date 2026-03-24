from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class NFCTag(Base):
    __tablename__ = "nfc_tags"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    uid: Mapped[UUID] = mapped_column(Uuid, unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    tag_usages: Mapped[list["TagUsage"]] = relationship(back_populates="tag")
