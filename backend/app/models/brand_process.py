from __future__ import annotations

from datetime import time
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, CheckConstraint, ForeignKey, Integer, SmallInteger, Time,
    UniqueConstraint, text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import WEEKDAYS_SQL_ARRAY, Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.assignment import EmployeeAssignment
    from app.models.brand import Brand
    from app.models.coverage_rule import CoverageRule
    from app.models.process import Process


class BrandProcess(TimestampMixin, Base):
    """One process as run for one brand: THE OPERATING CALENDAR lives here.

    operating_weekdays + operates_on_public_holidays express all three
    assessment calendars:
      365-day operations ........ all 7 weekdays,  holidays = true
      daily except holidays ..... all 7 weekdays,  holidays = false
      Sundays & holidays off .... Mon-Sat (0-5),   holidays = false

    min_staff is the default requirement; coverage_rules can override it for a
    weekday or a specific date. An optional shift window (same-day only,
    start < end) enables the shift-overlap checks.

    Replace operating_weekdays with a new list instead of mutating it in place
    (SQLAlchemy does not track in-place changes to ARRAY values).
    """

    __tablename__ = "brand_processes"
    __table_args__ = (
        UniqueConstraint("brand_id", "process_id", name="uq_brand_processes_brand_process"),
        CheckConstraint("min_staff >= 0", name="min_staff_non_negative"),
        CheckConstraint(
            f"operating_weekdays <@ {WEEKDAYS_SQL_ARRAY}", name="weekdays_valid"
        ),
        CheckConstraint("cardinality(operating_weekdays) >= 1", name="weekdays_not_empty"),
        CheckConstraint(
            "(shift_start IS NULL) = (shift_end IS NULL)", name="shift_both_or_neither"
        ),
        CheckConstraint(
            "shift_start IS NULL OR shift_start < shift_end", name="shift_order"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    brand_id: Mapped[int] = mapped_column(
        ForeignKey("brands.id", ondelete="CASCADE"), index=True
    )
    # RESTRICT: a process in use by a brand cannot be deleted (deactivate it instead).
    process_id: Mapped[int] = mapped_column(
        ForeignKey("processes.id", ondelete="RESTRICT"), index=True
    )
    operating_weekdays: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger))
    operates_on_public_holidays: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    min_staff: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
    shift_start: Mapped[time | None] = mapped_column(Time)
    shift_end: Mapped[time | None] = mapped_column(Time)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    brand: Mapped[Brand] = relationship(back_populates="brand_processes")
    process: Mapped[Process] = relationship(back_populates="brand_processes")
    coverage_rules: Mapped[list[CoverageRule]] = relationship(
        back_populates="brand_process", cascade="all, delete-orphan", passive_deletes=True
    )
    assignments: Mapped[list[EmployeeAssignment]] = relationship(
        back_populates="brand_process", cascade="all, delete-orphan", passive_deletes=True
    )
