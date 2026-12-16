# Project Tracker

| Task | Owner | Status | Due Date | Notes |
|---|---|---|---|---|
| Phase 0: Setup (structure, venv, git, docs, hello-world Streamlit) | AI + Abdul | Done | Tue 8 Dec 2026 | Directory layout, `.gitignore`, docs, `.venv`, Streamlit smoke check passed |
| Phase 1: Load and reconcile (`cases`, `events`, `RECONCILIATION.md`) | AI + Abdul | Done | Wed 9 Dec 2026 | Streamed 251,734 cases & 1,595,923 events with 0 diff; `RECONCILIATION.md` written |
| Phase 2: Data quality and master data (`DATA_OWNERSHIP.md`, scorecard) | AI + Abdul | Done | Wed 9 Dec 2026 | Scored 10 DQ rules (`QUALITY_SCORECARD.md` + Parquet/CSV) and proposed `DATA_OWNERSHIP.md` |
| Phase 3: Process map and conformance (Q1, 10 traced cases) | AI + Abdul | Done | Thu 10 Dec 2026 | Answered Q1 (`3.77%` all / `2.36%` core R1-R5), built process maps & 10 hand-traced cases in `CONFORMANCE.md` |
| Phase 4: Bottlenecks (Q2 top 5 waits, rework counts) | AI + Abdul | Done | Thu 10 Dec 2026 | Computed p50/p90 waits by category/spend area/vendor (n>=30) & rework in `BOTTLENECKS.md` |
| Phase 5: Access and segregation of duties (Q3 ranked list) | AI + Abdul | Done | Fri 11 Dec 2026 | Human vs batch SoD matrix, Q3 ranked list & top review queue in `ACCESS_REVIEW.md` |
| Phase 6: Testing, SIT and UAT (`UAT_CASES.md`, pytest) | AI + Abdul | Done (UAT pending Abdul) | Fri 11 Dec 2026 | Unit, E2E sample XES & dashboard tests passing; UAT sheet ready for Abdul |
| Phase 7: Dashboard (5 tabs, filters, export, deployment) | AI + Abdul | Done (Local; ready for Cloud deploy) | Sat 12 Dec 2026 | 5-tab `streamlit_app.py` + `app/precomputed/` (601 KiB) reconciled & tested |
| Phase 8: Handover (README, User Guide, Process Maps, slides, interview) | AI + Abdul | Done | Sun 13 Dec 2026 | `README.md`, `USER_GUIDE.md`, `PROCESS_MAPS.md`, `MANAGEMENT_SUMMARY.md`, `CAREER_PREP.md`, `BEGINNER_GUIDE.md` |
