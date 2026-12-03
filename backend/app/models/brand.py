from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_type
from app.models.enums import EntityStatus

if TYPE_CHECKING:
    from app.models.brand_process import BrandProcess
    from app.models.holiday import PublicHoliday
    from app.models.pod import Pod


class Brand(TimestampMixin, Base):
    """A D2C client brand. Owned by one pod (employees may still work across pods)."""

    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[EntityStatus] = mapped_column(
        enum_type(EntityStatus, "entity_status"),
        default=EntityStatus.ACTIVE,
        server_default="ACTIVE",
    )
    pod_id: Mapped[int] = mapped_column(
        ForeignKey("pods.id", ondelete="RESTRICT"), index=True
    )

    pod: Mapped[Pod] = relationship(back_populates="brands")
    brand_processes: Mapped[list[BrandProcess]] = relationship(
        back_populates="brand", cascade="all, delete-orphan", passive_deletes=True
    )
    holidays: Mapped[list[PublicHoliday]] = relationship(
        back_populates="brand", cascade="all, delete-orphan", passive_deletes=True
    )
