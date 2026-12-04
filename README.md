# RosterIQ — Smart Roster Management System

**A Rules-First Workforce Scheduling and Roster Management Platform**

RosterIQ is a monthly workforce roster planner designed for multi-brand operations. It helps operations managers manage employees, pods, brands, processes, availability, staffing requirements, and monthly schedules through a deterministic and explainable scheduling engine.

The system separates brand/process operating calendars from employee availability, generates monthly roster drafts, identifies staffing gaps, supports manual adjustments, and controls roster publication through conflict validation.

---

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
RosterIQ/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── services/
│   │   └── core/
│   ├── alembic/
│   ├── scripts/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   └── index.html
├── docs/
├── docker/
│   └── initdb/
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
