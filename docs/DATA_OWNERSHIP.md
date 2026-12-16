# Proposed Data Ownership & Stewardship Matrix

> **Note:** These assignments are **proposed** governance roles for an ERP Procure-to-Pay (P2P) environment, because the anonymised BPI Challenge 2019 log does not publish organizational owner names.

## Governance Roles
- **Data Owner:** Accountable executive/manager who defines policy, approves master-data rules, and signs off on remediation.
- **Data Steward:** Day-to-day operational specialist who enforces validation rules, cleans duplicates, and monitors quality scorecards.

## Field-Level Proposed Ownership

| Table | Field(s) | Business Meaning | Proposed Data Owner | Proposed Data Steward | Key Quality / Control Expectation |
|---|---|---|---|---|---|
| `cases` | `case_id`, `purchasing_document`, `item` | Unique PO document and line item key | Head of Procurement Operations | P2P ERP Functional Analyst | Unique, non-null, consistent `doc_item` key |
| `cases` | `item_category`, `item_type`, `document_type`, `purch_doc_category_name` | Matching rule & document classification | Procurement Process Owner | Purchasing Master Data Steward | Valid category (`3-way match, invoice before/after GR`, `2-way match`, `Consignment`) |
| `cases` | `gr_based_inv_verif`, `goods_receipt_flag` | Invoice verification & GR requirement flags | Accounts Payable & Procurement Policy Owners | P2P Configuration Steward | Aligned with `item_category` (no contradictory flags) |
| `cases` | `vendor_id`, `vendor_name` | Supplier master identifier and legal name | Head of Vendor Management / Procurement | Vendor Master Data Steward | 1:1 canonical mapping; deduplicate `50` multi-ID vendor names |
| `cases` | `spend_classification`, `spend_area`, `sub_spend_area` | Spend taxonomy (`NPR`, category hierarchy) | Category Management Lead | Procurement Master Data Steward | Eliminate `3,289` blank spend classifications |
| `cases` | `company`, `source_system` | Legal entity & source ERP/SRM system | Finance Controller & ERP Platform Owner | ERP Integration Steward | Valid company/system codes |
| `events` | `activity`, `event_index` | Executed P2P step and sequence order | Procurement & AP Process Owners | Process Mining / BI Analyst | Standard catalog of `42` activities; preserve sequence |
| `events` | `timestamp` | UTC event timestamp | Accounts Payable & Purchasing Process Owners | ERP Functional & Data Quality Steward | Enforce valid posting window; block `1948`/`2020` entry typos |
| `events` | `user_id`, `org_resource` | Human (`user_*`), batch (`batch_*`), or `'NONE'` actor | IT Security / ERP Access Owner | IAM & SoD Governance Analyst | Separate human vs batch; review `'NONE'` on internal clearings (`7,941` Clear Invoice events) |
| `events` / `cases` | `cumulative_net_worth_eur`, `final_net_worth_eur` | Transformed item net worth (relative units) | Finance Controlling Owner | Procurement & AP Data Steward | Non-negative; justify zero-value non-Consignment items (`1,885` cases) |
