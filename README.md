# RosterIQ — Smart Roster Management System

RosterIQ is a rules-first monthly workforce roster planner for multi-brand operations. It separates **brand/process operating calendars** from **employee availability**, generates a monthly draft, reports coverage gaps, supports manual adjustments, and blocks publication while critical conflicts remain unacknowledged.

## What is included

- **PostgreSQL data model**: 17 normalized tables, foreign keys, check constraints, uniqueness rules and an Alembic initial migration (retained from Phase 1).
- **FastAPI backend**: login/JWT-style signed bearer tokens, role checks, master-data endpoints, leave decisions, roster generation, validation, acknowledgement, publishing and reports.
- **Deterministic scheduler**: processes each date and brand/process independently; applies specific-date coverage override before weekday override before default minimum; honours approved leave, unavailability windows and mandatory weekly offs; tries primary resources before backups; moves preferred weekly offs only when coverage needs it; reports unfilled minimum staffing as a critical conflict.
- **Roster views**: company, pod, employee, brand and process API views.
- **Dashboard UI**: overview, monthly roster history, roster detail, employees, brands/processes, leave requests and conflict centre.
- **Demo data**: 34 employees, 4 pods, 20 brands, 4 processes, 20 brand/process pairs and a 16/4 single-resource/multi-resource brand split.
- **Tests**: original Phase 1 database/migration tests retained.

## Quick start (Docker — recommended)

1. Install Docker Desktop and start it.
2. Copy `.env.example` to `.env` in the project root.
3. Change `POSTGRES_PASSWORD` and `JWT_SECRET` in `.env`.
4. From the project root run:

   ```bash
   docker compose up --build -d
   docker compose exec api python scripts/seed_demo.py
   ```

5. Open `http://localhost:8000` for the UI and `http://localhost:8000/docs` for interactive API documentation.

Demo credentials:

Configure credentials using the project's environment configuration and seed script. Never use default credentials in production.

## Local backend setup (without Docker API container)

Use Python 3.11 or 3.12 and a running PostgreSQL 16 database.

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / WSL: source .venv/bin/activate
pip install -r requirements.txt
```

Set `DATABASE_URL` and `JWT_SECRET` (copy root `.env.example` to root `.env`), then:

```bash
python -m alembic upgrade head
python scripts/seed_demo.py
python -m uvicorn app.main:app --reload
```

Open `http://localhost:8000`.

## Key API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Authenticate and receive bearer token |
| GET | `/api/auth/me` | Current user |
| GET/POST/PATCH | `/api/pods` | Pod management |
| GET/POST/PATCH | `/api/employees` | Employee management |
| GET/POST/PATCH | `/api/brands` | Brand management |
| GET/POST/PATCH | `/api/processes` | Process catalogue |
| GET/POST/PATCH | `/api/brand-processes` | Per-brand process calendars and minimums |
| GET/POST/PATCH | `/api/assignments` | Primary and backup employee eligibility |
| GET/POST/PATCH | `/api/availability` | Weekly offs and unavailability |
| GET/POST/PATCH | `/api/coverage-rules` | Weekday/date minimum staffing overrides |
| GET/POST | `/api/leaves` | Submit/list leave requests |
| PATCH | `/api/leaves/{id}/decision` | Approve or reject a request |
| POST | `/api/rosters/generate` | Generate a month `{ "year": 2026, "month": 12 }` |
| GET | `/api/rosters/{id}` | Full roster, entries and conflicts |
| GET | `/api/rosters/{id}/view/{company\|pod\|brand\|process\|employee}` | Roster projections |
| PATCH | `/api/rosters/entries/{id}` | Manually change a day status/note |
| POST | `/api/rosters/entries/{id}/assignments` | Add an eligible brand/process assignment |
| GET | `/api/rosters/{id}/validate` | Reconcile coverage and validate edits |
| POST | `/api/conflicts/{id}/acknowledge` | Acknowledge a critical conflict with a reason |
| POST | `/api/rosters/{id}/publish` | Publish after critical conflicts are acknowledged |
| GET | `/api/dashboard` | Operational summary |
| GET | `/api/audit-logs` | Latest 500 manager-visible audit events |
| GET | `/api/reports/coverage/{id}` | Coverage counts by brand/process |

All API endpoints except `/api/health` and login require an `Authorization: Bearer <token>` header. Manager-only changes require an `OPS_MANAGER` account. The demo seed creates the manager account.

## Scheduling rules and decisions

1. **Operating calendars are per brand/process** (`brand_processes.operating_weekdays`, `operates_on_public_holidays`). A process can run seven days, weekdays only, or another selected set. Brand-specific and company-wide holidays are supported.
2. **Minimum staffing precedence** is specific date → weekday → brand/process default. A minimum of zero closes that brand/process for the selected day.
3. **Hard constraints**: approved leave, comp-off, unavailability windows and mandatory weekly offs block work. These are never moved to solve a coverage gap.
4. **Preferences**: preferred weekly offs can move when staffing requires it. The roster entry retains an explanatory note.
5. **Eligibility**: only active employee assignments are considered; primary assignments are considered before backup assignments, using priority order.
6. **Shifts**: when shift windows are configured, overlapping shifts for the same employee are rejected by the scheduler and detected by validation.
7. **Unsatisfied coverage** is not silently accepted: the roster is generated as a draft with a `COVERAGE_GAP` or `INSUFFICIENT_STAFFING` critical conflict.
8. **Publishing**: open critical conflicts block publication. A manager must acknowledge each critical conflict with a written reason; acknowledgement does not erase the conflict.
9. **Manual changes**: revalidation reconciles coverage conflicts and retains acknowledgements for unchanged conflict fingerprints.

## Tell Us How You Think — design answers

### 1. How did you model the problem?
The model separates people, their eligibility, client work, and calendars. `employees` and `pods` model the organisation; `brands` and `processes` describe work; `brand_processes` stores the operating calendar and default coverage for a specific brand/process pair; `employee_assignments` defines primary and backup eligibility. The roster uses two layers: a person/date entry and one or more brand/process assignments beneath it.

### 2. How are operating days represented?
Each brand/process pair stores an explicit list of operating weekdays and whether it operates on public holidays. This avoids incorrectly assuming that every brand or process shares the same calendar. Holiday rows can be company-wide or brand-specific.

### 3. How do you distinguish hard constraints from preferences?
Mandatory weekly offs, approved leave, comp-off and unavailability are hard constraints. Preferred weekly offs are preferences and may be moved to protect minimum staffing. The scheduler does not silently override a hard constraint.

### 4. How does the generator allocate employees?
The first implementation uses a deterministic greedy strategy. It walks each date and each operating brand/process pair, sorts eligible employees by assignment priority, tries primary resources first, then backup resources, and excludes employees blocked by hard constraints. Where a shift window exists, overlapping assignments are skipped.

### 5. What happens when there is not enough staff?
The system creates a draft rather than pretending the roster is complete. It records a critical coverage gap or insufficient-staffing conflict with required and assigned counts and suggested corrective actions. Critical open conflicts prevent publication.

### 6. How are manual edits handled?
Manual day-status changes and assignment additions are persisted as manual changes. The validation endpoint checks day-level constraints and reconciles coverage conflicts against the edited roster. An assignment can only be added when the employee is eligible for that brand/process.

### 7. How would this scale to more complex scheduling?
The schema is designed to accommodate richer rules such as role skills, shift templates, workload caps, fairness scores, time-off preferences, backup pools and approval workflows. The deterministic engine can be replaced or supplemented by a constraint solver (for example OR-Tools) while keeping the API and persisted roster representation stable.

### 8. What trade-offs did you make?
Reliability and explainability take priority over opaque optimisation. The current engine is intentionally deterministic and easy to inspect. It does not yet solve a global mathematical optimisation problem, automatically repair every infeasible roster, or provide production-grade notification delivery. Those are explicit next steps rather than hidden assumptions.

## Demo walkthrough (3–5 minutes)

1. Sign in with the demo manager.
2. Show the dashboard and employee/brand counts.
3. Open Monthly rosters, select a month and generate a draft.
4. Open the roster and filter entries; point out working and non-working days.
5. Show the conflict centre and explain that the engine surfaces under-staffed brand/process dates.
6. Acknowledge a critical conflict with a reason, run validation, then publish only when all critical conflicts have been acknowledged.
7. Open `/docs` briefly to show the underlying API and data model endpoints.

## Deployment notes

- The included Docker Compose stack runs PostgreSQL and the FastAPI app together. A single Railway service with PostgreSQL, or another Docker-compatible host, can run the same container.
- Set a strong `JWT_SECRET`, strong database credentials, and a non-demo admin password before public deployment.
- Configure HTTPS and restrict CORS origins before production use. The sample CORS policy is permissive for local evaluation.
- For a public evaluation deployment, seed demo data once and keep the database persistent. Do not run the seed script on every restart.

## Known limitations / next iteration

- The scheduler is deterministic greedy, not a global optimiser; it surfaces infeasible coverage instead of promising a perfect solution.
- Demo dataset is intentionally compact and uses a simplified brand/process portfolio; real operational data should replace it.
- The first UI focuses on roster inspection and manager workflow; full create/edit forms for every master-data entity can be added on top of the documented CRUD APIs.
- Notifications, approvals beyond leave decisions, exports, advanced fairness metrics, workload caps and audit-history UI are future enhancements.
- Production hardening still requires secret rotation, stricter CORS, HTTPS, rate limiting, password reset and operational monitoring.

## Repository structure

```text
rosteriq/
├── backend/
│   ├── app/                 # FastAPI, SQLAlchemy models, scheduler, security
│   ├── alembic/             # Database migration history
│   ├── scripts/             # Demo data seeding
│   ├── tests/               # Phase 1 model and migration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/index.html      # Responsive operations console
├── docker/initdb/           # Test database bootstrap
├── docker-compose.yml
├── .env.example
└── README.md
```
