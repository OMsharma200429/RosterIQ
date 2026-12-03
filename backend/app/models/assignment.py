from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_type
from app.models.enums import AssignmentRole

if TYPE_CHECKING:
    from app.models.brand_process import BrandProcess
    from app.models.employee import Employee


class EmployeeAssignment(TimestampMixin, Base):
    """Who may work which brand_process (many-to-many with attributes).

    Single- vs multi-resource brands are NOT stored: they are derived from the
    number of active PRIMARY assignments across a brand's brand_processes.
    """

    __tablename__ = "employee_assignments"
    __table_args__ = (
        UniqueConstraint(
            "employee_id", "brand_process_id",
            name="uq_employee_assignments_employee_brand_process",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE")
    )
    brand_process_id: Mapped[int] = mapped_column(
        ForeignKey("brand_processes.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[AssignmentRole] = mapped_column(
        enum_type(AssignmentRole, "assignment_role"),
        default=AssignmentRole.PRIMARY,
        server_default="PRIMARY",
    )
    # Lower number = tried first when choosing among backups (deterministic ordering).
    priority: Mapped[int] = mapped_column(Integer, default=100, server_default=text("100"))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    employee: Mapped[Employee] = relationship(back_populates="assignments")
    brand_process: Mapped[BrandProcess] = relationship(back_populates="assignments")
