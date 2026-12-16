# Purchase Process X-Ray: build instructions for an AI coding agent

## 0. Your role and working rules
You are building this project with Abdul, a final-year Data Science student. He must be able to defend every line of it in an interview. Teaching him is as important as building.

1. Work **one phase at a time**. At the end of each phase STOP and wait for him to type `continue`.
2. Before a phase, say in 3-5 plain sentences what you will do and why.
3. After a phase, report: **What I did / What we found (real numbers) / Files changed / How to check it yourself / One everyday analogy / 2 interview questions with answers**.
4. Ask him one question about the phase and correct his answer honestly.
5. Never invent a number, column or activity name. Inspect the data first. If this plan disagrees with the data, tell him and propose a fix.
6. Never claim fraud. Say "exception" or "needs review".
7. Ask before installing anything large or deleting anything.
8. Keep `docs/PROJECT_TRACKER.md` (task, owner, status, due date), `docs/DECISIONS.md` (change log) and `docs/DEFECT_LOG.md` (id, description, severity, status, fix) up to date in every phase.

## 1. Goal and target role
Target: ERP & Data Governance Intern. Question to answer: **"Where does purchasing go off the expected path, and what should be fixed first?"**

Three business questions:
- Q1. What share of purchase order items do not follow the expected path for their category?
- Q2. Where are the longest waits?
- Q3. Which exceptions and access patterns deserve review first?

## 2. Data
BPI Challenge 2019, DOI `10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1` (4TU.ResearchData). One XES file of about 695 MB.
- Published description: 76,349 purchase documents, 251,734 items (one case each), 1,595,923 events, 42 activities, 627 users (607 human, 20 batch).
- Company and vendor names are anonymised and money values are transformed. Never present amounts as real euros; use them only for relative comparison.
- Abdul downloads it manually, reads the terms on the page, and puts it in `data/raw/`. Do not commit the data to GitHub. Cite the DOI.

Four item categories, each with its own expected path:
| Category | Expected |
|---|---|
| 3-way match, invoice after goods receipt | goods receipt, then invoice, then clearing; values agree |
| 3-way match, invoice before goods receipt | invoice may arrive first but stays blocked until goods arrive |
| 2-way match | no goods receipt needed |
| Consignment | no invoice expected at PO level |

Do not judge all items by one path. Multiple receipts and invoices per item are legitimate (for example monthly rent).

## 3. Stack and structure
Python, pm4py (check its licence note in the README), DuckDB, pandas, Streamlit, Plotly, pytest.
```
data/raw/  data/processed/
src/ingest.py  src/quality.py  src/conformance.py  src/bottlenecks.py  src/access.py
tests/   app/streamlit_app.py   docs/   README.md   requirements.txt
```

## 4. Phases

### Phase 0: Setup (Tue 8 Dec)
Create the structure, virtual environment, git repo and the three docs files. Add `data/` to `.gitignore`.
**Done when:** a hello-world Streamlit page runs.

### Phase 1: Load and reconcile (the "data migration") (Wed 9 Dec)
Stream the XES into Parquet/DuckDB without loading it all into memory. Make two tables: `cases` and `events`. Print every column and activity name.
Reconcile source against target: case count, event count, activity counts, and a value total. Save `docs/RECONCILIATION.md`.
If memory is a problem, develop on a random sample of whole cases (never random events), then run on everything.
**Done when:** counts match the file, and any gap from the published figures is explained.

### Phase 2: Data quality and master data (Wed 9 Dec)
Check missing values, empty or `NONE` users, timestamps outside the expected period, duplicate events, the same vendor ID with different names (and the reverse), and negative or zero values.
Output a scorecard: rule, records failed, percentage, severity, suggested owner. Write `docs/DATA_OWNERSHIP.md` as a **proposed** owner and steward per field.
**Done when:** every rule has a count and an example row.

### Phase 3: Process map and conformance (Thu 10 Dec)
Show the top variants and a process map per category. Write explicit rules per category (missing goods receipt, invoice cleared without receipt, wrong order where order matters, price or quantity changed after approval or invoice, value mismatch).
Separate incomplete cases (still open when the log ends) from violations.
Before coding each rule, explain it to Abdul and get agreement.
**Done when:** Q1 has an answer, and 10 flagged cases are traced by hand to confirm the rules work.

### Phase 4: Bottlenecks (Thu 10 Dec)
Median and 90th percentile waiting time between key steps, split by category, spend area and vendor. Ignore groups with fewer than 30 cases. Count rework (changes, reversals, repeated blocks).
**Done when:** Q2 has a top 5 list.

### Phase 5: Access and segregation of duties (Fri 11 Dec)
Flag items where one human user both did two sensitive steps (for example create PO and record goods receipt, or record goods receipt and record invoice). Report batch users separately. State that the log shows who did what, not what permissions they hold.
**Done when:** Q3 has a ranked list with the ranking logic written down.

### Phase 6: Testing, SIT and UAT (Fri 11 Dec)
- pytest unit tests for every rule using tiny hand-made cases (one pass, one fail each).
- One integration test from sample XES to dashboard numbers.
- `docs/UAT_CASES.md`: id, scenario, steps, expected, actual, pass/fail. Abdul runs these himself and fills in actual results.
- Log every real bug in the defect log. Do not manufacture bugs.
**Done when:** tests pass and the UAT sheet is filled by Abdul.

### Phase 7: Dashboard (Sat 12 Dec)
Five tabs: Overview, Process, Bottlenecks, Data Quality, Access Review. Filters for category and spend area. Every chart gets one sentence saying what to do about it. Add a CSV/Excel export of exceptions. Read precomputed small tables so it deploys on a free host; do not upload raw data.
**Done when:** dashboard totals match the source tables and it is deployed.

### Phase 8: Handover (Sat 12 to Sun 13 Dec)
- `README.md`: problem, data, method, findings, limits, screenshots.
- `docs/USER_GUIDE.md` (one page, for a non-technical manager).
- `docs/PROCESS_MAPS.md`: current state from data and a proposed future state.
- A 5-slide management summary.
- A LinkedIn post and 3 CV bullets using only measured numbers. State that it is a personal project on public data and was built with AI assistance.
- Mock interview: ask Abdul 10 questions and grade him honestly.

## 5. If time runs short
Must have: phases 1, 2, 3, 7 and the README. Cut first: slides, deployment, then phase 5. Never cut testing of the conformance rules.

## 6. Start now
Reply with your understanding in 5 lines, list any doubts about this plan, then begin Phase 0.
