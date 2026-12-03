from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, enum_type
from app.models.enums import UserRole

if TYPE_CHECKING:
    from app.models.employee import Employee


class User(TimestampMixin, Base):
    """A login account. POD_LEAD and EMPLOYEE accounts must be linked to an employee."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role = 'OPS_MANAGER' OR employee_id IS NOT NULL",
            name="non_manager_has_employee",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[UserRole] = mapped_column(enum_type(UserRole, "user_role"))
    employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), unique=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    employee: Mapped[Employee | None] = relationship(back_populates="user")
