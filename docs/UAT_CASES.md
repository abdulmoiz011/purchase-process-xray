# Phase 6: User Acceptance Testing (UAT) Cases

> **Instructions for Abdul:** Run the dashboard locally (`.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py`), execute each scenario below, and fill in the **Actual** and **Pass/Fail** columns yourself.

| ID | Scenario | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|---|
| UAT-01 | Overview KPI Reconciliation | Open Tab 1 (`Overview`) with both filters set to `All`. | Total PO Items = `251,734`, Off-Path (All) = `9,480` (`3.77%`), Core Off-Path (`R1-R5`) = `5,932` (`2.36%`). | _Pending Abdul run_ | Pending |
| UAT-02 | Category & Spend Area Filtering | Select `2-way match` in the sidebar Category filter, then switch back to `All` and pick `Packaging` in Spend Area. | KPI cards, conformance breakdown, and charts update immediately to `1,044` cases (`2-way match`) and `Packaging` metrics (`p50 IR->Clear = 69.03` days). | _Pending Abdul run_ | Pending |
| UAT-03 | Process Map & Variants Inspection | Open Tab 2 (`Process`) and inspect top variants and transitions for `3-way match, invoice after GR` vs `Consignment`. | Shows `0` violations for `Consignment`, `IR` never preceding `GR` in `invoice after GR`, and clear next-step actions below each chart. | _Pending Abdul run_ | Pending |
| UAT-04 | Bottleneck Minimum Sample (`n >= 30`) | Open Tab 3 (`Bottlenecks`) and review Top 5 slowest spend areas and vendors. | Every listed spend area and vendor has `>= 30` cases (`IR -> Clear` overall `p50 = 42.05` d, `p90 = 97.11` d; `Packaging` `76,608` cases). | _Pending Abdul run_ | Pending |
| UAT-05 | Data Quality Scorecard Verification | Open Tab 4 (`Data Quality`). | Displays `10` rules (`DQ-01`–`DQ-10`) including `50` duplicate vendor names, `327` out-of-period events, `399,090` `NONE` users, and `1,885` non-Consignment zero-worth items. | _Pending Abdul run_ | Pending |
| UAT-06 | Access Review & Exception Export | Open Tab 5 (`Access Review`), verify human vs batch separation and Q3 ranking, and click **Download Exceptions (CSV / Excel)**. | Shows `SOD-4` (`2,526` human cases) ranked #1, notes that logs show *actions not permissions*, and downloads a valid CSV/Excel file matching active filters. | _Pending Abdul run_ | Pending |
