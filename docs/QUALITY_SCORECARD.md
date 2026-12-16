# Phase 2: Data Quality & Master Data Scorecard

Generated directly from `data/processed/xray.duckdb` (`251,734` cases, `1,595,923` events).

| ID | Rule | Scope | Records Failed | Total Scope | % Failed | Severity | Suggested Owner | Example Row |
|---|---|---|---:|---:|---:|---|---|---|
| DQ-01 | NULL values in any cases column | cases | 0 | 251,734 | 0.00% | Info | Procurement Data Engineering | `None (0 rows failed)` |
| DQ-02 | Blank spend hierarchy fields (spend_classification / spend_area / sub_spend_area) | cases | 3,289 | 251,734 | 1.31% | Medium | Procurement Master Data Steward | `case_id=2000000049_00001, item_category='3-way match, invoice after GR', vendor_id=vendorID_0036, spend_area=''` |
| DQ-03 | Empty or 'NONE' user_id on events | events | 399,090 | 1,595,923 | 25.01% | Medium | ERP Security & Access Owner | `case_id=2000000000_00001, idx=8, activity='Vendor creates invoice', ts=2018-01-02 22:59:00Z, user_id='NONE'` |
| DQ-04 | Event timestamps outside expected period (2018-01-01 to 2019-01-31 UTC) | events | 327 | 1,595,923 | 0.02% | High | Accounts Payable Process Owner | `case_id=4507004931_00010, idx=0, activity='Vendor creates invoice', ts=1948-01-26 22:59:00Z, user_id='NONE'` |
| DQ-05 | Duplicate events (identical case_id, activity, timestamp, user_id, worth; excess rows) | events | 132,748 | 1,595,923 | 8.32% | Medium | ERP Interface & Batch Operations Owner | `case_id=4507002266_00010, activity='Record Goods Receipt', ts=2018-02-22 15:31:00Z, user_id='user_159', worth=5733.0, repeat_count=42` |
| DQ-06 | Same vendor_id mapped to multiple vendor_name values | vendors (distinct vendor_id) | 0 | 1,975 | 0.00% | Info | Vendor Master Data Steward | `None (0 vendor IDs failed)` |
| DQ-07 | Same vendor_name mapped to multiple vendor_id values | vendors (distinct vendor_name) | 50 | 1,899 | 2.63% | High | Vendor Master Data Steward | `vendor_name='vendor_0104' -> 2 IDs ['vendorID_0104', 'vendorID_0803'] (9,822 cases)` |
| DQ-08 | Negative monetary values (< 0) in cases or events | cases / events | 0 | 251,734 | 0.00% | Info | Finance Controlling Owner | `None (0 negative cases, 0 negative events)` |
| DQ-09 | Zero final_net_worth_eur across all cases (includes Consignment) | cases | 16,383 | 251,734 | 6.51% | Low | Purchasing Operations Owner | `case_id=2000013474_00001, item_category='3-way match, invoice after GR', vendor_id=vendorID_1235, worth=0.0` |
| DQ-10 | Zero final_net_worth_eur on non-Consignment PO items | cases | 1,885 | 251,734 | 0.75% | Medium | Purchasing Operations Owner | `case_id=2000013474_00001, item_category='3-way match, invoice after GR', vendor_id=vendorID_1235, worth=0.0` |

## Notes per Rule

- **DQ-01 (NULL values in any cases column):** All 20 cases columns are non-null across all PO items.
- **DQ-02 (Blank spend hierarchy fields (spend_classification / spend_area / sub_spend_area)):** The exact same 3,289 PO items have empty strings in all three spend fields.
- **DQ-03 (Empty or 'NONE' user_id on events):** Top activities with missing/NONE user: Vendor creates invoice (219,919), Record Service Entry Sheet (164,975), Clear Invoice (7,941), Vendor creates debit memo (6,255).
- **DQ-04 (Event timestamps outside expected period (2018-01-01 to 2019-01-31 UTC)):** 318 events before 2018-01-01 and 9 events on/after 2019-02-01 UTC.
- **DQ-05 (Duplicate events (identical case_id, activity, timestamp, user_id, worth; excess rows)):** Top duplicate-group activities (excess rows): Record Service Entry Sheet (120,846), Record Goods Receipt (10,981), Clear Invoice (584), Change Quantity (179). Many are minute-rounded batch/partial postings.
- **DQ-06 (Same vendor_id mapped to multiple vendor_name values):** Every vendor_id maps cleanly to exactly one vendor_name.
- **DQ-07 (Same vendor_name mapped to multiple vendor_id values):** 50 vendor names split across 126 vendor IDs, affecting 22,002 PO items.
- **DQ-08 (Negative monetary values (< 0) in cases or events):** No negative net worth amounts observed anywhere in cases or events.
- **DQ-09 (Zero final_net_worth_eur across all cases (includes Consignment)):** Includes all 14,498 Consignment cases where PO-level invoicing is not expected.
- **DQ-10 (Zero final_net_worth_eur on non-Consignment PO items):** Breakdown by category: 3-way match, invoice before GR (1,850), 3-way match, invoice after GR (34), 2-way match (1).
