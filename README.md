# Purchase Process X-Ray

An ERP & Data Governance analytics project built on the **BPI Challenge 2019** purchasing event log to answer:

> **"Where does purchasing go off the expected path, and what should be fixed first?"**

1. **Q1 (Conformance):** `3.77%` (`9,480 / 251,734`) of PO items fail at least one category rule `R1`–`R6` (`2.36%` / `5,932` fail core matching/change rules `R1`–`R5`; `4.80%` among closed/evaluable cases). `2-way match` has a `57.95%` post-facto PO rate (`605 / 1,044`), while `Consignment` has `0.00%` violations.
2. **Q2 (Bottlenecks):** Longest step waits are `IR -> Clear` (`p50 = 42.05` d, `p90 = 97.11` d across `183,269` cases) and `Remove Block -> Clear` (`p50 = 28.90` d, `p90 = 93.04` d). `Packaging` alone drives `76,608` cleared cases at `p50 = 69.03` d, and `91,389` cases (`36.3%`) involve rework or payment blocks.
3. **Q3 (Priority Review & SoD):** Ranked #1 is `SOD-4` (`Record Invoice Receipt` + `Clear Invoice` by `15` human users across `2,526` cases), followed by `R1/R2/R3` matching/order failures (`1,754` cases), `R4` post-approval/invoice price & quantity edits (`4,302` cases), `SOD-1` (`Create PO & Record GR` by `47` human users across `5,149` cases), and `956` items with **both** a conformance violation and human SoD overlap.

## Data Source, Citation & Limitations
- **Dataset:** BPI Challenge 2019 (4TU.ResearchData), DOI `10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1` (`76,349` purchase documents, `251,734` PO items, `1,595,923` events, `42` activities).
- **Raw Data Privacy & Git:** `data/raw/BPI_Challenge_2019.xes` (~695 MiB) is excluded via `.gitignore`. Only lightweight precomputed summary tables (`~601` KiB in `app/precomputed/`) are committed for dashboard deployment.
- **Limits:** Company/vendor names are anonymised and monetary values (`Cumulative net worth (EUR)`) are transformed (used only for relative comparisons, not real euros). Event logs record **executed actions**, not full ERP role authorizations, and flagged items are **exceptions for review**, never proof of fraud.

## Stack & Licence Note
- Python `3.13`, `lxml`, `pyarrow`, `duckdb`, `pandas`, `streamlit`, `plotly`, `openpyxl`, `pytest`, `pm4py`.
- **Licence Check (`pm4py`):** `pm4py==2.7.23.16` uses **`AGPL-3.0-or-later`** (AGPL v3). Commercial/networked apps running `pm4py` require open-sourcing under AGPL v3 or a commercial licence. Our [`app/streamlit_app.py`](app/streamlit_app.py) reads precomputed Parquet tables and does **not** import `pm4py` at runtime.

## Project Structure & How to Run
```text
src/ingest.py       # Stream 695 MiB XES -> cases & events Parquet/DuckDB + reconciliation
src/quality.py      # 10 Data Quality & vendor master-data rules + scorecard
src/conformance.py  # Category-specific rules R1-R6 + process maps + 10 traced cases
src/bottlenecks.py  # p50/p90 waits by category, spend area, vendor (n >= 30) + rework
src/access.py       # Human vs batch SoD matrix + Q3 priority ranking
tests/              # Unit tests (every rule), sample XES E2E integration, dashboard tests
app/streamlit_app.py# 5-tab interactive dashboard reading app/precomputed/
docs/               # Governance logs, reconciliation, process maps, guides, interview prep
```

```powershell
# 1. Create venv & install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Run automated test suite (unit + E2E sample XES + dashboard reconciliation)
.\.venv\Scripts\python.exe -m pytest -v

# 3. Launch dashboard locally (works immediately from app/precomputed/)
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```
*(To rebuild `data/processed/` from scratch, place `BPI_Challenge_2019.xes` in `data/raw/` and run `src.ingest`, `src.quality`, `src.conformance`, `src.bottlenecks`, and `src.access` in order.)*
