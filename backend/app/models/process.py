from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Boolean, Integer, SmallInteger, String, Text, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import WEEKDAYS_SQL_ARRAY, Base, TimestampMixin, enum_type
from app.models.enums import EntityStatus

if TYPE_CHECKING:
    from app.models.brand_process import BrandProcess


class Process(TimestampMixin, Base):
    """Global catalogue entry (CS, ACC, RET, NDR, ...).

    The default_* columns only PRE-FILL the form when a process is attached to a
    brand. The real operating calendar and minimum staffing live on
    brand_processes, because the assessment requires them per brand AND process.
    """

    __tablename__ = "processes"
    __table_args__ = (
        CheckConstraint("default_min_staff >= 0", name="default_min_staff_non_negative"),
        CheckConstraint(
            f"default_operating_weekdays <@ {WEEKDAYS_SQL_ARRAY}",
            name="default_weekdays_valid",
        ),
        CheckConstraint(
            "cardinality(default_operating_weekdays) >= 1",
            name="default_weekdays_not_empty",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[EntityStatus] = mapped_column(
        enum_type(EntityStatus, "entity_status"),
        default=EntityStatus.ACTIVE,
        server_default="ACTIVE",
    )
    default_min_staff: Mapped[int] = mapped_column(
        Integer, default=1, server_default=text("1")
    )
    default_operating_weekdays: Mapped[list[int]] = mapped_column(
        ARRAY(SmallInteger),
        default=lambda: [0, 1, 2, 3, 4, 5, 6],
        server_default=text("'{0,1,2,3,4,5,6}'::smallint[]"),
    )
    default_operates_on_public_holidays: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    brand_processes: Mapped[list[BrandProcess]] = relationship(back_populates="process")
