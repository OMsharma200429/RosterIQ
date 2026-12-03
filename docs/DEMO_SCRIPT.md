# RosterIQ — 4-minute demo script

**0:00–0:30 — Problem and overview**
“RosterIQ creates monthly staffing rosters across brands and processes. It keeps operating calendars separate from employee availability and explains coverage gaps instead of silently breaking mandatory rules.” Show the dashboard counts.

**0:30–1:10 — Data model**
Open Employees and Brands & Processes. Explain pods, primary/backup eligibility and the independent per-brand/process calendar. Mention the seeded 34 employees, 4 pods and 20 brands.

**1:10–2:10 — Generate**
Open Monthly rosters, select the demo month and click Generate roster. Explain that the engine resolves date-specific staffing overrides before weekday overrides and defaults; it applies approved leave, unavailability and mandatory weekly offs before selecting primary and backup resources.

**2:10–3:10 — Inspect and validate**
Open the generated roster. Filter employee entries and point out day statuses and brand/process assignments. Scroll to Detected conflicts. Explain the difference between a complete coverage target and the actual assigned headcount.

**3:10–4:00 — Acknowledge and publish**
Acknowledge one critical conflict with a written reason. Run Validate. Explain that open critical conflicts block publication and employee-level hard-rule violations cannot be bypassed by acknowledgement. If all critical issues are acknowledged and no hard-rule violations remain, publish the draft.

**Closing**
Show `/docs` to demonstrate the API and mention that the scheduling engine is deterministic and intentionally explainable; a global optimisation layer is a planned extension.
