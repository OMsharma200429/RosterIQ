
"""Create a realistic demo dataset. Safe to run more than once."""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import *
from app.models.enums import *


db = SessionLocal()

try:
    # Prevent duplicate demo data
    if db.query(User).filter_by(email="admin@rosteriq.demo").first():
        print("Demo data already exists.")
        raise SystemExit(0)

    # --------------------------------------------------
    # 1. CREATE PODS
    # --------------------------------------------------

    pods = []

    for name in ["Alpha Pod", "Bravo Pod", "Charlie Pod", "Delta Pod"]:
        p = Pod(
            name=name,
            description=f"{name} operations team"
        )
        db.add(p)
        pods.append(p)

    db.flush()

    # --------------------------------------------------
    # 2. CREATE 34 EMPLOYEES
    # --------------------------------------------------

    employees = []

    for i in range(1, 35):
        p = pods[(i - 1) % 4]

        e = Employee(
            employee_code=f"EMP{i:03}",
            full_name=(
                ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun",
                 "Sai", "Reyansh", "Ayaan", "Krishna", "Ishaan",
                 "Anaya", "Diya", "Myra", "Aadhya"][(i - 1) % 14]
                + " "
                + ["Shah", "Patel", "Sharma", "Mehta",
                   "Rao", "Iyer", "Nair", "Kapoor"][(i - 1) // 2 % 8]
            ),
            email=f"employee{i:02}@rosteriq.demo",
            designation="Team Associate" if i % 7 else "Senior Associate",
            pod_id=p.id,
            joining_date=date(2024 + (i % 3), 1 + (i % 12), 1)
        )

        db.add(e)
        employees.append(e)

    db.flush()

    for i, p in enumerate(pods):
        p.lead_employee_id = employees[i].id

    # --------------------------------------------------
    # 3. CREATE ADMIN USER
    # --------------------------------------------------

    admin = User(
        email="admin@rosteriq.demo",
        password_hash=hash_password(
            os.getenv("DEMO_ADMIN_PASSWORD", "RosterIQ@2026")
        ),
        full_name="RosterIQ Admin",
        role=UserRole.OPS_MANAGER
    )

    db.add(admin)

    # --------------------------------------------------
    # 4. CREATE PROCESSES
    # --------------------------------------------------

    process_defs = [
        ("CS", "Customer Support", [0, 1, 2, 3, 4, 5, 6], True),
        ("ACC", "Abandoned Cart Conversions", [0, 1, 2, 3, 4, 5, 6], True),
        ("RET", "Retention", [0, 1, 2, 3, 4, 5], False),
        ("NDR", "NDR", [0, 1, 2, 3, 4, 5], False)
    ]

    processes = []

    for code, name, weekdays, hol in process_defs:
        process = Process(
            code=code,
            name=name,
            default_min_staff=1,
            default_operating_weekdays=weekdays,
            default_operates_on_public_holidays=hol
        )

        db.add(process)
        processes.append(process)

    db.flush()

    # --------------------------------------------------
    # 5. CREATE 20 BRANDS
    # --------------------------------------------------

    brands = []

    for i in range(20):
        brand = Brand(
            code=f"BR{i + 1:02}",
            name=(
                f'{["Aster", "Mellow", "Urban", "Nova", "Pure"][i % 5]} '
                f'{["Living", "Care", "Foods", "Style"][i % 4]} '
                f'{i + 1:02}'
            ),
            description="Demo D2C client brand",
            pod_id=pods[i % 4].id
        )

        db.add(brand)
        brands.append(brand)

    db.flush()

    # --------------------------------------------------
    # 6. BRAND-PROCESS PAIRS AND EMPLOYEE ASSIGNMENTS
    # --------------------------------------------------

    for i, brand in enumerate(brands):

        # Each brand receives one primary process
        process = processes[i % 4]

        # Start with the process operating calendar
        operating_days = list(process.default_operating_weekdays)

        # For the first 16 single-resource brands,
        # exclude the primary employee's mandatory weekly off.
        if i < 16:
            primary_weekly_off = i % 7

            operating_days = [
                weekday
                for weekday in operating_days
                if weekday != primary_weekly_off
            ]

        brand_process = BrandProcess(
            brand_id=brand.id,
            process_id=process.id,
            min_staff=1,
            operating_weekdays=operating_days,
            operates_on_public_holidays=(
                process.default_operates_on_public_holidays
            )
        )

        db.add(brand_process)
        db.flush()

        # 80% single-resource, 20% multi-resource
        count = 1 if i < 16 else 2 + (i % 2)

        base = i

        for k in range(count):

            if k == 0:
                employee = employees[base]
            else:
                employee = employees[
                    20 + ((i - 16) * 2 + k - 1) % 10
                ]

            assignment = EmployeeAssignment(
                employee_id=employee.id,
                brand_process_id=brand_process.id,
                role=(
                    AssignmentRole.PRIMARY
                    if k == 0
                    else AssignmentRole.BACKUP
                ),
                priority=k * 10
            )

            db.add(assignment)

        # Saturday peak staffing rule
        if i == 16:
            db.add(
                CoverageRule(
                    brand_process_id=brand_process.id,
                    weekday=5,
                    min_staff=2,
                    note="Saturday peak coverage"
                )
            )

        # Campaign day staffing rule
        if i == 17:
            db.add(
                CoverageRule(
                    brand_process_id=brand_process.id,
                    specific_date=date(2026, 12, 15),
                    min_staff=2,
                    note="Campaign day staffing"
                )
            )

    # --------------------------------------------------
    # 7. PUBLIC HOLIDAYS
    # --------------------------------------------------

    db.add(
        PublicHoliday(
            holiday_date=date(2026, 12, 25),
            name="Christmas"
        )
    )

    db.add(
        PublicHoliday(
            holiday_date=date(2026, 12, 31),
            name="Year-end holiday"
        )
    )

    db.add(
        PublicHoliday(
            holiday_date=date(2026, 12, 24),
            name="Brand-specific closure",
            brand_id=brands[0].id
        )
    )

    # --------------------------------------------------
    # 8. EMPLOYEE MANDATORY WEEKLY OFF
    # --------------------------------------------------

    for i, employee in enumerate(employees):

        db.add(
            EmployeeAvailability(
                employee_id=employee.id,
                kind=AvailabilityKind.WEEKLY_OFF,
                weekday=i % 7,
                is_mandatory=True,
                reason="Contractual weekly off"
            )
        )

    # --------------------------------------------------
    # 9. COMMIT
    # --------------------------------------------------

    db.commit()

    print("Seed complete!")
    print("Employees: 34")
    print("Pods: 4")
    print("Brands: 20")
    print("Processes: 4")
    print("Brand-process pairs: 20")
    print("Login: admin@rosteriq.demo / RosterIQ@2026")

except SystemExit:
    pass

except Exception:
    db.rollback()
    raise

finally:
    db.close()
