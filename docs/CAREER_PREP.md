# Career Prep: CV Bullets, LinkedIn Post & Mock Interview

> **Transparency Note:** Per project rules, always state that this is a **personal portfolio project on public data (BPI Challenge 2019)** and was **built with AI coding assistance**. All figures below are directly measured from the dataset.

## 1. Three CV Bullets (Measured Numbers Only)
- Built an end-to-end **Purchase-to-Pay Process Mining & ERP Governance pipeline** (Python, DuckDB, Parquet, pytest, Streamlit) streaming `1,595,923` events across `251,734` PO items from BPI Challenge 2019 (`DOI: 10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1`) with zero source-to-target reconciliation variance.
- Designed category-specific conformance and data-quality rules isolating `9,480` (`3.77%`) off-path items (`5,932` core matching/edit violations, `57.95%` post-facto PO rate in 2-way match), `50` duplicate vendor names across `22,002` items, and `91,389` rework/block items driving a `42.05`-day median `IR -> Clear` wait.
- Engineered human-vs-batch Segregation of Duties (SoD) analytics flagging `2,526` `Record IR + Clear Invoice` overlaps across `15` human accounts and `956` dual control/access exceptions, deployed as a `5`-tab interactive Streamlit dashboard with `10` passing pytest unit/integration checks.

## 2. LinkedIn Post Draft
> **Where does purchasing actually go off-path? I built Purchase Process X-Ray to find out.**
>
> As a final-year Data Science student targeting ERP & Data Governance roles, I completed a personal portfolio project (built with AI coding assistance) analyzing the public **BPI Challenge 2019** dataset (`251,734` PO items, `1.59M` events across `76,349` purchase orders).
>
> Instead of applying one generic rule to every order, I built category-specific conformance checks in Python + DuckDB + Streamlit across all four SAP-style purchasing paths (`3-way invoice before/after GR`, `2-way limit`, and `Consignment`).
>
> **3 findings that surprised me:**
> 1. **One size fits none:** `Consignment` had `0.00%` violations and `3-way invoice after GR` had `0` premature ERP invoice postings—while `57.95%` of `2-way match` items received a vendor invoice *before* the PO was created.
> 2. **Rework & blocks slow down cash:** `IR -> Clear` took a median of `42.05` days (`p90 = 97.11` days), and `36.3%` (`91,389` items) involved payment blocks or price/quantity edits.
> 3. **Separate human vs batch SoD:** `GR + IR` separation held (`0` overlaps), while `15` human users both recorded and cleared invoices across `2,526` items—and `50` vendor names were duplicated across `126` IDs (`22,002` items).
>
> Happy to share the repo and walkthrough—feedback from ERP, Internal Audit, and Data Governance folks is very welcome! #DataGovernance #ProcessMining #ERP #Analytics #DataScience

## 3. Mock Interview: 10 Questions & Model Answers

1. **Why couldn't you load `BPI_Challenge_2019.xes` straight into pandas like a CSV?**  
   *Answer:* It is a `694.8` MiB single-line XML file; loading the full DOM into RAM risks crashing or huge memory bloat. Streaming one `<trace>` at a time with `lxml.etree.iterparse` and clearing XML nodes kept RAM flat and compressed it 40x into `cases.parquet` (`4.9` MiB) and `events.parquet` (`11.2` MiB).
2. **How did you reconcile your data migration, and why did you find `628` users vs `627` published?**  
   *Answer:* I matched source stream vs DuckDB target on cases (`251,734`), events (`1,595,923`), all `42` activities (`0` diff), and monetary sums. The `628` vs `627` gap came from `607` `user_*` + `20` `batch_*` accounts plus `1` literal `'NONE'` placeholder on `399,090` events.
3. **Why is summing `Cumulative net worth (EUR)` across `events` wrong?**  
   *Answer:* Each event repeats the item's running value (`28.55B` sum across events vs `1.04B` summing `final_net_worth_eur` once per case), and the values are anonymised/transformed—so we only use them for relative comparisons.
4. **Why did you split zero-value cases into `DQ-09` (`16,383`) and `DQ-10` (`1,885`)?**  
   *Answer:* All `14,498` `Consignment` items legitimately have `0.0` PO value because settlement happens on consumption, not at PO level. Flagging them would create `88.5%` false alarms.
5. **Explain the difference between `Vendor creates invoice` and `Record Invoice Receipt`.**  
   *Answer:* `Vendor creates invoice` is the external supplier date (`user_id = 'NONE'`); `Record Invoice Receipt` is AP posting it into the ERP. In `3-way invoice after GR`, vendors sent invoices early `2,327+` times, yet SAP blocked `Record Invoice Receipt` until after `GR` (`0` violations).
6. **Why separate open/deleted cases from violations in Phase 3?**  
   *Answer:* An order placed in Dec 2018 with no `Clear Invoice` by Jan 18, 2019 (`35,022` `open_recent` cases) or a cancelled order (`8,793` `deleted_clean` cases) is not a process violation—mixing them in distorts the conformance rate.
7. **Why did you report `p50` and `p90` waits and filter out `n < 30` groups in Phase 4?**  
   *Answer:* Cycle times are right-skewed (`mean` gets pulled by 300-day outliers), so `p50` reflects typical wait and `p90` exposes tail risk; `n >= 30` stops 2-order vendors from hijacking Top 5 rankings.
8. **Does a `69`-day `IR -> Clear` median in `Packaging` prove AP is failing?**  
   *Answer:* No—without contract payment terms (e.g., Net 60/90), long clearing gaps can be intentional cash management unless paired with `Remove Payment Block` (`28.90` d median) or rework.
9. **What are the two biggest limitations of SoD analysis from an event log?**  
   *Answer:* First, logs show *executed actions*, not *assigned ERP permissions/roles*. Second, `batch_*` interface accounts must be separated from human `user_*` accounts, and overlaps are exceptions needing review—never proof of fraud.
10. **Why did you avoid importing `pm4py` inside `app/streamlit_app.py`?**  
    *Answer:* First, precomputing `~601` KiB of Parquet tables makes the dashboard instant and free-host deployable; second, `pm4py` uses `AGPL-3.0-or-later`, so decoupling the hosted UI avoids AGPL copyleft obligations on the web app.
