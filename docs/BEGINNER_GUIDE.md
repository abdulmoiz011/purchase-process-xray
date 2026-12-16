# Complete Beginner's Guide: Purchase Process X-Ray (From Zero!)

Welcome, Abdul! This guide assumes **zero prior knowledge** of ERP systems, purchasing accounting, or process mining. Read this before an interview and you will be able to explain every idea, table, and line of code in plain English.

---

## 1. What Problem Are We Solving? (Everyday Picture)
Imagine a company buys boxes, chemicals, laptops, and marketing services every day (`251,734` individual items across `76,349` orders in one year). In a real company, four things regularly go wrong:
1. People pay a bill without checking if the goods actually arrived.
2. People order something *after* the bill already shows up ("maverick buying").
3. Bills sit unpaid or blocked for months (`42` to `105` days).
4. One employee quietly approves their own order or pays an invoice they entered themselves.

**Our job:** Build an "X-Ray" over the company's ERP history so a manager can answer one question:
> **"Where does purchasing go off the expected path, and what should we fix first?"**

---

## 2. Plain-English ERP Glossary (Know These 7 Words!)
- **ERP (Enterprise Resource Planning):** The company's central software backbone (like **SAP** or Oracle) that tracks orders, warehouse deliveries, and bank payments.
- **PO (Purchase Order):** The official promise to buy something from a vendor (e.g., *"1,000 cartons at \$5 each"*). One PO document can have multiple line **items** (e.g., line `00001` = cartons, line `00002` = tape). Each line item is one **case** (`case_id`, e.g., `2000000000_00001`).
- **GR (Goods Receipt):** When the warehouse scans boxes off the truck and confirms *"Yes, the goods arrived"* (`Record Goods Receipt`). For services like consulting or cleaning, the equivalent is `Record Service Entry Sheet`.
- **Vendor Invoice (`Vendor creates invoice`):** The supplier emailing/sending their bill to the company (`user_id = 'NONE'` because an outside vendor sent it).
- **IR (`Record Invoice Receipt`):** An Accounts Payable (AP) clerk typing/posting that vendor bill into the ERP system.
- **Clear Invoice (`Clear Invoice`):** Finance actually paying/settling the invoice so the bill is closed.
- **Payment Block (`Remove Payment Block`):** A safety lock SAP puts on an invoice when something doesn't match (e.g., goods haven't arrived yet). Someone must remove the lock before clearing.

---

## 3. Why Are There 4 Different Rules? (The 4 Item Categories)
If you judge every purchase by the same rule, you get false alarms. Our dataset has **4 categories**:
1. **`3-way match, invoice before GR` (`221,010` items — 87.8%):** All three documents must agree (**PO + GR + Invoice**). The invoice is allowed to be entered before goods arrive, **but must stay blocked and wait until GR arrives before clearing**.
2. **`3-way match, invoice after GR` (`15,182` items — 6.0%):** Stricter setting (`GR-Based Inv. Verif. = True`). SAP does not even let AP post `Record Invoice Receipt` until after `Record Goods Receipt` is recorded (`0` violations in our data!).
3. **`2-way match` (`1,044` items — 0.4%):** Used for `Limit` orders (no physical box count). Only **PO + Invoice** match; **no GR is needed**.
4. **`Consignment` (`14,498` items — 5.8%):** Supplier stocks items at your warehouse and bills you later when consumed—so **no invoice is expected at the PO level** (`0` invoices in our data, and `0.0` PO net worth!).

---

## 4. What Is an Event Log & `.xes` File?
Instead of one row per order, an **event log** records **every single button click** as a row with:
- **Who** clicked (`user_id`), **What** step happened (`activity`), **When** (`timestamp`), and **Which item** (`case_id`).
- Think of it like a **security camera log** of every step in an order's life.
- `.xes` is an XML file format built for process mining. Our raw file `BPI_Challenge_2019.xes` is `694.8` MiB on **one single gigantic XML line**!

---

## 5. Why Our Tech Stack Looks Like This (And How Each File Works)
1. **Why not Excel or plain pandas on the XES?** Excel tops out at ~1 million rows (`1,595,923` events wouldn't even fit!) and loading a 700 MB XML tree into RAM would crash laptops.
2. **[`src/ingest.py`](../src/ingest.py) (Phase 1 — Streaming Migration):** Uses `lxml.etree.iterparse` to read one PO item (`<trace>`) at a time, throws away the XML memory (`elem.clear()`), and saves two clean tables:
   - **`cases`** (`251,734` rows): 1 row per PO item (vendor, category, spend area, final net worth).
   - **`events`** (`1,595,923` rows): 1 row per step (`activity`, `timestamp`, `user_id`).
   - Saved in **Parquet** (40x smaller, super fast columnar files) and **DuckDB** (a fast local SQL database inside one file, no server needed!).
   - *Reconciliation trap we avoided:* Summing `cumulative_net_worth_eur` across all `events` gives `28.55B` (wrong—repeats the order value on every step!), whereas summing `final_net_worth_eur` once per `case` gives `1.04B` (relative units only!).
3. **[`src/quality.py`](../src/quality.py) (Phase 2 — Data Health Check):** Checks 10 rules (`DQ-01`–`DQ-10`):
   - `3,289` blank spend areas; `399,090` `'NONE'` users; `327` typo dates (`1948` to `2020`); `132,748` excess duplicate timestamp rows; `50` vendor names split across `126` duplicate IDs (`22,002` items); `1,885` non-Consignment zero-value items (we excluded `14,498` Consignment items because `0.0` is normal for Consignment!).
4. **[`src/conformance.py`](../src/conformance.py) (Phase 3 — Rules `R1`–`R6` for Q1):**
   - Separates **open** (`35,022` recent, `10,294` stale) and **deleted** (`8,793`) items from actual **violations** (`9,480` = `3.77%` of all items).
   - Biggest drivers: `R4` editing price/qty after approval or invoice (`4,302`) and `R6` vendor billing before PO exists (`3,693`, including `57.95%` of `2-way match`!).
5. **[`src/bottlenecks.py`](../src/bottlenecks.py) (Phase 4 — Waiting Times `p50`/`p90` for Q2):**
   - Uses **median (`p50`)** and **90th percentile (`p90`)** (ignoring groups `< 30` cases so tiny samples don't fool us).
   - Slowest step: `IR -> Clear` (`42.05` d median, `97.11` d p90), led by `Packaging` (`76,608` items at `69.03` d) and `vendorID_0136` (`105.94` d). Remember: long clearing waits might reflect Net-60/90 payment terms unless blocked (`28.90` d after `Remove Payment Block`)!
6. **[`src/access.py`](../src/access.py) (Phase 5 — Segregation of Duties for Q3):**
   - Splits **human (`user_*`)** from **batch (`batch_*`)** accounts.
   - `GR + IR` separation worked (`0` overlaps!), **but** `15` human users both posted and cleared invoices (`SOD-4`, `2,526` cases), `47` both created POs and recorded GR (`SOD-1`, `5,149` cases), and `956` items failed **both** a process rule and a human SoD check!
7. **[`tests/`](../tests/) (Phase 6 — Automated Safety Net):**
   - `test_rules.py`: tiny synthetic pass/fail cases for every rule.
   - `test_integration.py`: runs a mini XES file from XML -> DuckDB -> all 4 analytics modules.
   - `test_dashboard.py`: runs the Streamlit UI and checks its numbers match our tables.
8. **[`app/streamlit_app.py`](../app/streamlit_app.py) (Phase 7 — Interactive Dashboard):**
   - Reads tiny `app/precomputed/` Parquet files (`~601` KiB total!) instead of the 700 MB raw data so it launches in 1 second and deploys free on Streamlit Community Cloud.

---

## 6. How to Run & Practice Yourself
1. Open PowerShell in `d:\erp proj` and run tests:
   `.\.venv\Scripts\python.exe -m pytest -v`
2. Open the dashboard in your browser:
   `.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py`
3. Work through [`docs/UAT_CASES.md`](UAT_CASES.md) yourself and fill in the `Actual` & `Pass/Fail` columns!
4. Practice the 10 interview Q&As in [`docs/CAREER_PREP.md`](CAREER_PREP.md).
