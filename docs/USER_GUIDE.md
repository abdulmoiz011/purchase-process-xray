# Purchase Process X-Ray — Manager's User Guide

**Purpose:** This dashboard helps Procurement, Accounts Payable (AP), and Internal Audit spot where purchasing deviates from policy, where approvals or payments stall, and which exceptions to review first.

## 1. Using the Sidebar Filters
- **Item Category:** Compare all `251,734` purchase order (PO) items or isolate one purchasing path (`3-way match, invoice before GR`, `3-way match, invoice after GR`, `Consignment`, or `2-way match`).
- **Spend Area:** Drill into a specific spend category (e.g., `Packaging`, `Marketing`, `IT`).

## 2. What Each Tab Shows
1. **Overview:** Executive KPIs showing total PO items, off-path violation counts (`R1–R6` and core `R1–R5`), cleanly completed items, and open/deleted items, plus a chart of the top rule drivers.
2. **Process:** Top activity sequences (variants) and directly-follows transitions per category so you can see the actual paths vs policy.
3. **Bottlenecks:** Median (`p50`) and 90th percentile (`p90`) waiting days between key steps (`IR -> Clear`, `Remove Block -> Clear`, `PO -> GR`), slowest spend areas and vendors (minimum `30` cases to avoid tiny-sample noise), and rework counts.
4. **Data Quality:** A 10-rule health scorecard covering missing spend tags (`3,289` items), `NONE` users (`399,090` events), out-of-period dates (`327` events), duplicate vendor names (`50` names across `126` IDs), and zero-value items.
5. **Access Review:** Segregation of Duties (SoD) overlaps split between **human users** (`user_*`) and **automated batch jobs** (`batch_*`), a ranked Q3 priority chart, and a filterable queue with **CSV / Excel (.xlsx)** download buttons.

## 3. Important Reading Rules
- **Exceptions, not fraud:** A flagged item or user overlap indicates a control exception that needs business review—never proof of wrongdoing.
- **Actions vs permissions:** The log shows *who executed a step*, not all ERP roles or authorizations a user holds.
- **Relative values only:** Monetary figures are anonymised/transformed—use them to compare relative exposure, not as real euro amounts.
