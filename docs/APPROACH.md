# RosterIQ — Technical Approach

## Product objective
Create a monthly staffing plan that can explain why an employee was assigned, why a process is short-staffed, and which rules prevented an allocation. The system must prefer a transparent incomplete draft over a roster that silently violates mandatory constraints.

## Domain boundaries
- **Organisation**: pods own employees and brands; pod lead is represented once on the pod.
- **Work catalogue**: processes are reusable templates. A brand/process pair owns the real operating calendar, holiday behaviour, minimum staffing and optional shift window.
- **Eligibility**: employee assignments express primary or backup eligibility and priority. This is separate from the actual roster assignment.
- **Availability**: weekly offs and date-range unavailability are independent from brand/process opening days. Leave requests have pending/approved/rejected states.
- **Roster**: a unique year/month draft contains one employee/date entry and zero or more brand/process assignments.
- **Conflicts**: stable fingerprints allow repeated validation to reconcile an existing issue and preserve acknowledgement.

## Generation sequence
1. Replace an existing draft for the selected month; do not overwrite a published month.
2. Load active employees, active brands/process pairs, eligibility, leave, availability and holiday data.
3. Create a day entry for each active employee for every date in the month.
4. Apply approved leave/comp-off, unavailability and mandatory weekly off as hard blocks.
5. For each open brand/process/date, resolve minimum staffing using date override, weekday override, then default.
6. Consider eligible primary employees in priority order, then backups. Exclude hard-blocked people and skip overlapping shifts when shift windows exist.
7. Move a preferred weekly off only if a mandatory coverage assignment is made, and leave an explanatory note.
8. Record any shortfall as a critical coverage conflict. Pending leave overlapping assigned work is a warning, not a hard block.
9. Revalidation reconciles coverage issues after manual edits. Critical conflicts require a manager acknowledgement reason before publish; employee-level hard-rule violations still block publish.

## Why a deterministic greedy engine first?
It is easy to test, debug and explain, and gives predictable results from identical inputs. It does not claim to solve a global optimum. A future constraint-solver adapter can optimise fairness, workload and preference satisfaction without changing the core domain model or API contract.

## Quality and safety principles
- Database constraints protect key invariants even when requests bypass the UI.
- API role checks protect manager-only operations.
- Passwords are stored as PBKDF2-HMAC-SHA256 hashes; raw passwords are never persisted.
- Tokens are signed and expire after seven days. Set a strong random `JWT_SECRET` before deployment.
- Published rosters are read-only in the current API.
- Critical coverage problems remain visible; acknowledgement is an explicit auditable state, not a deletion of the problem.

## Known trade-offs
The current demo uses a compact seed portfolio and a first-pass greedy scheduler. It does not yet include OR-Tools optimisation, fairness scoring, notifications, export workflows, password reset, rate limiting or full master-data forms in the UI. The API exposes core master-data operations for continued development.
