# Purchase Process X-Ray — 5-Slide Management Summary

## Slide 1: Goal & Scope
- **Objective:** Identify where purchasing goes off the expected path, where delays concentrate, and which exceptions/access patterns to remediate first.
- **Data:** BPI Challenge 2019 (`DOI: 10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1`) — `76,349` purchase documents, `251,734` PO items, `1,595,923` events, `42` activities across `4` purchasing categories.
- **Governance Standard:** Separate category rules (never one-size-fits-all), open/deleted items excluded from violations, transformed values used only relatively, exceptions flagged for review (never fraud).

## Slide 2: Q1 — Where Purchasing Goes Off-Path (`3.77%` Overall)
- **Overall:** `9,480 / 251,734` (`3.77%`) fail `R1`–`R6`; `5,932` (`2.36%`) fail core matching/change rules `R1`–`R5` (`4.80%` among closed/evaluable items).
- **Category Contrast:**
  - `Consignment` (`14,498`): `0.00%` violations.
  - `3-way match, invoice after GR` (`15,182`): `4.67%` off-path, and **`0` wrong-order IR postings** (`GR-Based Inv. Verif.` works).
  - `3-way match, invoice before GR` (`221,010`): `3.69%` off-path (`8,166` cases), driven by post-approval/IR edits (`3,939`), post-facto POs (`2,726`), and clearing without net IR/GR (`1,515` / `673`).
  - `2-way match` (`1,044`): **`57.95%` off-path** (`605` cases had vendor invoice before PO creation).

## Slide 3: Q2 — Where the Longest Waits Occur
- **Top 5 Step Waits (`p50` / `p90`):**
  1. `IR -> Clear`: **`42.05` d / `97.11` d** (`183,269` cases)
  2. `Remove Block -> Clear`: **`28.90` d / `93.04` d** (`49,135` cases)
  3. `GR -> IR`: **`11.28` d / `47.97` d** (`194,010` cases)
  4. `PO -> GR`: **`10.02` d / `34.12` d** (`234,479` cases)
  5. `Vendor Invoice -> IR`: **`9.58` d / `45.44` d** (`207,572` cases)
- **Hotspots (`n >= 30`):** `Packaging` (`76,608` cases, `p50 = 69.03` d) and `vendorID_0136` (`10,598` cases, `p50 = 105.94` d) dominate clearing time (confirm Net-60/90 terms vs blocks). `91,389` items (`36.3%`) had rework or blocks.

## Slide 4: Q3 — Access & Master Data Priorities
- **Human vs Batch SoD:** `SOD-2` (`GR+IR`) and `SOD-6` (`PO+Clear`) have **`0` human overlaps**. Exceptions concentrate in:
  - **`SOD-4` (`Record IR + Clear Invoice`):** `2,526` cases across **`15` human users** (`user_015` = `786` cases) — **Ranked #1**.
  - **`SOD-1` (`Create PO + Record GR`):** `5,149` human cases (`47` users) vs `3,437` batch cases.
  - **`SOD-5` (`Remove Block + Clear Invoice`):** `704` cases across just **`2` human users**.
  - **`956` PO items** combine **both** a conformance violation and a human SoD overlap.
- **Data Quality:** `50` vendor names split across `126` IDs (`22,002` cases), `3,289` blank spend tags, and `327` out-of-period invoice dates (`1948`–`2020`).

## Slide 5: 30-60-90 Day Action Plan (What to Fix First)
1. **Days 1–30 (Quick Wins):** Review the `15` `SOD-4` and `2` `SOD-5` human accounts and audit the `956` dual-control overlap cases.
2. **Days 31–60 (System Controls):** Enforce PO-required intake on `2-way match` (`No PO, No Pay`), lock price/quantity edits post-IR (`R4`), and validate invoice posting dates (`1948`/`2020`).
3. **Days 61–90 (Master Data & Terms):** Merge the `50` duplicate vendor master records (`22,002` cases) and align `Packaging` payment-block workflows with contracted payment terms.
