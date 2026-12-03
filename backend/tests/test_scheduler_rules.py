from datetime import date
from types import SimpleNamespace
from app.models.enums import AssignmentRole
from app.services.scheduler import operating, _assignment_sort_key


def test_operating_weekdays_are_zero_based_monday_to_sunday():
    bp = SimpleNamespace(operating_weekdays=[0, 1, 2, 3, 4], operates_on_public_holidays=True)
    assert operating(bp, date(2026, 11, 30), set()) is True  # Monday
    assert operating(bp, date(2026, 12, 6), set()) is False  # Sunday


def test_holiday_closes_process_when_holiday_operation_disabled():
    bp = SimpleNamespace(operating_weekdays=list(range(7)), operates_on_public_holidays=False)
    assert operating(bp, date(2026, 12, 25), {date(2026, 12, 25)}) is False


def test_holiday_does_not_close_process_when_enabled():
    bp = SimpleNamespace(operating_weekdays=list(range(7)), operates_on_public_holidays=True)
    assert operating(bp, date(2026, 12, 25), {date(2026, 12, 25)}) is True


def test_primary_assignment_is_tried_before_higher_priority_backup():
    # A backup can have a numerically lower priority, but it must not displace
    # an eligible primary resource. Priority is considered within each role.
    backup = SimpleNamespace(role=AssignmentRole.BACKUP, priority=1, id=1)
    primary = SimpleNamespace(role=AssignmentRole.PRIMARY, priority=100, id=2)

    ordered = sorted([backup, primary], key=_assignment_sort_key)

    assert ordered == [primary, backup]


def test_assignment_priority_is_deterministic_within_same_role():
    primary_later = SimpleNamespace(role=AssignmentRole.PRIMARY, priority=20, id=2)
    primary_first = SimpleNamespace(role=AssignmentRole.PRIMARY, priority=10, id=3)
    primary_tie = SimpleNamespace(role=AssignmentRole.PRIMARY, priority=10, id=1)

    ordered = sorted(
        [primary_later, primary_first, primary_tie], key=_assignment_sort_key
    )

    assert ordered == [primary_tie, primary_first, primary_later]
