from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.brand import Brand
    from app.models.employee import Employee


class Pod(TimestampMixin, Base):
    """An operational team. The lead is stored ONLY here (never duplicated on the employee).

    Business rule enforced in the service layer (Phase 2): the lead must be an
    employee who belongs to this same pod.
    """

    __tablename__ = "pods"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    # employees.pod_id <-> pods.lead_employee_id is a circular reference, so this
    # FK is created with use_alter (added after both tables exist).
    lead_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "employees.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_pods_lead_employee_id_employees",
        )
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    lead: Mapped[Employee | None] = relationship(
        foreign_keys=[lead_employee_id], post_update=True
    )
    employees: Mapped[list[Employee]] = relationship(
        back_populates="pod", foreign_keys="Employee.pod_id"
    )
    brands: Mapped[list[Brand]] = relationship(back_populates="pod")
