from datetime import date
from types import SimpleNamespace
from app.services.scheduler import operating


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
