# RosterIQ â€” Smart Roster Management System

**A Rules-First Workforce Scheduling and Roster Management Platform**

RosterIQ is a monthly workforce roster planner designed for multi-brand operations. It helps operations managers manage employees, pods, brands, processes, availability, staffing requirements, and monthly schedules through a deterministic and explainable scheduling engine.

The system separates brand/process operating calendars from employee availability, generates monthly roster drafts, identifies staffing gaps, supports manual adjustments, and controls roster publication through conflict validation.

### What Is Included

- **PostgreSQL data model**: 17 normalized tables, foreign keys, check constraints, uniqueness rules and an Alembic initial migration.
- **FastAPI backend**: Authentication, role checks, master-data endpoints, leave decisions, roster generation, validation, acknowledgement, publishing and reports.
- **Deterministic scheduler**: Applies date-specific coverage rules before weekday overrides and default minimum staffing; respects approved leave, unavailability and mandatory weekly offs.
- **Roster views**: Company, pod, employee, brand and process API views.
- **Dashboard UI**: Overview, monthly roster history, roster detail, employees, brands/processes, leave requests and conflict centre.
- **Demo data**: 34 employees, 4 pods, 20 brands, 4 processes, 20 brand/process pairs and a 16/4 single-resource/multi-resource brand split.
- **Tests**: Original Phase 1 database and migration tests retained.

## Application Preview

### Dashboard Overview

![RosterIQ Dashboard](docs/screenshots/dashboard.webp)

The RosterIQ dashboard provides an overview of workforce operations, including active employees, brands, processes, pods, roster status, and open conflicts.
## 1. Project Overview

Managing employee schedules across multiple brands and operational processes requires more than assigning employees to working days. Each brand/process combination may have different operating days, staffing requirements, and eligible employees.

RosterIQ addresses these challenges by providing:

- Centralised employee, pod, brand, and process management.
- Independent operating calendars for each brand/process combination.
- Primary and backup employee eligibility.
- Monthly roster generation.
- Leave, comp-off, weekly-off, and availability handling.
- Minimum staffing validation.
- Conflict detection and manager acknowledgement.
- Multiple roster views for operational review.

The application follows a rules-first approach: mandatory business constraints are enforced, preferences are considered where possible, and unresolved staffing gaps are reported instead of being silently ignored.

## 2. What Is Included

| Component | Implementation |
|---|---|
| Database | PostgreSQL with 17 normalized tables |
| Backend | FastAPI and SQLAlchemy |
| Frontend | HTML, CSS and JavaScript |
| Authentication | Signed bearer-token authentication and role checks |
| Scheduling | Deterministic roster-generation engine |
| Validation | Coverage and employee-level conflict detection |
| Migrations | Alembic |
| Deployment | Docker-compatible application deployment |

### Sample Dataset

The application includes a fictional operational dataset:

| Dataset component | Count |
|---|---:|
| Employees | 34 |
| Operational pods | 4 |
| Brands | 20 |
| Processes | 4 |
| Brand/process pairs | 20 |
| Single-resource brands | 16 |
| Multi-resource brands | 4 |

The sample dataset follows a 16/4 single-resource and multi-resource brand split.

## 3. Key Features

### Workforce Management
- Employee and operational pod management.
- Brand and process configuration.
- Employee eligibility and assignment management.
- Primary and backup resource relationships.

### Operating Calendar Configuration
- Independent operating weekdays for each brand/process.
- Public holiday operating rules.
- Company-wide and brand-specific holidays.
- Default minimum staffing requirements.
- Weekday-specific and date-specific coverage overrides.

### Monthly Roster Generation
- Generate a monthly roster draft.
- Evaluate operating days and employee eligibility.
- Respect approved leave, comp-off, unavailability, and mandatory weekly offs.
- Prioritise primary resources before backup resources.
- Consider preferred weekly offs when coverage permits.
- Identify insufficient staffing.

### Conflict Management
- Coverage gaps.
- Insufficient staffing.
- Employee unavailability conflicts.
- Mandatory weekly-off violations.
- Assignments on non-working days.
- Overlapping shift assignments.
- Revalidation after manual roster changes.

### Roster Views
- Company-wise view.
- Pod-wise view.
- Employee-wise view.
- Brand-wise view.
- Process-wise view.

### Manager Workflow
- Review generated rosters.
- Edit employee day status and notes.
- Add eligible brand/process assignments.
- Validate roster changes.
- Acknowledge critical conflicts with a written reason.
- Publish a roster after critical conflicts have been acknowledged.

## 4. Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | Signed bearer tokens |
| API documentation | FastAPI / OpenAPI |
| Containerisation | Docker, Docker Compose |
| Testing | Pytest and database/migration tests |

## 5. System Architecture

The application follows a layered architecture.

```text
             Operations Manager
                     |
                     v
              RosterIQ Frontend
                     |
                     v
                FastAPI API
                     |
        +------------+------------+
        |            |            |
        v            v            v
    Security     Scheduler    Validation
    & Roles       Engine      & Conflicts
        |            |            |
        +------------+------------+
                     |
                     v
                SQLAlchemy
                     |
                     v
                 PostgreSQL
```

### Core Data Model

The database uses 17 normalized tables with foreign keys, check constraints, uniqueness rules, and Alembic migration support.

Important entities include:

- **Employee:** Workforce member and employee details.
- **Pod:** Operational team and its lead.
- **Brand:** Client or business account.
- **Process:** Type of operational work.
- **BrandProcess:** Brand-specific process configuration, operating calendar, and default staffing requirement.
- **EmployeeAssignment:** Employee eligibility for a brand/process combination, including primary or backup role.
- **Availability:** Employee weekly-off and unavailability rules.
- **CoverageRule:** Weekday-specific or date-specific staffing overrides.
- **Roster:** Monthly roster and publication status.
- **RosterEntry:** Employee's daily roster status.
- **RosterAssignment:** Brand/process work allocated to a roster entry.
- **Conflict:** Detected roster issues and their acknowledgement status.

A roster entry represents an employee's status for a date. Brand/process assignments are stored separately, allowing an employee to have multiple eligible responsibilities on the same day, subject to configured shift constraints.

## 6. Scheduling Engine and Business Rules

RosterIQ uses a deterministic, rules-first scheduling engine rather than opaque AI-generated schedules.

### 6.1 Operating Calendars

Each brand/process combination has its own operating calendar.

The scheduler evaluates:

- Configured operating weekdays.
- Whether the process operates on public holidays.
- Company-wide holidays.
- Brand-specific holidays.

This avoids assuming that all brands and processes operate on the same days.

### 6.2 Minimum Staffing Precedence

The minimum staffing requirement is resolved in this order:

1. Specific-date coverage override.
2. Weekday coverage override.
3. Brand/process default minimum.

A minimum requirement of zero means the brand/process does not require staffing on that date.

### 6.3 Hard Constraints and Preferences

**Hard constraints:**
- Approved leave.
- Approved comp-off.
- Mandatory weekly offs.
- Employee unavailability.

These constraints are not overridden to satisfy coverage.

**Preferences:**
- Preferred weekly offs.

Preferred weekly offs may be moved when staffing requires it. The roster entry retains an explanatory note.

### 6.4 Resource Allocation

The scheduler:

1. Loads active employee assignments.
2. Processes each date and operating brand/process combination.
3. Considers primary resources before backup resources.
4. Checks employee availability and daily status.
5. Checks configured shift overlap constraints.
6. Allocates eligible employees until the minimum staffing requirement is met or no eligible resource remains.

### 6.5 Conflict Handling

When the staffing requirement cannot be satisfied, the scheduler records a critical coverage conflict.

The conflict includes the affected date, brand/process, required staffing, assigned staffing, and suggested corrective actions.

The system does not silently mark an incomplete roster as valid.

### 6.6 Publication Rules

A roster is generated as a draft first.

Open critical conflicts block publication. An operations manager must acknowledge each critical conflict with a written reason before publication.

Acknowledgement records the manager's decision; it does not erase the underlying conflict.

### 6.7 Manual Changes and Revalidation

Managers can manually update roster entries and add eligible brand/process assignments.

The validation workflow checks employee-level constraints and reconciles coverage conflicts against the current roster. Acknowledgements are retained for unchanged conflict fingerprints.

---

# 7. Tell Us How You Think — Design Answers

The following answers explain the data-modelling decisions, scheduling approach, constraints, trade-offs, and future scalability of RosterIQ.

### Q1. How did you model the problem?

The model separates people, their eligibility, client work, and operating calendars.

Employees and pods represent the organisation. Brands and processes describe the operational work. The `brand_processes` table connects a brand with a process and stores its operating calendar and default staffing requirement.

The `employee_assignments` table defines which employees are eligible for each brand/process combination and whether their role is primary or backup.

Roster storage is divided into two levels:

- `roster_entries` represent an employee's daily status.
- `roster_assignments` represent one or more brand/process responsibilities assigned to that employee on that date.

This structure avoids duplicating employee-day status when an employee handles multiple eligible processes.

### Q2. How are operating days represented?

Each brand/process combination stores an explicit list of operating weekdays and whether it operates on public holidays.

This avoids incorrectly assuming that every brand or process follows the same calendar.

Holiday records support company-wide and brand-specific holidays. The scheduler evaluates these rules independently for each brand/process combination.

### Q3. How do you distinguish hard constraints from preferences?

I separated mandatory scheduling constraints from employee preferences.

**Hard constraints** include approved leave, approved comp-off, unavailability windows, and mandatory weekly offs. These prevent an employee from being assigned work on the affected date.

**Preferences** include preferred weekly offs. These may be moved when staffing requires it, with an explanatory note retained in the roster.

This ensures that the scheduling engine does not silently override mandatory employee availability rules.

### Q4. How does the generator allocate employees?

The first implementation uses a deterministic greedy scheduling strategy.

For each date and operating brand/process combination, the scheduler:

1. Loads eligible active employee assignments.
2. Sorts resources by assignment priority.
3. Considers primary resources before backup resources.
4. Excludes employees blocked by hard constraints.
5. Checks configured shift overlap conditions.
6. Allocates resources until the required staffing level is reached.

If no further eligible employee is available, the system records the staffing gap.

The deterministic approach makes allocation decisions easier to reproduce, inspect, and explain.

### Q5. What happens when there is not enough staff?

The system generates a draft rather than pretending the roster is complete.

It records a critical `COVERAGE_GAP` or `INSUFFICIENT_STAFFING` conflict with required and assigned staffing counts and suggested corrective actions.

Open critical conflicts prevent publication. An operations manager must review and acknowledge them with a written reason before publishing the roster.

### Q6. How are manual edits handled?

Manual day-status changes and eligible assignment additions are persisted against the roster.

The validation workflow checks employee-level scheduling constraints and reconciles coverage conflicts against the edited roster.

An assignment can only be added when the employee is eligible for that brand/process combination.

This allows managers to make operational adjustments while retaining validation and publication controls.

### Q7. How would this scale to more complex scheduling?

The current data model separates workforce information, eligibility, availability, operating calendars, and roster assignments.

For larger and more complex scheduling requirements, I would extend the system with:

- Role and skill-based eligibility.
- Shift templates and workload limits.
- Fairness scores and workload balancing.
- More advanced backup-resource pools.
- Additional approval workflows.
- Background roster-generation jobs.
- Database indexing and query optimisation.

The deterministic engine could be replaced or supplemented with a constraint solver such as Google OR-Tools while keeping the API and persisted roster representation stable.

### Q8. What trade-offs did you make?

Reliability and explainability take priority over opaque optimisation.

The current engine is deterministic and relatively easy to inspect. It applies mandatory constraints, uses primary-before-backup allocation, and reports infeasible coverage instead of promising a perfect roster.

It does not yet solve a global mathematical optimisation problem, automatically repair every infeasible roster, or provide production-grade notification delivery.

These are explicit future improvements rather than hidden assumptions about the current implementation.

---

## 8. API Endpoints

The backend exposes REST endpoints for authentication, master data, scheduling, validation, and reporting.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Authenticate and receive bearer token |
| GET | `/api/auth/me` | Retrieve current user |
| GET/POST/PATCH | `/api/pods` | Pod management |
| GET/POST/PATCH | `/api/employees` | Employee management |
| GET/POST/PATCH | `/api/brands` | Brand management |
| GET/POST/PATCH | `/api/processes` | Process catalogue |
| GET/POST/PATCH | `/api/brand-processes` | Brand/process configuration |
| GET/POST/PATCH | `/api/assignments` | Employee eligibility |
| GET/POST/PATCH | `/api/availability` | Weekly offs and unavailability |
| GET/POST/PATCH | `/api/coverage-rules` | Staffing overrides |
| GET/POST | `/api/leaves` | Submit/list leave requests |
| PATCH | `/api/leaves/{id}/decision` | Approve or reject leave |
| POST | `/api/rosters/generate` | Generate monthly roster |
| GET | `/api/rosters/{id}` | Retrieve roster details |
| GET | `/api/rosters/{id}/view/{type}` | Retrieve roster projections |
| PATCH | `/api/rosters/entries/{id}` | Update roster entry |
| POST | `/api/rosters/entries/{id}/assignments` | Add eligible assignment |
| GET | `/api/rosters/{id}/validate` | Reconcile and validate roster |
| POST | `/api/conflicts/{id}/acknowledge` | Acknowledge critical conflict |
| POST | `/api/rosters/{id}/publish` | Publish roster |
| GET | `/api/dashboard` | Dashboard summary |
| GET | `/api/audit-logs` | Retrieve manager-visible audit events |
| GET | `/api/reports/coverage/{id}` | Coverage report |

Authenticated endpoints require a bearer token. Manager-only operations require an authorised `OPS_MANAGER` account.

---

## 9. Local Setup

### Prerequisites

- Python 3.11 or 3.12.
- PostgreSQL 16 or Docker Desktop.
- Git.
- Docker Compose (recommended).

### Option A — Docker Setup

Clone the repository and enter the project directory.

```bash
git clone <repository-url>
cd RosterIQ
```

Copy the environment template:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure strong local values for `POSTGRES_PASSWORD` and `JWT_SECRET` in `.env`.

Start the application:

```bash
docker compose up --build -d
```

Seed the demo dataset:

```bash
docker compose exec api python scripts/seed_demo.py
```

Open:

- Application: `http://localhost:8000`
- API documentation: `http://localhost:8000/docs`

### Option B — Local Backend Setup

Create and activate a virtual environment:

```bash
cd backend
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure `DATABASE_URL` and `JWT_SECRET` using the root `.env` file.

Run database migrations and seed demo data:

```bash
python -m alembic upgrade head
python scripts/seed_demo.py
```

Start the backend:

```bash
python -m uvicorn app.main:app --reload
```

Open `http://localhost:8000`.

---

## 10. Environment Variables and Security

The repository includes `.env.example` as a configuration template.

Configure the required environment variables for the selected environment, including:


## 10. Environment Variables and Security

The repository includes `.env.example` as a configuration template.

Configure the required environment variables for the selected environment, including:

- `DATABASE_URL`
- `JWT_SECRET`
- `POSTGRES_PASSWORD`
- Application-specific demo/admin configuration used by the seed and deployment setup.

Never commit `.env`, database passwords, JWT secrets, access tokens, or production credentials.

For public deployment, use strong secrets, HTTPS, persistent database storage, appropriate CORS restrictions, and controlled demo access.

---

## 11. Testing

The repository retains the original Phase 1 database and migration tests.

Run the backend test suite from the backend directory:

```bash
pytest
```

Important scheduling scenarios for automated test coverage include:

- Single-resource brand unavailability.
- Multi-resource brand coverage.
- Mandatory weekly-off constraints.
- Approved leave and comp-off.
- Public holiday operating rules.
- Date-specific and weekday-specific staffing overrides.
- Insufficient staffing and critical conflict handling.
- Manual changes followed by revalidation.
- Publication restrictions.

---

## Scheduling Rules and Decisions

1. **Operating calendars are per brand/process** (`brand_processes.operating_weekdays`, `operates_on_public_holidays`). A process can run seven days, weekdays only, or another selected set. Brand-specific and company-wide holidays are supported.
2. **Minimum staffing precedence** is specific date, then weekday, then brand/process default. A minimum of zero closes that brand/process for the selected day.
3. **Hard constraints**: approved leave, comp-off, unavailability windows and mandatory weekly offs block work. These are never moved to solve a coverage gap.
4. **Preferences**: preferred weekly offs can move when staffing requires it. The roster entry retains an explanatory note.
5. **Eligibility**: only active employee assignments are considered; primary assignments are considered before backup assignments, using priority order.
6. **Shifts**: when shift windows are configured, overlapping shifts for the same employee are rejected by the scheduler and detected by validation.
7. **Unsatisfied coverage** is not silently accepted: the roster is generated as a draft with a `COVERAGE_GAP` or `INSUFFICIENT_STAFFING` critical conflict.
8. **Publishing**: open critical conflicts block publication. A manager must acknowledge each critical conflict with a written reason; acknowledgement does not erase the conflict.
9. **Manual changes**: revalidation reconciles coverage conflicts and retains acknowledgements for unchanged conflict fingerprints.

## Tell Us How You Think — Design Decisions

### 1. How did you model employees, brands, processes, pods, and their relationships?

I separated the organisation, work configuration, employee eligibility, and roster data into related entities.

- `employees` and `pods` represent the organisational structure.
- `brands` and `processes` define the client work.
- `brand_processes` connects a brand with a process and stores its operating weekdays, public-holiday behaviour, and default minimum staffing.
- `employee_assignments` defines which employees are eligible to work on specific brand/process combinations, including primary and backup assignments.
- The roster is represented using employee/date entries, with one or more brand/process assignments associated with each entry.

This relational structure avoids hardcoding brand-specific scheduling rules and allows new employees, brands, processes, and assignments to be configured through the application.

### 2. How does your system generate a roster and determine whether it satisfies the required constraints?

Roster generation uses a deterministic greedy scheduling strategy.

The generator processes each date and each operating brand/process combination. It determines the required staffing level using this precedence:

1. Date-specific coverage rule.
2. Weekday-specific coverage rule.
3. Default minimum staffing configured for the brand/process.

It then considers eligible employees, prioritising primary assignments before backup assignments and respecting assignment priority.

Before assigning an employee, the scheduler checks hard constraints such as approved leave, comp-off, unavailability, and mandatory weekly offs. It also checks overlapping shifts when shift windows are configured.

After generation, the roster remains a draft and is validated. Coverage gaps and insufficient staffing are recorded as critical conflicts instead of silently accepting incomplete coverage. Open critical conflicts prevent publication.

### 3. How did you handle the difference between single-resource brands and brands with multiple employees?

The system handles staffing through brand/process-level employee assignments rather than assuming that every brand has only one employee.

The demo dataset contains 20 brands: 16 single-resource brands and 4 multi-resource brands.

For single-resource brands, the eligible primary employee is considered first, followed by an eligible backup when available.

For multi-resource brands, multiple employee assignments can support the brand's process requirements. Employees may be assigned to different processes or provide additional coverage according to the configured assignments and minimum staffing rules.

This approach allows staffing requirements to vary by brand and process without changing the scheduling engine for each brand.

### 4. What happens when an employee manages all processes for a brand but is unavailable on a required working day?

The scheduler does not override hard availability constraints.

If the primary employee is unavailable because of approved leave, comp-off, a mandatory weekly off, or an unavailability rule, that employee is excluded from assignment.

The scheduler then considers eligible backup resources according to assignment priority.

If no eligible employee can satisfy the required staffing level, the roster is still generated as a draft, and the system records a `COVERAGE_GAP` or `INSUFFICIENT_STAFFING` critical conflict.

The operations manager can review the issue and make an appropriate staffing decision before publication.

### 5. How does your system handle conflicting requirements or insufficient staffing?

The system distinguishes between hard constraints and preferences.

Hard constraints, including approved leave, comp-off, unavailability, and mandatory weekly offs, cannot be overridden by the scheduler.

Preferred weekly offs are treated as preferences and may be moved when staffing requirements make it necessary. The roster retains an explanatory note when this happens.

When coverage cannot be satisfied, the system records a critical conflict with required and assigned staffing counts and suggested corrective actions.

Critical conflicts block publication until a manager acknowledges them with a written reason. Acknowledgement records the manager's decision; it does not erase the underlying conflict.

### 6. Which parts of the process did you automate, and which did you leave under human control? Why?

I automated the repetitive and rule-driven parts of roster management:

- Evaluating brand/process operating calendars and coverage requirements.
- Generating monthly roster drafts.
- Checking employee eligibility and availability constraints.
- Prioritising primary and backup assignments.
- Detecting coverage gaps and scheduling conflicts.
- Revalidating rosters after manual changes.

Human control is retained for operational decisions such as reviewing conflicts, making manual roster adjustments, approving leave requests, acknowledging critical issues, and publishing the roster.

I chose this separation because scheduling rules can be evaluated consistently by the system, while managers should remain responsible for decisions that affect actual operations. A conflict acknowledgement also remains auditable rather than silently changing the scheduling result.

### 7. If the company doubled its team and brand count, what would you change about your solution?

The current relational data model and configurable brand/process assignments provide a foundation for supporting a larger organisation.

For a significantly larger workload, I would focus on:

- Adding appropriate database indexes and reviewing query performance for employee assignments, roster entries, and conflict records.
- Optimising roster generation and validation to reduce repeated database queries.
- Processing larger scheduling workloads in controlled batches where appropriate.
- Introducing a constraint solver such as Google OR-Tools if the number of scheduling constraints and competing requirements grows substantially.
- Expanding automated tests to cover larger datasets, edge cases, and scheduling regressions.
- Improving monitoring and operational visibility for long-running roster generation tasks.

I would preserve the existing API and roster data model where practical so that scaling the scheduling engine would not require rebuilding the entire application.

### 8. If you had one additional week to work on this, what would you improve first?

My first priority would be expanding automated tests for the scheduling engine and its edge cases.

I would add scenarios covering unavailable primary employees, backup resource selection, multiple employees sharing coverage, overlapping shifts, changing coverage requirements, insufficient staffing, and validation after manual edits.

I would also test that critical conflicts are correctly reconciled and that publication remains blocked when unresolved critical issues exist.

I would prioritise this before adding more features because the reliability of generated rosters is more important than increasing the number of features. Once these scenarios are covered consistently, I would improve the manager workflow and reporting experience.


## 12. Demo Walkthrough (3–5 Minutes)

The demonstration should show the actual application workflow.

| Time | Demonstration |
|---|---|
| 0:00–0:30 | Introduce RosterIQ and the operational problem |
| 0:30–1:00 | Show dashboard and workforce configuration |
| 1:00–1:45 | Generate a monthly roster |
| 1:45–2:30 | Explore roster views and employee schedules |
| 2:30–3:15 | Show a staffing conflict and explain its cause |
| 3:15–4:15 | Demonstrate a manual change and its validation impact |
| 4:15–5:00 | Explain scheduling decisions and publication workflow |

The recording should demonstrate actual working behaviour. Untested scenarios should not be presented as completed features.

---

## 13. Known Limitations and Future Improvements

RosterIQ is an assessment implementation with an explainable scheduling baseline, not a claim of a fully optimised enterprise workforce-management platform.

Potential next improvements include:

- Global schedule optimisation and fairness balancing.
- More advanced backup-resource recommendations.
- Workload limits and skill-based eligibility.
- Automated roster regeneration after approved availability changes.
- Roster comparison and alternative planning.
- Additional approval workflows and notifications.
- CSV/Excel exports.
- Expanded automated tests and production monitoring.
- Improved audit-history and change-impact views.

The current scheduler intentionally prioritises deterministic behaviour and explainable conflict reporting over opaque optimisation.

---

## 14. Repository Structure

```text
## 14. Repository Structure

```text
RosterIQ/
├── backend/
│   ├── app/                  # FastAPI application, models, services and core
│   ├── alembic/              # Database migration history
│   ├── scripts/              # Demo data seeding
│   ├── tests/                # Backend tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   └── index.html            # Responsive operations console
├── docs/
│   ├── APPROACH.md
│   └── screenshots/
│       └── dashboard.webp
├── docker/
│   └── initdb/               # Database initialization
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## 15. Author

**Om Sharma**

BCA | Software Developer

---

## Acknowledgement

Built as part of the **DataStraw Tech Internship Assessment — Smart Roster Management System**.

The project focuses on modelling real operational constraints, implementing explainable scheduling logic, identifying staffing gaps, and giving operations managers control over important scheduling decisions.
