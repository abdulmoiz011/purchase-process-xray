# Phase 5: Access & Segregation of Duties Review (Q3)

> **Scope & Governance Caveat:** This event log shows **who actually executed each step** in the recorded transactions—not the full set of ERP roles or authorizations held by those accounts. Any flagged item or user pattern is an **exception requiring review**, never proof of fraud.

## 1. Human vs Batch vs Unattributed Activity

| Actor Type | Events | Distinct Accounts | Distinct PO Items |
|---|---:|---:|---:|
| Human (user_*) | 1,040,646 | 607 | 249,396 |
| Unattributed (NONE) | 399,090 | 1 | 213,325 |
| Batch (batch_*) | 156,187 | 20 | 82,981 |

## 2. Segregation of Duties (SoD) Matrix: Human vs Batch

| ID | Sensitive Step Pair | Severity | Human Cases | Human Users | Batch Cases | Batch Users |
|---|---|---:|---:|---:|---:|---:|
| SOD-1 | Create PO & Record GR (`Create Purchase Order Item` + `Record Goods Receipt`) | 4 | 5,149 | 47 | 3,437 | 4 |
| SOD-2 | Record GR & Record IR (`Record Goods Receipt` + `Record Invoice Receipt`) | 5 | 0 | 0 | 0 | 0 |
| SOD-3 | Create PO & Record IR (`Create Purchase Order Item` + `Record Invoice Receipt`) | 5 | 0 | 0 | 321 | 1 |
| SOD-4 | Record IR & Clear Invoice (`Record Invoice Receipt` + `Clear Invoice`) | 5 | 2,526 | 15 | 0 | 0 |
| SOD-5 | Remove Block & Clear Invoice (`Remove Payment Block` + `Clear Invoice`) | 5 | 704 | 2 | 0 | 0 |
| SOD-6 | Create PO & Clear Invoice (`Create Purchase Order Item` + `Clear Invoice`) | 5 | 0 | 0 | 0 | 0 |
| SOD-7 | Create Req & Create PO (`Create Purchase Requisition Item` + `Create Purchase Order Item`) | 3 | 6,596 | 61 | 4 | 1 |
| SOD-8 | Release PO & Change Price (`Release Purchase Order` + `Change Price`) | 4 | 65 | 8 | 0 | 0 |

## 3. Q3 Ranked Review Priority & Ranking Logic

**Ranking Formula:** `priority_score = severity_weight * log10(cases_affected + 1) * (1 + worth_share_pct / 100)`
- `severity_weight` (`3`–`5`): `5` for payment/clearing/control-overlap risks, `4` for buyer-GR/post-edit risks, `3` for upstream requisition/post-facto PO risks.
- `log10(cases_affected + 1)`: captures operational scale without letting high-volume low-severity steps bury critical payment exceptions.
- `(1 + worth_share_pct / 100)`: weights relative transformed spend exposure.

| Rank | Pattern | Severity | Cases Affected | Relative Worth Share | Priority Score |
|---:|---|---:|---:|---:|---:|
| 1 | **Q3-02: AP Payment Self-Clearance (SOD-4)** — Same human user executed Record Invoice Receipt and Clear Invoice | 5 | 2,526 | 6.20% | 18.07 |
| 2 | **Q3-04: Cleared Without Net GR/IR or Wrong Order (R1/R2/R3)** — Invoice cleared without net GR (R1), without net IR (R2), or before GR (R3) | 5 | 1,754 | 1.80% | 16.51 |
| 3 | **Q3-06: Post-Approval/Invoice Price or Qty Edit (R4)** — Change Price or Change Quantity executed after Approval, IR, or Clear | 4 | 4,302 | 10.81% | 16.11 |
| 4 | **Q3-05: Buyer Self-Receipt (SOD-1)** — Same human user created PO Item and recorded Goods Receipt | 4 | 5,149 | 8.26% | 16.07 |
| 5 | **Q3-01: Combined Control + Access Overlap** — PO items with BOTH a conformance violation (R1-R6) AND a human SoD overlap | 5 | 956 | 5.95% | 15.79 |
| 6 | **Q3-03: Block Removal + Payment (SOD-5)** — Same human user executed Remove Payment Block and Clear Invoice | 5 | 704 | 2.12% | 14.54 |
| 7 | **Q3-09: Requester Self-Ordering (SOD-7)** — Same human user created Purchase Requisition Item and Purchase Order Item | 3 | 6,596 | 5.19% | 12.05 |
| 8 | **Q3-08: Post-Facto PO / Maverick Buying (R6)** — Vendor invoice received before PO item was created | 3 | 3,693 | 5.20% | 11.26 |
| 9 | **Q3-07: Approver Price Change (SOD-8)** — Same human user released PO and changed Price | 4 | 65 | 0.25% | 7.30 |

## 4. Top Human Accounts in SoD Exceptions (Needs Access Review)

| User ID | SoD Rule | Cases |
|---|---|---:|
| `user_000` | SOD-1 (Create PO & Record GR) | 1,324 |
| `user_060` | SOD-7 (Create Req & Create PO) | 1,159 |
| `user_064` | SOD-7 (Create Req & Create PO) | 1,016 |
| `user_138` | SOD-1 (Create PO & Record GR) | 1,001 |
| `user_059` | SOD-7 (Create Req & Create PO) | 885 |
| `user_015` | SOD-4 (Record IR & Clear Invoice) | 786 |
| `user_136` | SOD-1 (Create PO & Record GR) | 691 |
| `user_200` | SOD-1 (Create PO & Record GR) | 536 |
| `user_095` | SOD-7 (Create Req & Create PO) | 516 |
| `user_015` | SOD-5 (Remove Block & Clear Invoice) | 450 |

## 5. Top 10 Highest-Risk PO Items for Immediate Review

| Case ID | Category | Spend Area | Conformance Rules | Human SoD Rules | Risk Score | Relative Worth |
|---|---|---|---|---|---:|---:|
| `4507037839_00010` | 3-way match, invoice before GR | Latex & Monomers | `R1,R2,R4` | `SOD-4` | 19 | 43,665 |
| `4507008087_00020` | 3-way match, invoice before GR | Trading & End Products | `R1,R2,R4` | `SOD-5` | 19 | 13 |
| `4507035108_00180` | 3-way match, invoice before GR | Packaging | `R1,R2,R6` | `SOD-4` | 18 | 27 |
| `4507039457_00030` | 3-way match, invoice before GR | Packaging | `R1,R2` | `SOD-4` | 15 | 10,426 |
| `4507039457_00050` | 3-way match, invoice before GR | Packaging | `R1,R2` | `SOD-4` | 15 | 10,289 |
| `4507039457_00080` | 3-way match, invoice before GR | Packaging | `R1,R2` | `SOD-4` | 15 | 9,918 |
| `4507039457_00040` | 3-way match, invoice before GR | Packaging | `R1,R2` | `SOD-4` | 15 | 7,059 |
| `4507039457_00020` | 3-way match, invoice before GR | Packaging | `R1,R2` | `SOD-4` | 15 | 6,237 |
| `4507028076_00020` | 3-way match, invoice before GR | Packaging | `R1,R2` | `SOD-4` | 15 | 3,595 |
| `4507039457_00010` | 3-way match, invoice before GR | Packaging | `R1,R2` | `SOD-4` | 15 | 3,405 |
