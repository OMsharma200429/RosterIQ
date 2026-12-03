from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, CheckConstraint, Date, ForeignKey, Index, Integer, SmallInteger, Text, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.brand_process import BrandProcess


class CoverageRule(TimestampMixin, Base):
    """Day-specific minimum staffing override for a brand_process.

    Exactly one selector is set: a weekday (every Saturday needs 2) OR a
    specific date (31 Dec needs 3). min_staff = 0 means "closed that day".
    Precedence in the engine: specific date > weekday > brand_processes.min_staff.
    """

    __tablename__ = "coverage_rules"
    __table_args__ = (
        CheckConstraint(
            "(weekday IS NOT NULL) <> (specific_date IS NOT NULL)",
            name="exactly_one_selector",
        ),
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday_range"),
        CheckConstraint("min_staff >= 0", name="min_staff_non_negative"),
        # One rule per selector (partial unique indexes, since the other column is NULL).
        Index(
            "uq_coverage_rules_bp_weekday", "brand_process_id", "weekday",
            unique=True, postgresql_where=text("weekday IS NOT NULL"),
        ),
        Index(
            "uq_coverage_rules_bp_date", "brand_process_id", "specific_date",
            unique=True, postgresql_where=text("specific_date IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    brand_process_id: Mapped[int] = mapped_column(
        ForeignKey("brand_processes.id", ondelete="CASCADE")
    )
    weekday: Mapped[int | None] = mapped_column(SmallInteger)
    specific_date: Mapped[date | None] = mapped_column(Date)
    min_staff: Mapped[int] = mapped_column(Integer)
    is_mandatory: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    note: Mapped[str | None] = mapped_column(Text)

    brand_process: Mapped[BrandProcess] = relationship(back_populates="coverage_rules")
