from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_type
from app.models.enums import EmploymentStatus

if TYPE_CHECKING:
    from app.models.assignment import EmployeeAssignment
    from app.models.availability import EmployeeAvailability
    from app.models.leave import LeaveRequest
    from app.models.pod import Pod
    from app.models.roster import RosterEntry
    from app.models.user import User


class Employee(TimestampMixin, Base):
    """A person who can be rostered.

    Deliberately NOT stored here (derived instead, so it can never go stale):
      * pod lead      -> pods.lead_employee_id
      * availability  -> computed per date from leave / availability / holidays
    """

    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(20), unique=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30))
    designation: Mapped[str] = mapped_column(String(80))
    pod_id: Mapped[int] = mapped_column(
        ForeignKey("pods.id", ondelete="RESTRICT"), index=True
    )
    employment_status: Mapped[EmploymentStatus] = mapped_column(
        enum_type(EmploymentStatus, "employment_status"),
        default=EmploymentStatus.ACTIVE,
        server_default="ACTIVE",
    )
    joining_date: Mapped[date] = mapped_column(Date)

    pod: Mapped[Pod] = relationship(back_populates="employees", foreign_keys=[pod_id])
    user: Mapped[User | None] = relationship(back_populates="employee", uselist=False)
    assignments: Mapped[list[EmployeeAssignment]] = relationship(
        back_populates="employee", cascade="all, delete-orphan", passive_deletes=True
    )
    availability_rules: Mapped[list[EmployeeAvailability]] = relationship(
        back_populates="employee", cascade="all, delete-orphan", passive_deletes=True
    )
    leave_requests: Mapped[list[LeaveRequest]] = relationship(
        back_populates="employee", cascade="all, delete-orphan", passive_deletes=True
    )
    roster_entries: Mapped[list[RosterEntry]] = relationship(back_populates="employee")
