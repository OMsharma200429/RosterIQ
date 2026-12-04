# RosterIQ â€” Technical Approach

## 1. Problem Understanding

RosterIQ is a monthly workforce scheduling system designed for multi-brand operations. The main challenge is to assign employees to brand-specific processes while maintaining minimum staffing coverage and respecting employee availability.

A valid roster must consider multiple factors together:

- Brand and process operating days.
- Minimum staffing requirements.
- Employee assignments and resource eligibility.
- Approved leaves and comp-offs.
- Mandatory and preferred weekly offs.
- Employee unavailability.
- Shift overlaps and coverage gaps.

The objective was to build a system that does more than generate a calendar. It should help operations managers create, inspect, validate, adjust, and publish monthly rosters.

## 2. Solution Overview

I built RosterIQ as a rules-first roster management application.

The system separates two important concepts:

1. **Operational requirements:** When a brand/process operates and how many employees it requires.
2. **Employee availability:** When an employee can or cannot work.

This separation allows each brand to follow its own operating calendar without making employee scheduling rules dependent on a single company-wide schedule.

The application supports monthly roster generation, multiple roster views, manual adjustments, conflict detection, and controlled publication.

## 3. Technology and Architecture

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | HTML, CSS, JavaScript | Dashboard, management screens and roster interaction |
| Backend | Python, FastAPI | REST APIs, business rules and application logic |
| Database | PostgreSQL 16 | Persistent storage and relational data |
| ORM | SQLAlchemy | Database models and queries |
| Migrations | Alembic | Database schema versioning |
| Deployment | Docker, Render | Containerised deployment and public application hosting |

### Architecture flow

```text
Operations Manager
        |
        v
Frontend (HTML / CSS / JavaScript)
        |
        v
FastAPI REST API
        |
        +----------------------+
        |                      |
        v                      v
Business Services       Scheduling Engine
        |                      |
        +----------+-----------+
                   |
                   v
          SQLAlchemy ORM
                   |
                   v
             PostgreSQL
```

The backend keeps API routes separate from business and scheduling logic. This makes the core scheduling behaviour easier to maintain and test independently from the user interface.

## 4. Data Modelling Approach

The application uses a relational PostgreSQL database with 17 normalized tables.

The main entities are:

- **Employee:** Stores employee information and pod association.
- **Pod:** Groups employees under operational ownership.
- **Brand:** Represents a client or business account.
- **Process:** Represents an operational workflow such as Customer Support.
- **BrandProcess:** Connects a brand with a process and stores its operating rules and minimum staffing requirement.
- **Employee Assignment:** Defines which employees are eligible for a brand/process and their primary or backup role.
- **Employee Availability:** Stores weekly offs and unavailability rules.
- **Leave Request:** Tracks leave and comp-off requests and their approval status.
- **Coverage Rule:** Defines date-specific or weekday-specific staffing overrides.
- **Roster:** Represents a monthly roster.
- **Roster Entry:** Stores an employee's status for a particular date.
- **Roster Assignment:** Records the brand/process work allocated to an employee on a roster date.
- **Conflict:** Stores detected scheduling and coverage issues.

Foreign keys and database constraints help maintain relationships and prevent inconsistent records.

The BrandProcess entity is particularly important because operating rules belong to a specific brand and process combination, rather than being applied globally.

## 5. Scheduling Algorithm

RosterIQ uses a deterministic, greedy scheduling approach.

Instead of relying on random assignment, the engine evaluates scheduling requirements in a predictable sequence.

### Generation workflow

1. Load employees, brand/process configurations, assignments, availability rules, approved leaves, and public holidays.
2. Create a monthly roster and employee-day entries.
3. Apply employee restrictions, including approved leave, comp-off, unavailability, and mandatory weekly offs.
4. Identify brand/process combinations that operate on each date.
5. Determine the required staffing level.
6. Evaluate eligible primary employees first, followed by backup resources.
7. Check employee availability and shift overlap before assigning work.
8. Record a conflict when the required staffing level cannot be achieved.
9. Persist the generated roster and associated conflicts.

### Staffing requirement priority

The engine determines minimum staffing using this order:

1. Date-specific CoverageRule.
2. Weekday-specific CoverageRule.
3. Default BrandProcess minimum staffing.

This allows operations managers to configure exceptions without changing the default requirement.

### Employee selection

Primary resources are considered before backup resources. The engine checks employee-level restrictions and existing assignments before allocating work.

Preferred weekly offs may be moved when coverage requirements need it, while mandatory weekly offs remain hard restrictions.

If shift timing is missing for either assignment, the overlap check handles the case conservatively and treats it as a conflict.

## 6. Conflict Detection and Validation

Conflict detection is a core part of the application.

The system identifies issues such as:

- Coverage gaps.
- Insufficient staffing.
- Approved leave conflicts.
- Unavailability violations.
- Mandatory weekly-off violations.
- Assignments on non-working days.
- Overlapping shifts.
- Multiple assignments where missing shift timings prevent safe overlap verification.

The validation process also checks manual roster changes against employee-level restrictions.

Conflicts are persisted with details, severity, status, and suggested actions so that managers can review them.

Critical conflicts must be resolved or explicitly acknowledged with a written reason before a roster can be published.

This approach keeps automation responsible for identifying issues while leaving operational decisions and approvals under human control.

## 7. Manual Control and Publication

Automatic generation provides an initial monthly roster, but operations managers retain control over manual changes.

The application supports reviewing roster entries, changing employee allocations, validating changes, reviewing conflicts, and publishing the roster.

Publication is gated by critical conflict status. Acknowledgement requires a reason, providing an explicit record of the manager's decision.

This balance avoids treating an automatically generated roster as correct without review.

## 8. Demo Dataset and Scale

The seeded demonstration environment contains:

- 34 employees.
- 4 operational pods.
- 20 brands.
- 4 operational processes.
- 20 brand/process combinations.
- 16 single-resource brands and 4 multi-resource brands.

This dataset demonstrates both dedicated single-employee accounts and brands that require multiple employees.

The structure is designed to support additional employees, brands, processes, and scheduling rules through data configuration rather than hardcoding each brand into the scheduling logic.

## 9. Key Engineering Decisions

| Decision | Reason |
|---|---|
| Relational database | Maintains consistent relationships between employees, brands, processes, and rosters. |
| Separate BrandProcess configuration | Allows different operating calendars and staffing rules for each brand/process. |
| Deterministic scheduling | Makes roster generation predictable and easier to debug. |
| Primary and backup resources | Supports coverage when primary resources are unavailable. |
| Separate validation logic | Allows manual changes to be checked independently of initial generation. |
| Conflict persistence | Makes scheduling issues visible and reviewable. |
| Human-controlled publication | Prevents unresolved critical conflicts from being silently published. |
| Database migrations | Keeps schema changes version-controlled and reproducible. |

## 10. Trade-offs and Future Improvements

The current scheduler prioritises reliable constraint handling and predictable results over global optimisation.

A deterministic greedy algorithm is simpler to inspect and debug, but it does not guarantee the mathematically optimal distribution of assignments across the entire month.

With additional development time, I would prioritise:

1. Better fairness and workload balancing across employees.
2. More comprehensive automated tests for complex scheduling scenarios.
3. Improved impact previews when availability or assignments change.
4. Automatic revalidation and targeted roster repair after approved changes.
5. Performance optimisation and background processing for larger teams.
6. Export options and richer operational reports.

## 11. Conclusion

RosterIQ was built around the operational problem of maintaining reliable workforce coverage across multiple brands, processes, and employee groups.

The key design priority was to keep scheduling rules explicit, separate operational requirements from employee availability, detect conflicts clearly, and retain human oversight before publication.

The result is a deployable roster management application with a configurable relational data model, deterministic scheduling engine, validation workflow, and conflict management.

---

**Author:** Om Sharma
**Project:** RosterIQ â€” Smart Roster Management System
**Assessment:** DataStraw Tech Internship Assessment
