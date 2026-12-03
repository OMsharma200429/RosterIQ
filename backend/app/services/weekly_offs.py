from datetime import date, timedelta
from calendar import monthrange

from app.models import Conflict, SystemSetting
from app.models.enums import (
    ConflictSeverity, ConflictStatus, ConflictType, DayStatus,
)


def weekly_off_entitlement(db):
    setting = db.get(SystemSetting, "weekly_offs_per_week")
    value = setting.value if setting else 1

    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 7:
        raise ValueError("weekly_offs_per_week must be an integer between 0 and 7")
    return value


def full_month_weeks(year, month):
    first = date(year, month, 1)
    last = date(year, month, monthrange(year, month)[1])
    current = first + timedelta(days=(-first.weekday()) % 7)

    while current + timedelta(days=6) <= last:
        yield current, current + timedelta(days=6)
        current += timedelta(days=7)


def weekly_off_conflicts(roster, entitlement, apply_safe_days=False):
    conflicts = []
    entries_by_employee = {}

    for entry in roster.entries:
        entries_by_employee.setdefault(entry.employee_id, {})[entry.entry_date] = entry

    for employee_id, entries in entries_by_employee.items():
        for week_start, week_end in full_month_weeks(roster.year, roster.month):
            week_entries = [
                entries[week_start + timedelta(days=i)] for i in range(7)
                if week_start + timedelta(days=i) in entries
            ]

            # Do not impose an off on employees with no scheduled assignments this week.
            if not any(entry.assignments for entry in week_entries):
                continue

            actual = sum(
                entry.day_status == DayStatus.WEEKLY_OFF
                for entry in week_entries
            )
            missing = max(0, entitlement - actual)

            if missing and apply_safe_days:
                candidates = sorted(
                    (
                        entry for entry in week_entries
                        if entry.day_status == DayStatus.NOT_REQUIRED
                        and not entry.assignments
                        and not entry.is_locked
                    ),
                    key=lambda entry: entry.entry_date,
                )
                for entry in candidates[:missing]:
                    entry.day_status = DayStatus.WEEKLY_OFF
                    entry.note = "Weekly off entitlement"
                actual += min(missing, len(candidates))
                missing = max(0, entitlement - actual)

            if missing:
                conflicts.append(
                    Conflict(
                        roster_id=roster.id,
                        conflict_date=week_start,
                        employee_id=employee_id,
                        type=ConflictType.WEEKLY_OFF_CONFLICT,
                        severity=ConflictSeverity.CRITICAL,
                        is_mandatory=True,
                        message=(
                            f"Employee {employee_id} has {actual} weekly off(s); "
                            f"{entitlement} required for {week_start} to {week_end}"
                        ),
                        details={
                            "week_start": week_start.isoformat(),
                            "week_end": week_end.isoformat(),
                            "required": entitlement,
                            "actual": actual,
                            "missing": missing,
                        },
                        suggested_actions=[
                            "Review the employee's weekly schedule",
                            "Move work only after arranging safe coverage",
                        ],
                        status=ConflictStatus.OPEN,
                        fingerprint=(
                            f"WEEKLY_OFF_ENTITLEMENT|employee={employee_id}|"
                            f"week={week_start.isoformat()}"
                        ),
                    )
                )
    return conflicts
