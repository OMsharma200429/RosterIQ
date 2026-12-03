from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.brand import Brand


class PublicHoliday(TimestampMixin, Base):
    """brand_id NULL = company-wide holiday; otherwise it applies to that brand only.

    Whether a process actually closes on a holiday is decided by
    brand_processes.operates_on_public_holidays.
    """

    __tablename__ = "public_holidays"
    __table_args__ = (
        # PostgreSQL treats NULLs as distinct, so uniqueness needs two partial indexes.
        Index(
            "uq_public_holidays_company_date", "holiday_date",
            unique=True, postgresql_where=text("brand_id IS NULL"),
        ),
        Index(
            "uq_public_holidays_brand_date", "brand_id", "holiday_date",
            unique=True, postgresql_where=text("brand_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    holiday_date: Mapped[date] = mapped_column(Date)
    name: Mapped[str] = mapped_column(String(120))
    brand_id: Mapped[int | None] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"))

    brand: Mapped[Brand | None] = relationship(back_populates="holidays")
