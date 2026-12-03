"""Tiny helpers that build valid rows so each test only states what it cares about."""
from datetime import date, time

from app.models import (
    Brand, BrandProcess, Employee, Pod, Process, Roster, RosterEntry,
)
from app.models.enums import DayStatus

ALL_DAYS = [0, 1, 2, 3, 4, 5, 6]


def make_pod(s, name="Pod Alpha"):
    pod = Pod(name=name)
    s.add(pod)
    s.flush()
    return pod


def make_employee(s, pod, code="E001", **kw):
    emp = Employee(
        employee_code=code, full_name=kw.pop("full_name", f"Employee {code}"),
        email=kw.pop("email", f"{code.lower()}@example.com"),
        designation="Executive", pod_id=pod.id, joining_date=date(2024, 1, 1), **kw,
    )
    s.add(emp)
    s.flush()
    return emp


def make_brand(s, pod, code="BR001", name="Brand One"):
    brand = Brand(code=code, name=name, pod_id=pod.id)
    s.add(brand)
    s.flush()
    return brand


def make_process(s, code="CS", name="Customer Support"):
    proc = Process(code=code, name=name)
    s.add(proc)
    s.flush()
    return proc


def make_brand_process(s, brand, process, **kw):
    kw.setdefault("operating_weekdays", list(ALL_DAYS))
    bp = BrandProcess(brand_id=brand.id, process_id=process.id, **kw)
    s.add(bp)
    s.flush()
    return bp


def make_roster(s, year=2026, month=12):
    roster = Roster(year=year, month=month)
    s.add(roster)
    s.flush()
    return roster


def make_entry(s, roster, employee, day=date(2026, 12, 1), status=DayStatus.WORKING):
    entry = RosterEntry(
        roster_id=roster.id, employee_id=employee.id, entry_date=day, day_status=status
    )
    s.add(entry)
    s.flush()
    return entry


def make_world(s):
    """pod + employee + brand + process + brand_process, the minimum useful graph."""
    pod = make_pod(s)
    emp = make_employee(s, pod)
    brand = make_brand(s, pod)
    proc = make_process(s)
    bp = make_brand_process(s, brand, proc)
    return pod, emp, brand, proc, bp
