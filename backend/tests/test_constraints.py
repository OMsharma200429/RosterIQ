"""Every business rule that is enforced by the DATABASE (not just application code).
Each negative test names the exact constraint that must fire."""
from datetime import date, datetime, time, timezone

import pytest
from sqlalchemy import text

from app.models import (
    Conflict, CoverageRule, EmployeeAssignment, EmployeeAvailability, LeaveRequest,
    Pod, PublicHoliday, Roster, RosterAssignment, User,
)
from app.models.enums import (
    AvailabilityKind, ConflictSeverity, ConflictStatus, ConflictType, LeaveStatus,
    RosterStatus, UserRole,
)
from tests.conftest import violates
from tests.factories import (
    make_brand, make_brand_process, make_employee, make_entry, make_pod, make_process,
    make_roster, make_world,
)

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


# ---------------------------------------------------------------- uniqueness
def test_employee_code_and_email_unique(session):
    pod = make_pod(session)
    make_employee(session, pod, "E001")
    with violates(session, "uq_employees_employee_code"):
        make_employee(session, pod, "E001", email="other@example.com")
    pod = make_pod(session, "Pod B")
    make_employee(session, pod, "E002", email="same@example.com")
    with violates(session, "uq_employees_email"):
        make_employee(session, pod, "E003", email="same@example.com")


def test_pod_brand_process_names_unique(session):
    pod = make_pod(session)
    make_brand(session, pod, "B1", "Glow")
    with violates(session, "uq_brands_name"):
        make_brand(session, pod, "B2", "Glow")
    make_process(session, "CS", "Customer Support")
    with violates(session, "uq_processes_code"):
        make_process(session, "CS", "Another Name")
    with violates(session, "uq_pods_name"):
        make_pod(session)  # a pod named "Pod Alpha" already exists (created above)


# --------------------------------------------------------------- brand_process
def test_brand_process_calendar_variants_are_accepted(session):
    """The three assessment calendars are all expressible."""
    pod = make_pod(session)
    brand = make_brand(session, pod)
    cal = {
        "365": ([0, 1, 2, 3, 4, 5, 6], True),
        "daily_except_holidays": ([0, 1, 2, 3, 4, 5, 6], False),
        "sundays_and_holidays_off": ([0, 1, 2, 3, 4, 5], False),
    }
    for i, (days, hol) in enumerate(cal.values()):
        proc = make_process(session, f"P{i}", f"Process {i}")
        bp = make_brand_process(
            session, brand, proc, operating_weekdays=days, operates_on_public_holidays=hol
        )
        assert bp.operating_weekdays == days


def test_brand_process_unique_pair(session):
    pod, emp, brand, proc, bp = make_world(session)
    with violates(session, "uq_brand_processes_brand_process"):
        make_brand_process(session, brand, proc)


@pytest.mark.parametrize("days,constraint", [
    ([0, 7], "ck_brand_processes_weekdays_valid"),
    ([-1, 2], "ck_brand_processes_weekdays_valid"),
    ([], "ck_brand_processes_weekdays_not_empty"),
])
def test_brand_process_weekday_rules(session, days, constraint):
    pod = make_pod(session)
    brand, proc = make_brand(session, pod), make_process(session)
    with violates(session, constraint):
        make_brand_process(session, brand, proc, operating_weekdays=days)


def test_brand_process_min_staff_non_negative(session):
    pod = make_pod(session)
    brand, proc = make_brand(session, pod), make_process(session)
    with violates(session, "ck_brand_processes_min_staff_non_negative"):
        make_brand_process(session, brand, proc, min_staff=-1)


def test_brand_process_shift_window_rules(session):
    pod = make_pod(session)
    brand = make_brand(session, pod)
    p1, p2, p3 = (make_process(session, f"P{i}", f"Proc {i}") for i in range(3))
    with violates(session, "ck_brand_processes_shift_both_or_neither"):
        make_brand_process(session, brand, p1, shift_start=time(9, 0))
    with violates(session, "ck_brand_processes_shift_order"):
        make_brand_process(session, brand, p2, shift_start=time(18, 0), shift_end=time(9, 0))
    ok = make_brand_process(session, brand, p3, shift_start=time(9, 0), shift_end=time(18, 0))
    assert ok.id is not None


# --------------------------------------------------------------- coverage rules
def test_coverage_rule_needs_exactly_one_selector(session):
    *_, bp = make_world(session)
    with violates(session, "ck_coverage_rules_exactly_one_selector"):
        session.add(CoverageRule(brand_process_id=bp.id, min_staff=2))  # neither
        session.flush()
    with violates(session, "ck_coverage_rules_exactly_one_selector"):
        session.add(CoverageRule(
            brand_process_id=bp.id, weekday=5, specific_date=date(2026, 12, 5), min_staff=2))
        session.flush()


def test_coverage_rule_ranges_and_uniqueness(session):
    *_, bp = make_world(session)
    with violates(session, "ck_coverage_rules_weekday_range"):
        session.add(CoverageRule(brand_process_id=bp.id, weekday=7, min_staff=1))
        session.flush()
    with violates(session, "ck_coverage_rules_min_staff_non_negative"):
        session.add(CoverageRule(brand_process_id=bp.id, weekday=1, min_staff=-1))
        session.flush()
    session.add_all([
        CoverageRule(brand_process_id=bp.id, weekday=5, min_staff=2),
        CoverageRule(brand_process_id=bp.id, specific_date=date(2026, 12, 25), min_staff=0),
    ])
    session.flush()  # a weekday rule and a date rule coexist
    with violates(session, "uq_coverage_rules_bp_weekday"):
        session.add(CoverageRule(brand_process_id=bp.id, weekday=5, min_staff=3))
        session.flush()
    with violates(session, "uq_coverage_rules_bp_date"):
        session.add(CoverageRule(
            brand_process_id=bp.id, specific_date=date(2026, 12, 25), min_staff=1))
        session.flush()


# ------------------------------------------------------------------ assignments
def test_assignment_unique_per_employee_and_brand_process(session):
    pod, emp, brand, proc, bp = make_world(session)
    session.add(EmployeeAssignment(employee_id=emp.id, brand_process_id=bp.id))
    session.flush()
    with violates(session, "uq_employee_assignments_employee_brand_process"):
        session.add(EmployeeAssignment(employee_id=emp.id, brand_process_id=bp.id))
        session.flush()


def test_one_employee_can_work_multiple_brand_processes_and_many_share_one(session):
    """Assessment A2 + 'multiple employees share a process'."""
    pod, e1, brand, cs, bp_cs = make_world(session)
    e2 = make_employee(session, pod, "E002")
    acc = make_process(session, "ACC", "Abandoned Cart")
    bp_acc = make_brand_process(session, brand, acc)
    session.add_all([
        EmployeeAssignment(employee_id=e1.id, brand_process_id=bp_cs.id),
        EmployeeAssignment(employee_id=e1.id, brand_process_id=bp_acc.id),  # 1 person, 2 processes
        EmployeeAssignment(employee_id=e2.id, brand_process_id=bp_cs.id),   # 2 people, 1 process
    ])
    session.flush()


# ----------------------------------------------------------------- availability
def test_availability_kind_field_rules(session):
    pod, emp, *_ = make_world(session)
    with violates(session, "ck_employee_availability_kind_fields_valid"):  # weekly off, no weekday
        session.add(EmployeeAvailability(employee_id=emp.id, kind=AvailabilityKind.WEEKLY_OFF))
        session.flush()
    with violates(session, "ck_employee_availability_kind_fields_valid"):  # unavailable, no dates
        session.add(EmployeeAvailability(employee_id=emp.id, kind=AvailabilityKind.UNAVAILABLE))
        session.flush()
    with violates(session, "ck_employee_availability_kind_fields_valid"):  # unavailable with weekday
        session.add(EmployeeAvailability(
            employee_id=emp.id, kind=AvailabilityKind.UNAVAILABLE, weekday=2,
            start_date=date(2026, 12, 1), end_date=date(2026, 12, 2)))
        session.flush()
    with violates(session, "ck_employee_availability_date_order"):
        session.add(EmployeeAvailability(
            employee_id=emp.id, kind=AvailabilityKind.UNAVAILABLE,
            start_date=date(2026, 12, 5), end_date=date(2026, 12, 1)))
        session.flush()
    with violates(session, "ck_employee_availability_weekday_range"):
        session.add(EmployeeAvailability(
            employee_id=emp.id, kind=AvailabilityKind.WEEKLY_OFF, weekday=9))
        session.flush()


def test_mandatory_and_preferred_weekly_off_and_no_duplicate_permanent_rule(session):
    pod, emp, *_ = make_world(session)
    session.add_all([
        EmployeeAvailability(employee_id=emp.id, kind=AvailabilityKind.WEEKLY_OFF,
                             weekday=6, is_mandatory=True),    # fixed Sunday off
        EmployeeAvailability(employee_id=emp.id, kind=AvailabilityKind.WEEKLY_OFF,
                             weekday=2, is_mandatory=False),   # preferred Wednesday off
    ])
    session.flush()
    with violates(session, "uq_employee_availability_permanent_weekly_off"):
        session.add(EmployeeAvailability(
            employee_id=emp.id, kind=AvailabilityKind.WEEKLY_OFF, weekday=6))
        session.flush()


# ------------------------------------------------------------------------ leave
def test_leave_rules(session):
    pod, emp, *_ = make_world(session)
    with violates(session, "ck_leave_requests_date_order"):
        session.add(LeaveRequest(
            employee_id=emp.id, start_date=date(2026, 12, 5), end_date=date(2026, 12, 1)))
        session.flush()
    # pending without decision: fine
    session.add(LeaveRequest(
        employee_id=emp.id, start_date=date(2026, 12, 1), end_date=date(2026, 12, 2)))
    session.flush()
    # approved without a decision timestamp: rejected
    with violates(session, "ck_leave_requests_decision_consistent"):
        session.add(LeaveRequest(
            employee_id=emp.id, start_date=date(2026, 12, 8), end_date=date(2026, 12, 9),
            status=LeaveStatus.APPROVED))
        session.flush()
    # approved WITH timestamp: fine
    session.add(LeaveRequest(
        employee_id=emp.id, start_date=date(2026, 12, 8), end_date=date(2026, 12, 9),
        status=LeaveStatus.APPROVED, decided_at=NOW))
    session.flush()
    # pending but carrying a decision timestamp: rejected
    with violates(session, "ck_leave_requests_decision_consistent"):
        session.add(LeaveRequest(
            employee_id=emp.id, start_date=date(2026, 12, 15), end_date=date(2026, 12, 15),
            status=LeaveStatus.PENDING, decided_at=NOW))
        session.flush()


# --------------------------------------------------------------------- holidays
def test_holiday_uniqueness_company_wide_and_per_brand(session):
    pod = make_pod(session)
    b1, b2 = make_brand(session, pod, "B1", "One"), make_brand(session, pod, "B2", "Two")
    xmas = date(2026, 12, 25)
    session.add(PublicHoliday(holiday_date=xmas, name="Christmas"))
    session.flush()
    with violates(session, "uq_public_holidays_company_date"):  # NULL brand must still be unique
        session.add(PublicHoliday(holiday_date=xmas, name="Duplicate"))
        session.flush()
    # the same date for specific brands is allowed once per brand
    session.add_all([
        PublicHoliday(holiday_date=xmas, name="Brand One closure", brand_id=b1.id),
        PublicHoliday(holiday_date=xmas, name="Brand Two closure", brand_id=b2.id),
    ])
    session.flush()
    with violates(session, "uq_public_holidays_brand_date"):
        session.add(PublicHoliday(holiday_date=xmas, name="Dup", brand_id=b1.id))
        session.flush()


# ------------------------------------------------------------------------ users
def test_non_manager_users_must_be_linked_to_an_employee(session):
    pod, emp, *_ = make_world(session)
    session.add(User(email="boss@x.com", password_hash="h", full_name="Boss",
                     role=UserRole.OPS_MANAGER))  # manager without employee: fine
    session.flush()
    with violates(session, "ck_users_non_manager_has_employee"):
        session.add(User(email="lead@x.com", password_hash="h", full_name="Lead",
                         role=UserRole.POD_LEAD))
        session.flush()
    session.add(User(email="emp@x.com", password_hash="h", full_name="Emp",
                     role=UserRole.EMPLOYEE, employee_id=emp.id))
    session.flush()


# ---------------------------------------------------------------------- rosters
def test_roster_rules(session):
    make_roster(session, 2026, 12)
    with violates(session, "uq_rosters_year_month"):
        make_roster(session, 2026, 12)
    with violates(session, "ck_rosters_month_range"):
        make_roster(session, 2026, 13)
    with violates(session, "ck_rosters_published_has_timestamp"):
        session.add(Roster(year=2027, month=1, status=RosterStatus.PUBLISHED))
        session.flush()
    session.add(Roster(year=2027, month=2, status=RosterStatus.PUBLISHED, published_at=NOW))
    session.flush()


def test_roster_entry_unique_and_status_check(session):
    pod, emp, *_ = make_world(session)
    roster = make_roster(session)
    make_entry(session, roster, emp, date(2026, 12, 1))
    with violates(session, "uq_roster_entries_roster_employee_date"):
        make_entry(session, roster, emp, date(2026, 12, 1))
    make_entry(session, roster, emp, date(2026, 12, 2))  # another day is fine
    # DB-level enum CHECK (bypassing the ORM's own validation)
    with violates(session, "ck_roster_entries_day_status"):
        session.execute(text(
            "INSERT INTO roster_entries (roster_id, employee_id, entry_date, day_status) "
            "VALUES (:r, :e, '2026-12-03', 'SICK')"), {"r": roster.id, "e": emp.id})


def test_roster_assignment_rules(session):
    pod, emp, brand, proc, bp = make_world(session)
    entry = make_entry(session, make_roster(session), emp)
    session.add(RosterAssignment(entry_id=entry.id, brand_process_id=bp.id))
    session.flush()
    with violates(session, "uq_roster_assignments_entry_brand_process"):
        session.add(RosterAssignment(entry_id=entry.id, brand_process_id=bp.id))
        session.flush()
    other = make_brand_process(session, brand, make_process(session, "NDR", "NDR"))
    with violates(session, "ck_roster_assignments_shift_both_or_neither"):
        session.add(RosterAssignment(
            entry_id=entry.id, brand_process_id=other.id, shift_start=time(9, 0)))
        session.flush()
    with violates(session, "ck_roster_assignments_shift_order"):
        session.add(RosterAssignment(
            entry_id=entry.id, brand_process_id=other.id,
            shift_start=time(17, 0), shift_end=time(9, 0)))
        session.flush()


# -------------------------------------------------------------------- conflicts
def _conflict(roster, bp, **kw):
    base = dict(
        roster_id=roster.id, conflict_date=date(2026, 12, 5), brand_process_id=bp.id,
        type=ConflictType.COVERAGE_GAP, severity=ConflictSeverity.CRITICAL,
        message="No eligible employee", fingerprint=f"GAP|{bp.id}|2026-12-05",
    )
    base.update(kw)
    return Conflict(**base)


def test_acknowledging_a_conflict_requires_a_written_reason(session):
    """Decision D5, enforced by the database itself."""
    *_, bp = make_world(session)
    roster = make_roster(session)
    for bad_reason in (None, "", "   "):
        with violates(session, "ck_conflicts_ack_requires_reason"):
            session.add(_conflict(roster, bp, status=ConflictStatus.ACKNOWLEDGED,
                                  ack_reason=bad_reason))
            session.flush()
    session.add(_conflict(roster, bp, status=ConflictStatus.ACKNOWLEDGED,
                          ack_reason="Client approved a one-day service gap"))
    session.flush()


def test_preference_violation_can_never_be_critical(session):
    """Mandatory constraints outrank preferences, even in the data model."""
    *_, bp = make_world(session)
    roster = make_roster(session)
    with violates(session, "ck_conflicts_critical_requires_mandatory"):
        session.add(_conflict(roster, bp, is_mandatory=False,
                              type=ConflictType.RULE_VIOLATION))
        session.flush()
    session.add(_conflict(roster, bp, is_mandatory=False, type=ConflictType.RULE_VIOLATION,
                          severity=ConflictSeverity.INFO, fingerprint="PREF|1"))
    session.flush()


def test_conflict_fingerprint_unique_per_roster(session):
    *_, bp = make_world(session)
    roster = make_roster(session)
    session.add(_conflict(roster, bp))
    session.flush()
    with violates(session, "uq_conflicts_roster_fingerprint"):
        session.add(_conflict(roster, bp))
        session.flush()
