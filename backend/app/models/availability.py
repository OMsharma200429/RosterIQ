from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, CheckConstraint, Date, ForeignKey, Index, SmallInteger, Text, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_type
from app.models.enums import AvailabilityKind

if TYPE_CHECKING:
    from app.models.employee import Employee


class EmployeeAvailability(TimestampMixin, Base):
    """Recurring weekly offs and unavailability windows.

    WEEKLY_OFF   : weekday is required. is_mandatory=true  -> a fixed off day that
                   must never be worked (contractual). is_mandatory=false -> a
                   PREFERENCE the engine may move to protect coverage.
                   start_date / end_date optionally limit when the rule applies.
    UNAVAILABLE  : start_date and end_date are required (e.g. training, medical).

    The number of weekly offs each person is *entitled* to per week is a system
    setting, separate from these rows.
    """

    __tablename__ = "employee_availability"
    __table_args__ = (
        CheckConstraint(
            "(kind = 'WEEKLY_OFF' AND weekday IS NOT NULL) OR "
            "(kind = 'UNAVAILABLE' AND weekday IS NULL "
            "AND start_date IS NOT NULL AND end_date IS NOT NULL)",
            name="kind_fields_valid",
        ),
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday_range"),
        CheckConstraint(
            "start_date IS NULL OR end_date IS NULL OR end_date >= start_date",
            name="date_order",
        ),
        # No duplicate open-ended weekly-off rows for the same weekday.
        Index(
            "uq_employee_availability_permanent_weekly_off", "employee_id", "weekday",
            unique=True,
            postgresql_where=text(
                "kind = 'WEEKLY_OFF' AND start_date IS NULL AND end_date IS NULL"
            ),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[AvailabilityKind] = mapped_column(
        enum_type(AvailabilityKind, "availability_kind")
    )
    weekday: Mapped[int | None] = mapped_column(SmallInteger)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_mandatory: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    reason: Mapped[str | None] = mapped_column(Text)

    employee: Mapped[Employee] = relationship(back_populates="availability_rules")
