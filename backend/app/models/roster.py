from __future__ import annotations

from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer,
    SmallInteger, String, Text, Time, UniqueConstraint, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_type
from app.models.enums import AssignmentKind, DayStatus, EntrySource, RosterStatus

if TYPE_CHECKING:
    from app.models.brand_process import BrandProcess
    from app.models.conflict import Conflict
    from app.models.employee import Employee


class Roster(TimestampMixin, Base):
    """One roster per calendar month."""

    __tablename__ = "rosters"
    __table_args__ = (
        UniqueConstraint("year", "month", name="uq_rosters_year_month"),
        CheckConstraint("month BETWEEN 1 AND 12", name="month_range"),
        CheckConstraint("year BETWEEN 2000 AND 2100", name="year_range"),
        CheckConstraint(
            "(status = 'PUBLISHED') = (published_at IS NOT NULL)",
            name="published_has_timestamp",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    year: Mapped[int] = mapped_column(SmallInteger)
    month: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[RosterStatus] = mapped_column(
        enum_type(RosterStatus, "roster_status"),
        default=RosterStatus.DRAFT,
        server_default="DRAFT",
    )
    version: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    generated_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    # The settings in force at generation time, so a roster can be explained later.
    settings_snapshot: Mapped[dict | None] = mapped_column(JSONB)

    entries: Mapped[list[RosterEntry]] = relationship(
        back_populates="roster", cascade="all, delete-orphan", passive_deletes=True
    )
    conflicts: Mapped[list[Conflict]] = relationship(
        back_populates="roster", cascade="all, delete-orphan", passive_deletes=True
    )


class RosterEntry(TimestampMixin, Base):
    """Layer 1 - what is this PERSON doing on this DATE? (employee/pod/company views)."""

    __tablename__ = "roster_entries"
    __table_args__ = (
        UniqueConstraint(
            "roster_id", "employee_id", "entry_date",
            name="uq_roster_entries_roster_employee_date",
        ),
        Index("ix_roster_entries_roster_date", "roster_id", "entry_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    roster_id: Mapped[int] = mapped_column(ForeignKey("rosters.id", ondelete="CASCADE"))
    # RESTRICT: people with roster history are deactivated, never hard-deleted.
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="RESTRICT"), index=True
    )
    entry_date: Mapped[date] = mapped_column(Date)
    day_status: Mapped[DayStatus] = mapped_column(enum_type(DayStatus, "day_status"))
    source: Mapped[EntrySource] = mapped_column(
        enum_type(EntrySource, "entry_source"),
        default=EntrySource.AUTO,
        server_default="AUTO",
    )
    # Locked (manual) entries are preserved when the engine repairs the roster.
    is_locked: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    note: Mapped[str | None] = mapped_column(Text)

    roster: Mapped[Roster] = relationship(back_populates="entries")
    employee: Mapped[Employee] = relationship(back_populates="roster_entries")
    assignments: Mapped[list[RosterAssignment]] = relationship(
        back_populates="entry", cascade="all, delete-orphan", passive_deletes=True
    )


class RosterAssignment(TimestampMixin, Base):
    """Layer 2 - which BRAND/PROCESS does a working entry cover? (brand/process views).

    Only entries with day_status = WORKING may have assignments (verified by the
    validator, since it spans two tables).
    """

    __tablename__ = "roster_assignments"
    __table_args__ = (
        UniqueConstraint(
            "entry_id", "brand_process_id",
            name="uq_roster_assignments_entry_brand_process",
        ),
        CheckConstraint(
            "(shift_start IS NULL) = (shift_end IS NULL)", name="shift_both_or_neither"
        ),
        CheckConstraint(
            "shift_start IS NULL OR shift_start < shift_end", name="shift_order"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("roster_entries.id", ondelete="CASCADE")
    )
    brand_process_id: Mapped[int] = mapped_column(
        ForeignKey("brand_processes.id", ondelete="RESTRICT"), index=True
    )
    kind: Mapped[AssignmentKind] = mapped_column(
        enum_type(AssignmentKind, "assignment_kind"),
        default=AssignmentKind.PRIMARY,
        server_default="PRIMARY",
    )
    shift_start: Mapped[time | None] = mapped_column(Time)
    shift_end: Mapped[time | None] = mapped_column(Time)

    entry: Mapped[RosterEntry] = relationship(back_populates="assignments")
    brand_process: Mapped[BrandProcess] = relationship()
