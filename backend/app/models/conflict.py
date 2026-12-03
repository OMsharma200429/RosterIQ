from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, String, Text,
    UniqueConstraint, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_type
from app.models.enums import ConflictSeverity, ConflictStatus, ConflictType

if TYPE_CHECKING:
    from app.models.brand_process import BrandProcess
    from app.models.employee import Employee
    from app.models.roster import Roster
    from app.models.user import User


class Conflict(TimestampMixin, Base):
    """A detected scheduling problem.

    fingerprint identifies the same problem across re-validations (e.g.
    "COVERAGE_GAP|bp=12|2026-12-05"), so a re-run updates the existing row and
    keeps any acknowledgement instead of creating duplicates.
    """

    __tablename__ = "conflicts"
    __table_args__ = (
        UniqueConstraint("roster_id", "fingerprint", name="uq_conflicts_roster_fingerprint"),
        # Decision D5: acknowledging requires a non-blank written reason.
        CheckConstraint(
            "status <> 'ACKNOWLEDGED' OR "
            "(ack_reason IS NOT NULL AND length(btrim(ack_reason)) > 0)",
            name="ack_requires_reason",
        ),
        # A preference violation can never be CRITICAL: mandatory rules outrank preferences.
        CheckConstraint(
            "is_mandatory OR severity <> 'CRITICAL'", name="critical_requires_mandatory"
        ),
        Index("ix_conflicts_roster_status", "roster_id", "status"),
        Index("ix_conflicts_roster_date", "roster_id", "conflict_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    roster_id: Mapped[int] = mapped_column(ForeignKey("rosters.id", ondelete="CASCADE"))
    conflict_date: Mapped[date] = mapped_column(Date)
    brand_process_id: Mapped[int | None] = mapped_column(
        ForeignKey("brand_processes.id", ondelete="SET NULL"), index=True
    )
    employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    type: Mapped[ConflictType] = mapped_column(enum_type(ConflictType, "conflict_type"))
    severity: Mapped[ConflictSeverity] = mapped_column(
        enum_type(ConflictSeverity, "conflict_severity")
    )
    is_mandatory: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    message: Mapped[str] = mapped_column(Text)
    details: Mapped[dict | None] = mapped_column(JSONB)            # e.g. required=2, working=1
    suggested_actions: Mapped[list | None] = mapped_column(JSONB)  # backup candidates etc.
    status: Mapped[ConflictStatus] = mapped_column(
        enum_type(ConflictStatus, "conflict_status"),
        default=ConflictStatus.OPEN,
        server_default="OPEN",
    )
    ack_reason: Mapped[str | None] = mapped_column(Text)
    acknowledged_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fingerprint: Mapped[str] = mapped_column(String(200))

    roster: Mapped[Roster] = relationship(back_populates="conflicts")
    brand_process: Mapped[BrandProcess | None] = relationship()
    employee: Mapped[Employee | None] = relationship()
    acknowledged_by: Mapped[User | None] = relationship()
