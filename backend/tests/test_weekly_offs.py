from datetime import date, timedelta
from types import SimpleNamespace

from app.models.enums import DayStatus, ConflictType
from app.services.weekly_offs import weekly_off_conflicts


def make_week(statuses):
    entries = []
    for i, status in enumerate(statuses):
        entries.append(
            SimpleNamespace(
                employee_id=1,
                entry_date=date(2026, 12, 7) + timedelta(days=i),
                day_status=status,
                assignments=[object()] if status == DayStatus.WORKING else [],
                is_locked=False,
                note=None,
            )
        )
    return SimpleNamespace(
        id=1,
        year=2026,
        month=12,
        entries=entries,
    )


def test_missing_weekly_off_creates_mandatory_conflict():
    roster = make_week([DayStatus.WORKING] * 7)

    conflicts = weekly_off_conflicts(roster, 1)

    assert len(conflicts) == 1
    assert conflicts[0].type == ConflictType.WEEKLY_OFF_CONFLICT
    assert conflicts[0].is_mandatory is True
    assert conflicts[0].details["missing"] == 1


def test_safe_not_required_day_becomes_weekly_off():
    statuses = [
        DayStatus.WORKING,
        DayStatus.WORKING,
        DayStatus.NOT_REQUIRED,
        DayStatus.WORKING,
        DayStatus.WORKING,
        DayStatus.WORKING,
        DayStatus.WORKING,
    ]
    roster = make_week(statuses)

    conflicts = weekly_off_conflicts(roster, 1, apply_safe_days=True)

    assert roster.entries[2].day_status == DayStatus.WEEKLY_OFF
    assert roster.entries[2].note == "Weekly off entitlement"
    assert conflicts == []


def test_existing_weekly_off_satisfies_entitlement():
    statuses = [
        DayStatus.WORKING,
        DayStatus.WORKING,
        DayStatus.WEEKLY_OFF,
        DayStatus.WORKING,
        DayStatus.WORKING,
        DayStatus.WORKING,
        DayStatus.WORKING,
    ]
    roster = make_week(statuses)

    conflicts = weekly_off_conflicts(roster, 1)

    assert conflicts == []
from app.models import EmployeeAssignment, SystemSetting, Conflict
from app.models.enums import ConflictType
from app.services.scheduler import generate_month
from sqlalchemy import select
from tests.factories import make_world


def test_generate_month_uses_configured_weekly_off_entitlement(session):
    _, employee, _, _, bp = make_world(session)

    session.add(EmployeeAssignment(
        employee_id=employee.id,
        brand_process_id=bp.id,
    ))
    session.add(SystemSetting(
        key="weekly_offs_per_week",
        value=2,
    ))
    session.flush()

    roster = generate_month(session, 2026, 12)

    assert roster.settings_snapshot["weekly_off_entitlement"] == 2

    conflicts = session.scalars(
        select(Conflict).where(
            Conflict.roster_id == roster.id,
            Conflict.type == ConflictType.WEEKLY_OFF_CONFLICT,
        )
    ).all()

    assert len(conflicts) == 3
    assert all(c.details["required"] == 2 for c in conflicts)
    assert all(c.details["actual"] == 0 for c in conflicts)
