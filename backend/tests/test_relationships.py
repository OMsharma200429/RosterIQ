"""ORM relationships and referential-integrity behaviour (cascade / restrict / set null)."""
from datetime import date

from sqlalchemy import func, select, text

from app.models import (
    Brand, BrandProcess, Conflict, CoverageRule, Employee, EmployeeAssignment, Pod,
    RosterAssignment, RosterEntry,
)
from app.models.enums import (
    AssignmentRole, ConflictSeverity, ConflictType, EmploymentStatus,
)
from tests.conftest import violates
from tests.factories import (
    make_brand, make_brand_process, make_employee, make_entry, make_pod, make_process,
    make_roster, make_world,
)


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


def test_defaults_are_applied(session):
    pod, emp, brand, proc, bp = make_world(session)
    session.refresh(emp), session.refresh(brand), session.refresh(bp)
    assert emp.employment_status is EmploymentStatus.ACTIVE
    assert bp.min_staff == 1 and bp.is_active and bp.operates_on_public_holidays
    assert emp.created_at is not None and emp.updated_at is not None


def test_object_graph_navigation(session):
    """pod -> employees/brands/lead, brand -> brand_processes -> assignments -> employee."""
    pod = make_pod(session)
    lead = make_employee(session, pod, "E001")
    worker = make_employee(session, pod, "E002")
    pod.lead_employee_id = lead.id
    brand = make_brand(session, pod)
    bp = make_brand_process(session, brand, make_process(session))
    session.add(EmployeeAssignment(employee_id=worker.id, brand_process_id=bp.id,
                                   role=AssignmentRole.PRIMARY))
    session.add(CoverageRule(brand_process_id=bp.id, weekday=5, min_staff=2))
    session.commit()
    session.expire_all()

    pod = session.get(Pod, pod.id)
    assert pod.lead.employee_code == "E001"
    assert {e.employee_code for e in pod.employees} == {"E001", "E002"}
    assert [b.name for b in pod.brands] == ["Brand One"]
    bp = pod.brands[0].brand_processes[0]
    assert bp.process.code == "CS"
    assert bp.assignments[0].employee.employee_code == "E002"
    assert bp.coverage_rules[0].min_staff == 2
    assert session.get(Employee, worker.id).assignments[0].brand_process is bp


def test_single_vs_multi_resource_is_derivable_from_assignments(session):
    """Nothing is hard-coded: headcount per brand comes from the assignment rows."""
    pod = make_pod(session)
    e1, e2, e3 = (make_employee(session, pod, f"E00{i}") for i in range(1, 4))
    solo, team = make_brand(session, pod, "B1", "Solo"), make_brand(session, pod, "B2", "Team")
    cs, acc, ndr = (make_process(session, c, c) for c in ("CS", "ACC", "NDR"))
    solo_bps = [make_brand_process(session, solo, p) for p in (cs, acc, ndr)]
    team_bps = [make_brand_process(session, team, p) for p in (cs, acc)]
    rows = [EmployeeAssignment(employee_id=e1.id, brand_process_id=bp.id) for bp in solo_bps]
    rows += [EmployeeAssignment(employee_id=e2.id, brand_process_id=team_bps[0].id),
             EmployeeAssignment(employee_id=e3.id, brand_process_id=team_bps[1].id)]
    session.add_all(rows)
    session.flush()

    q = (select(Brand.name, func.count(func.distinct(EmployeeAssignment.employee_id)))
         .join(BrandProcess, BrandProcess.brand_id == Brand.id)
         .join(EmployeeAssignment, EmployeeAssignment.brand_process_id == BrandProcess.id)
         .where(EmployeeAssignment.role == AssignmentRole.PRIMARY)
         .group_by(Brand.name))
    assert dict(session.execute(q).all()) == {"Solo": 1, "Team": 2}


# ----------------------------------------------------------- cascade behaviour
def test_deleting_a_brand_cascades_to_its_configuration(session):
    pod, emp, brand, proc, bp = make_world(session)
    session.add(EmployeeAssignment(employee_id=emp.id, brand_process_id=bp.id))
    session.add(CoverageRule(brand_process_id=bp.id, weekday=1, min_staff=2))
    session.commit()
    session.delete(session.get(Brand, brand.id))
    session.commit()
    assert count(session, BrandProcess) == 0
    assert count(session, EmployeeAssignment) == 0
    assert count(session, CoverageRule) == 0
    assert count(session, Employee) == 1  # people are untouched


def test_deleting_a_roster_cascades_to_entries_assignments_and_conflicts(session):
    pod, emp, brand, proc, bp = make_world(session)
    roster = make_roster(session)
    entry = make_entry(session, roster, emp)
    session.add(RosterAssignment(entry_id=entry.id, brand_process_id=bp.id))
    session.add(Conflict(
        roster_id=roster.id, conflict_date=date(2026, 12, 5), brand_process_id=bp.id,
        type=ConflictType.COVERAGE_GAP, severity=ConflictSeverity.CRITICAL,
        message="gap", fingerprint="GAP|1"))
    session.commit()
    session.execute(text("DELETE FROM rosters"))
    session.commit()
    assert count(session, RosterEntry) == 0
    assert count(session, RosterAssignment) == 0
    assert count(session, Conflict) == 0
    assert count(session, Employee) == 1 and count(session, BrandProcess) == 1


# ------------------------------------------------------------ restrict behaviour
def test_employee_with_roster_history_cannot_be_hard_deleted(session):
    pod, emp, *_ = make_world(session)
    make_entry(session, make_roster(session), emp)
    with violates(session, "fk_roster_entries_employee_id_employees"):
        session.execute(text("DELETE FROM employees WHERE id = :i"), {"i": emp.id})


def test_pod_with_employees_cannot_be_deleted(session):
    pod = make_pod(session, "Only employees")
    make_employee(session, pod, "E001")
    with violates(session, "fk_employees_pod_id_pods"):
        session.execute(text("DELETE FROM pods WHERE id = :i"), {"i": pod.id})


def test_pod_with_brands_cannot_be_deleted(session):
    pod = make_pod(session, "Only brands")
    make_brand(session, pod)
    with violates(session, "fk_brands_pod_id_pods"):
        session.execute(text("DELETE FROM pods WHERE id = :i"), {"i": pod.id})


def test_process_in_use_by_a_brand_cannot_be_deleted(session):
    pod, emp, brand, proc, bp = make_world(session)
    with violates(session, "fk_brand_processes_process_id_processes"):
        session.execute(text("DELETE FROM processes WHERE id = :i"), {"i": proc.id})


def test_brand_process_used_in_a_roster_cannot_be_deleted(session):
    """History must survive: deactivate a brand_process instead of deleting it."""
    pod, emp, brand, proc, bp = make_world(session)
    entry = make_entry(session, make_roster(session), emp)
    session.add(RosterAssignment(entry_id=entry.id, brand_process_id=bp.id))
    session.flush()
    with violates(session, "fk_roster_assignments_brand_process_id_brand_processes"):
        session.execute(text("DELETE FROM brand_processes WHERE id = :i"), {"i": bp.id})


# ------------------------------------------------------ circular pod <-> lead FK
def test_pod_lead_circular_reference_can_be_created_and_unset(session):
    pod = make_pod(session)
    lead = make_employee(session, pod, "E001")
    pod.lead_employee_id = lead.id          # employees reference pods and vice versa
    session.flush()
    assert session.get(Pod, pod.id).lead.id == lead.id

    # deleting the lead clears the pod's lead instead of failing (ON DELETE SET NULL)
    session.execute(text("DELETE FROM employees WHERE id = :i"), {"i": lead.id})
    session.expire_all()
    assert session.get(Pod, pod.id).lead_employee_id is None


def test_pod_lead_must_reference_a_real_employee(session):
    pod = make_pod(session)
    with violates(session, "fk_pods_lead_employee_id_employees"):
        pod.lead_employee_id = 99999
        session.flush()
