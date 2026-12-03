"""Declarative base, naming convention, shared helpers."""
import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum as SAEnum, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Deterministic constraint names make Alembic migrations stable and make
# database errors readable (the violated constraint is named in the error).
# NOTE: every CHECK and composite UNIQUE in this project is given an explicit name.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Weekday convention used everywhere: 0 = Monday ... 6 = Sunday (Python's date.weekday()).
WEEKDAYS_SQL_ARRAY = "ARRAY[0,1,2,3,4,5,6]::smallint[]"


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


def enum_type(enum_cls: type[enum.Enum], name: str) -> SAEnum:
    """VARCHAR column + CHECK constraint (named ck_<table>_<name>) for a Python Enum."""
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=30,  # fixed headroom: adding enum values never needs an ALTER COLUMN
        validate_strings=True,
        values_callable=lambda e: [m.value for m in e],
    )
