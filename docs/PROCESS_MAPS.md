# Current vs Proposed Future-State Process Maps

## 1. Current State (Observed from BPI Challenge 2019 Data)

### A. `3-way match, invoice before GR` (`221,010` items — `87.8%` of log)
- **Observed Main Flow:** `Create PO Item` -> `Vendor creates invoice` -> `Record Goods Receipt` -> `Record Invoice Receipt` -> `Clear Invoice` (`47,959` items; `#2` has `GR` before `Vendor creates invoice`: `29,410`).
- **Observed Friction & Exceptions:**
  - `57,136` `Remove Payment Block` events (`49,135` `Remove Block -> Clear` waits at `p50 = 28.90` d).
  - `3,939` cases changed Price/Quantity after Approval or Invoice (`R4`); `2,726` had vendor invoices before PO creation (`R6`); `673` cleared without net GR (`R1`); `89` cleared before GR (`R3`).

### B. `3-way match, invoice after GR` (`15,182` items — `6.0%`; `GR-Based Inv. Verif. = True`)
- **Observed Main Flow:** `Create PO Item` -> (`Vendor creates invoice`) -> `Record Goods Receipt` (+ `Record Service Entry Sheet` for `Service` items) -> `Record Invoice Receipt` -> `Clear Invoice`.
- **Control Strength:** `0` cases posted `Record Invoice Receipt` before `Record Goods Receipt` (`R3 = 0`)—SAP configuration effectively blocks premature invoice posting.
- **Remaining Friction:** `354` post-approval/IR price or quantity changes (`R4`) and `362` vendor invoices arriving before PO creation (`R6`).

### C. `Consignment` (`14,498` items — `5.8%`)
- **Observed Main Flow:** `Create PO Item` -> `Record Goods Receipt` (`8,776` items, `60.53%`).
- **Control Strength:** `0` PO-level invoices or clearings (`0.00%` violations).

### D. `2-way match` (`1,044` items — `0.4%`; all `Item Type = Limit`)
- **Observed Main Flow:** `Vendor creates invoice` -> `Create PO Item` -> `Change Approval for Purchase Order` -> `Record Invoice Receipt` -> `Clear Invoice`.
- **Critical Gap:** `605` of `1,044` items (`57.95%` all / `93.36%` evaluable) had the vendor invoice arrive **before** the PO existed (`R6`), plus repeated approval loops (`1,407` `Change Approval -> Change Approval` transitions).

---

## 2. Proposed Future State (Targeted ERP & Governance Controls)

| Current Gap | Measured Evidence | Proposed Future-State Control | Expected Outcome |
|---|---|---|---|
| **AP Self-Clearance & Unblock SoD** | `SOD-4`: `2,526` cases (`15` users); `SOD-5`: `704` cases (`2` users) | Enforce ERP role conflict check prohibiting same user from `Record IR`, `Remove Payment Block`, and `Clear Invoice`. | Eliminates single-user payment override risk. |
| **Post-Invoice Price/Qty Edits (`R4`)** | `4,302` cases (`10.81%` relative spend) | Lock PO price/quantity fields once `Record Invoice Receipt` is posted; route variances through credit/debit memos or formal re-approval. | Cuts rework (`33,872` price/qty changes) and clearing delays. |
| **After-the-Fact Limit POs (`R6`)** | `3,693` total (`57.95%` of `2-way match`) | Require approved Blanket/Limit PO number on vendor portal before EDI/PDF invoice intake (`No PO, No Pay`). | Shifts purchasing from reactive to pre-approved spend. |
| **Vendor Master Duplicates (`DQ-07`)** | `50` names across `126` IDs (`22,002` cases) | Consolidate duplicate vendor IDs under one Golden Record with tax/bank ID uniqueness checks. | Accurate spend aggregation and supplier SLA tracking. |
| **Date Validation & Missing Spend Tags** | `327` out-of-period dates (`1948`–`2020`); `3,289` blank spend tags | Enforce fiscal posting-window bounds and mandatory spend taxonomy on PO creation. | Clean audit trail and reliable reporting. |
