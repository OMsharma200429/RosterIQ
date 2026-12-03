from datetime import date, datetime
from calendar import monthrange

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select

from app.models import *
from app.models.enums import *
from app.services.weekly_offs import weekly_off_entitlement, weekly_off_conflicts


def _assignment_sort_key(assignment):
    """Sort PRIMARY resources before BACKUP resources.

    Priority and ID provide deterministic ordering within each role.
    """
    return (
        0 if assignment.role == AssignmentRole.PRIMARY else 1,
        assignment.priority,
        assignment.id,
    )


def operating(bp, day, holidays):
    return (
        day.weekday() in bp.operating_weekdays
        and (
            bp.operates_on_public_holidays
            or day not in holidays
        )
    )


def required_staff(db, bp, day):
    rule = db.scalar(
        select(CoverageRule).where(
            CoverageRule.brand_process_id == bp.id,
            CoverageRule.specific_date == day
        )
    )

    if rule:
        return rule.min_staff

    rule = db.scalar(
        select(CoverageRule).where(
            CoverageRule.brand_process_id == bp.id,
            CoverageRule.weekday == day.weekday()
        )
    )

    return rule.min_staff if rule else bp.min_staff


def shifts_conflict(start_a, end_a, start_b, end_b):
    """
    Conservative employee-level shift conflict check.

    If timing is missing for either assignment, treat it as a conflict.
    If both timings exist, check actual interval overlap.
    """

    if not all([start_a, end_a, start_b, end_b]):
        return True

    return start_a < end_b and start_b < end_a


def generate_month(db: Session, year: int, month: int, actor_id=None):
    """
    Generate a monthly roster using deterministic greedy scheduling.

    Mandatory constraints:
    - Approved leave
    - Employee unavailability
    - Mandatory weekly offs
    - Shift overlap prevention
    - Conservative handling of missing shift timings
    - Minimum staffing coverage
    """

    existing = db.scalar(
        select(Roster).where(
            Roster.year == year,
            Roster.month == month
        )
    )

    if existing:
        if existing.status == RosterStatus.PUBLISHED:
            raise ValueError(
                "Published roster cannot be regenerated. "
                "Unpublish is not supported; create a new month."
            )

        db.delete(existing)
        db.flush()

    entitlement = weekly_off_entitlement(db)

    roster = Roster(
        year=year,
        month=month,
        status=RosterStatus.DRAFT,
        generated_at=datetime.utcnow(),
        generated_by_id=actor_id,
        settings_snapshot={
            "engine": "deterministic-greedy-v2",
            "weekly_off_entitlement": entitlement,
            "missing_shift_timing_policy": "full_day_conflict"
        }
    )

    db.add(roster)
    db.flush()

    employees = db.scalars(
        select(Employee)
        .where(Employee.employment_status == EmploymentStatus.ACTIVE)
        .order_by(Employee.id)
    ).all()

    bps = db.scalars(
        select(BrandProcess)
        .options(
            joinedload(BrandProcess.brand),
            joinedload(BrandProcess.process)
        )
        .join(Brand)
        .where(
            Brand.status == EntityStatus.ACTIVE,
            BrandProcess.is_active == True
        )
        .order_by(BrandProcess.id)
    ).unique().all()

    assignments = db.scalars(
        select(EmployeeAssignment)
        .where(EmployeeAssignment.is_active == True)
    ).all()

    assignments = sorted(assignments, key=_assignment_sort_key)

    by_bp = {}

    for assignment in assignments:
        by_bp.setdefault(
            assignment.brand_process_id, []
        ).append(assignment)

    availability = db.scalars(
        select(EmployeeAvailability)
    ).all()

    leaves = db.scalars(
        select(LeaveRequest).where(
            LeaveRequest.status.in_([
                LeaveStatus.APPROVED,
                LeaveStatus.PENDING
            ])
        )
    ).all()

    holidays = db.scalars(
        select(PublicHoliday)
    ).all()

    holiday_dates = {
        h.holiday_date
        for h in holidays
        if h.brand_id is None
    }

    brand_holidays = {}

    for holiday in holidays:
        if holiday.brand_id:
            brand_holidays.setdefault(
                holiday.brand_id, set()
            ).add(holiday.holiday_date)

    entries = {}
    conflicts = []

    _, days = monthrange(year, month)

    employee_by_id = {
        employee.id: employee
        for employee in employees
    }

    # Generate roster entries for every active employee and day.
    for day_number in range(1, days + 1):
        day = date(year, month, day_number)

        for employee in employees:
            entry = RosterEntry(
                roster_id=roster.id,
                employee_id=employee.id,
                entry_date=day,
                day_status=DayStatus.WORKING,
                source=EntrySource.AUTO
            )

            db.add(entry)
            db.flush()

            entries[(employee.id, day)] = entry

        # Apply employee availability and mandatory restrictions.
        for employee in employees:
            rules = [
                rule for rule in availability
                if rule.employee_id == employee.id
            ]

            approved_leave = next(
                (
                    leave for leave in leaves
                    if leave.employee_id == employee.id
                    and leave.status == LeaveStatus.APPROVED
                    and leave.start_date <= day <= leave.end_date
                ),
                None
            )

            unavailable = next(
                (
                    rule for rule in rules
                    if rule.kind == AvailabilityKind.UNAVAILABLE
                    and rule.start_date <= day <= rule.end_date
                ),
                None
            )

            mandatory_off = next(
                (
                    rule for rule in rules
                    if rule.kind == AvailabilityKind.WEEKLY_OFF
                    and rule.weekday == day.weekday()
                    and rule.is_mandatory
                    and (
                        rule.start_date is None
                        or rule.start_date <= day
                    )
                    and (
                        rule.end_date is None
                        or rule.end_date >= day
                    )
                ),
                None
            )

            preferred_off = next(
                (
                    rule for rule in rules
                    if rule.kind == AvailabilityKind.WEEKLY_OFF
                    and rule.weekday == day.weekday()
                    and not rule.is_mandatory
                    and (
                        rule.start_date is None
                        or rule.start_date <= day
                    )
                    and (
                        rule.end_date is None
                        or rule.end_date >= day
                    )
                ),
                None
            )

            entry = entries[(employee.id, day)]

            if approved_leave:
                entry.day_status = (
                    DayStatus.COMP_OFF
                    if approved_leave.type == LeaveType.COMP_OFF
                    else DayStatus.LEAVE
                )

            elif unavailable:
                entry.day_status = DayStatus.UNAVAILABLE

            elif mandatory_off:
                entry.day_status = DayStatus.WEEKLY_OFF

            elif preferred_off:
                entry.day_status = DayStatus.WEEKLY_OFF
                entry.note = "Preferred weekly off"

        # Schedule employees for each operating brand/process.
        for bp in bps:
            required = required_staff(db, bp, day)

            bp_holidays = (
                holiday_dates
                | brand_holidays.get(bp.brand_id, set())
            )

            if not operating(bp, day, bp_holidays):
                continue

            if required <= 0:
                continue

            selected = []

            for assignment in by_bp.get(bp.id, []):
                employee = employee_by_id.get(
                    assignment.employee_id
                )

                if not employee:
                    continue

                if employee.id in selected:
                    continue

                entry = entries[(employee.id, day)]

                preferred_day_off = (
                    entry.day_status == DayStatus.WEEKLY_OFF
                    and bool(
                        entry.note
                        and entry.note.startswith("Preferred weekly off")
                    )
                )

                # Never schedule employees on hard unavailability.
                if entry.day_status in (
                    DayStatus.LEAVE,
                    DayStatus.COMP_OFF,
                    DayStatus.UNAVAILABLE,
                    DayStatus.WEEKLY_OFF,
                    DayStatus.HOLIDAY
                ) and not preferred_day_off:
                    continue

                # Prevent unsafe multiple assignments.
                # Missing shift timings mean the full day is occupied.
                has_assignment_conflict = any(
                    shifts_conflict(
                        existing.shift_start,
                        existing.shift_end,
                        bp.shift_start,
                        bp.shift_end
                    )
                    for existing in entry.assignments
                )

                if has_assignment_conflict:
                    continue

                # Preferred weekly offs may be moved for coverage.
                if preferred_day_off:
                    entry.day_status = DayStatus.WORKING
                    entry.note = (
                        "Preferred weekly off moved for mandatory coverage"
                    )

                kind = (
                    AssignmentKind.PRIMARY
                    if assignment.role == AssignmentRole.PRIMARY
                    else AssignmentKind.BACKUP_FILL
                )

                roster_assignment = RosterAssignment(
                    entry=entry,
                    brand_process_id=bp.id,
                    kind=kind,
                    shift_start=bp.shift_start,
                    shift_end=bp.shift_end
                )

                db.add(roster_assignment)
                db.flush()

                selected.append(employee.id)

                if len(selected) >= required:
                    break

            # Record unresolved staffing requirements.
            if len(selected) < required:
                conflict_type = (
                    ConflictType.COVERAGE_GAP
                    if not selected
                    else ConflictType.INSUFFICIENT_STAFFING
                )

                conflicts.append(
                    Conflict(
                        roster_id=roster.id,
                        conflict_date=day,
                        brand_process_id=bp.id,
                        type=conflict_type,
                        severity=ConflictSeverity.CRITICAL,
                        is_mandatory=True,
                        message=(
                            f"{bp.brand.name} / {bp.process.name}: "
                            f"{len(selected)} of {required} "
                            "required staff assigned"
                        ),
                        details={
                            "required": required,
                            "assigned": len(selected)
                        },
                        suggested_actions=[
                            "Add eligible employees to this brand/process",
                            "Review leave and mandatory weekly offs",
                            "Increase backup pool"
                        ],
                        status=ConflictStatus.OPEN,
                        fingerprint=(
                            f"{conflict_type.value}|"
                            f"bp={bp.id}|{day.isoformat()}"
                        )
                    )
                )

        # Employees with no assigned process are not required to work.
        for employee in employees:
            entry = entries[(employee.id, day)]

            if (
                entry.day_status == DayStatus.WORKING
                and not entry.assignments
            ):
                entry.day_status = DayStatus.NOT_REQUIRED

    # Pending leave is a warning, not a hard scheduling restriction.
    for leave in leaves:
        if leave.status != LeaveStatus.PENDING:
            continue

        for day_number in range(1, days + 1):
            day = date(year, month, day_number)

            if leave.start_date <= day <= leave.end_date:
                entry = entries.get((leave.employee_id, day))

                if entry and entry.assignments:
                    conflicts.append(
                        Conflict(
                            roster_id=roster.id,
                            conflict_date=day,
                            employee_id=leave.employee_id,
                            type=ConflictType.RULE_VIOLATION,
                            severity=ConflictSeverity.WARNING,
                            is_mandatory=False,
                            message=(
                                "Pending leave request overlaps scheduled "
                                f"work for employee {leave.employee_id}"
                            ),
                            details={
                                "leave_request_id": leave.id
                            },
                            suggested_actions=[
                                "Review the pending leave request",
                                "Arrange eligible backup coverage if approved"
                            ],
                            status=ConflictStatus.OPEN,
                            fingerprint=(
                                f"PENDING_LEAVE|"
                                f"employee={leave.employee_id}|"
                                f"{day.isoformat()}"
                            )
                        )
                    )

    conflicts.extend(
        weekly_off_conflicts(roster, entitlement, apply_safe_days=True)
    )

    db.add_all(conflicts)
    db.flush()

    return roster


def validate_roster(db: Session, roster: Roster):
    """
    Validate manual roster edits against employee-level hard constraints.

    Detects:
    - Approved leave conflicts
    - Unavailability conflicts
    - Mandatory weekly-off conflicts
    - Assignments on non-working days
    - Overlapping shifts
    - Multiple assignments with missing shift timings
    """

    found = []

    availability = db.scalars(
        select(EmployeeAvailability)
    ).all()

    approved_leaves = db.scalars(
        select(LeaveRequest).where(
            LeaveRequest.status == LeaveStatus.APPROVED
        )
    ).all()

    for entry in roster.entries:
        rules = [
            rule for rule in availability
            if rule.employee_id == entry.employee_id
        ]

        leave = next(
            (
                item for item in approved_leaves
                if item.employee_id == entry.employee_id
                and item.start_date <= entry.entry_date <= item.end_date
            ),
            None
        )

        unavailable = next(
            (
                rule for rule in rules
                if rule.kind == AvailabilityKind.UNAVAILABLE
                and rule.start_date <= entry.entry_date <= rule.end_date
            ),
            None
        )

        mandatory_off = next(
            (
                rule for rule in rules
                if rule.kind == AvailabilityKind.WEEKLY_OFF
                and rule.weekday == entry.entry_date.weekday()
                and rule.is_mandatory
                and (
                    rule.start_date is None
                    or rule.start_date <= entry.entry_date
                )
                and (
                    rule.end_date is None
                    or rule.end_date >= entry.entry_date
                )
            ),
            None
        )

        # Employee cannot be working during a hard restriction.
        if (
            entry.day_status == DayStatus.WORKING
            and (leave or unavailable or mandatory_off)
        ):
            reason = (
                "approved leave"
                if leave
                else (
                    "unavailability window"
                    if unavailable
                    else "mandatory weekly off"
                )
            )

            found.append({
                "type": "EMPLOYEE_UNAVAILABLE",
                "date": str(entry.entry_date),
                "employee_id": entry.employee_id,
                "message": (
                    f"Employee is marked working during {reason}"
                )
            })

        # Assignments cannot exist on a non-working day.
        if (
            entry.day_status != DayStatus.WORKING
            and entry.assignments
        ):
            found.append({
                "type": "RULE_VIOLATION",
                "date": str(entry.entry_date),
                "employee_id": entry.employee_id,
                "message": "Non-working day has assignments"
            })

        # Check every pair of assignments for the same employee/day.
        assignments = list(entry.assignments)

        for index, assignment_a in enumerate(assignments):
            for assignment_b in assignments[index + 1:]:
                conflict = shifts_conflict(
                    assignment_a.shift_start,
                    assignment_a.shift_end,
                    assignment_b.shift_start,
                    assignment_b.shift_end
                )

                if conflict:
                    missing_timing = not all([
                        assignment_a.shift_start,
                        assignment_a.shift_end,
                        assignment_b.shift_start,
                        assignment_b.shift_end
                    ])

                    message = (
                        "Cannot verify multiple assignments because "
                        "shift timing is missing"
                        if missing_timing
                        else "Overlapping shifts"
                    )

                    found.append({
                        "type": "OVERLAPPING_ASSIGNMENT",
                        "date": str(entry.entry_date),
                        "employee_id": entry.employee_id,
                        "message": message
                    })

    return found


def revalidate_roster(db: Session, roster: Roster):
    """
    Reconcile persisted coverage conflicts with the current roster.

    Existing acknowledgements survive when the same fingerprint
    remains open.
    """

    old = {
        conflict.fingerprint: conflict
        for conflict in list(roster.conflicts)
    }

    expected = []
    entitlement = weekly_off_entitlement(db)
    expected.extend(
        weekly_off_conflicts(roster, entitlement, apply_safe_days=False)
    )

    bps = db.scalars(
        select(BrandProcess)
        .options(
            joinedload(BrandProcess.brand),
            joinedload(BrandProcess.process)
        )
        .where(BrandProcess.is_active == True)
    ).unique().all()

    holidays = db.scalars(
        select(PublicHoliday)
    ).all()

    global_holidays = {
        holiday.holiday_date
        for holiday in holidays
        if holiday.brand_id is None
    }

    brand_holidays = {}

    for holiday in holidays:
        if holiday.brand_id:
            brand_holidays.setdefault(
                holiday.brand_id, set()
            ).add(holiday.holiday_date)

    entries_by_date = {}

    for entry in roster.entries:
        entries_by_date.setdefault(
            entry.entry_date, []
        ).append(entry)

    _, days = monthrange(roster.year, roster.month)

    for day_number in range(1, days + 1):
        day = date(roster.year, roster.month, day_number)

        day_entries = entries_by_date.get(day, [])

        for bp in bps:
            required = required_staff(db, bp, day)

            bp_holidays = (
                global_holidays
                | brand_holidays.get(bp.brand_id, set())
            )

            if not operating(bp, day, bp_holidays):
                continue

            if required <= 0:
                continue

            assigned = {
                assignment.entry.employee_id
                for entry in day_entries
                if entry.day_status == DayStatus.WORKING
                for assignment in entry.assignments
                if assignment.brand_process_id == bp.id
            }

            if len(assigned) < required:
                conflict_type = (
                    ConflictType.COVERAGE_GAP
                    if not assigned
                    else ConflictType.INSUFFICIENT_STAFFING
                )

                expected.append(
                    Conflict(
                        roster_id=roster.id,
                        conflict_date=day,
                        brand_process_id=bp.id,
                        type=conflict_type,
                        severity=ConflictSeverity.CRITICAL,
                        is_mandatory=True,
                        message=(
                            f"{bp.brand.name} / {bp.process.name}: "
                            f"{len(assigned)} of {required} "
                            "required staff assigned"
                        ),
                        details={
                            "required": required,
                            "assigned": len(assigned)
                        },
                        suggested_actions=[
                            "Add eligible employees to this brand/process",
                            "Review leave and mandatory weekly offs",
                            "Increase backup pool"
                        ],
                        status=ConflictStatus.OPEN,
                        fingerprint=(
                            f"{conflict_type.value}|"
                            f"bp={bp.id}|{day.isoformat()}"
                        )
                    )
                )

    # Pending leave remains a warning.
    pending_leaves = db.scalars(
        select(LeaveRequest).where(
            LeaveRequest.status == LeaveStatus.PENDING
        )
    ).all()

    for leave in pending_leaves:
        for day, day_entries in entries_by_date.items():
            if leave.start_date <= day <= leave.end_date:
                entry = next(
                    (
                        item for item in day_entries
                        if item.employee_id == leave.employee_id
                        and item.day_status == DayStatus.WORKING
                        and item.assignments
                    ),
                    None
                )

                if entry:
                    expected.append(
                        Conflict(
                            roster_id=roster.id,
                            conflict_date=day,
                            employee_id=leave.employee_id,
                            type=ConflictType.RULE_VIOLATION,
                            severity=ConflictSeverity.WARNING,
                            is_mandatory=False,
                            message=(
                                "Pending leave request overlaps scheduled "
                                f"work for employee {leave.employee_id}"
                            ),
                            details={
                                "leave_request_id": leave.id
                            },
                            suggested_actions=[
                                "Review the pending leave request",
                                "Arrange eligible backup coverage if approved"
                            ],
                            status=ConflictStatus.OPEN,
                            fingerprint=(
                                f"PENDING_LEAVE|"
                                f"employee={leave.employee_id}|"
                                f"{day.isoformat()}"
                            )
                        )
                    )

    keep = set()

    for conflict in expected:
        keep.add(conflict.fingerprint)

        prior = old.get(conflict.fingerprint)

        if prior:
            prior.message = conflict.message
            prior.details = conflict.details
            prior.suggested_actions = conflict.suggested_actions
        else:
            db.add(conflict)

    for fingerprint, conflict in old.items():
        if fingerprint not in keep:
            db.delete(conflict)

    db.flush()

    return {
        "coverage_conflicts": len(expected),
        "validation_issues": validate_roster(db, roster)
    }