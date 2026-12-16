# Phase 1: Source-to-Target Reconciliation (`BPI_Challenge_2019.xes`)

**Source file:** `data/raw/BPI_Challenge_2019.xes` (`728,558,522` bytes / ~`694.8` MiB)  
**Targets:** `data/processed/cases.parquet` (`5,115,058` bytes), `data/processed/events.parquet` (`11,793,996` bytes), and `data/processed/xray.duckdb` (`35,139,584` bytes; tables `cases` and `events`).  
**Citation:** BPI Challenge 2019, 4TU.ResearchData, DOI `10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1`.

## 1. Control Totals (Source XES Stream vs DuckDB Target vs Published)

| Metric | Published (Plan) | Source XES Stream | DuckDB Target | Source vs Target Diff |
|---|---:|---:|---:|---:|
| Purchase order items (`cases`) | 251,734 | 251,734 | 251,734 | 0 |
| Purchasing documents (distinct) | 76,349 | 76,349 | 76,349 | 0 |
| Events (`events`) | 1,595,923 | 1,595,923 | 1,595,923 | 0 |
| Distinct activities | 42 | 42 | 42 | 0 |
| Distinct `User` values | 627 (607 human, 20 batch) | 628 (`user_*`: 607, `batch_*`: 20, `'NONE'`: 1) | 628 | 0 |
| Sum of case `final_net_worth_eur` | — | 1,035,104,319.00 | 1,035,104,319.00 | 0.00 |
| Sum of all-event `cumulative_net_worth_eur` | — | 28,549,425,295.00 | 28,549,425,295.00 | 0.00 |
| Unexpected trace / event XML keys | — | 0 / 0 | — | — |
| `User` != `org:resource` events | — | 0 | 0 | 0 |

### Explaining Gaps & Important Caveats
1. **User count (`628` observed vs `627` published):** The log contains `607` `user_*` IDs and `20` `batch_*` IDs (`607 + 20 = 627` actual users), plus `1` literal placeholder `'NONE'` appearing on `399,090` events (for example `Vendor creates invoice`).
2. **Monetary totals (`final_net_worth_eur` vs `cumulative_net_worth_eur`):** Monetary values in BPI Challenge 2019 are anonymised/transformed, so they are used strictly for relative comparison and control reconciliation—not real euros. Because `Cumulative net worth (EUR)` appears on every event in a case, summing all `1,595,923` events (`28,549,425,295.00`) repeats each item's running value across its events, whereas summing each case's final event value (`1,035,104,319.00`) totals once per PO item.
3. **Plan-vs-Data mismatch (`Item Category`):** `PROJECT_PLAN.md` writes `"goods receipt"`, whereas the raw XES uses `"GR"`:
   - `3-way match, invoice before GR`: `221,010` cases
   - `3-way match, invoice after GR`: `15,182` cases
   - `Consignment`: `14,498` cases
   - `2-way match`: `1,044` cases
4. **Additional profile bounds:** `4` companies, `1,975` distinct `vendor_id` values, `21` `spend_area` values; event UTC timestamps span `1948-01-26T22:59:00+00:00` to `2020-04-09T21:59:00+00:00` (out-of-period timestamps will be flagged in Phase 2).

## 2. Table Schemas

### `cases` (20 columns, `251,734` rows)
`case_id` (VARCHAR), `purchasing_document` (VARCHAR), `item` (VARCHAR), `item_type` (VARCHAR), `item_category` (VARCHAR), `document_type` (VARCHAR), `purch_doc_category_name` (VARCHAR), `company` (VARCHAR), `vendor_id` (VARCHAR), `vendor_name` (VARCHAR), `source_system` (VARCHAR), `spend_classification` (VARCHAR), `spend_area` (VARCHAR), `sub_spend_area` (VARCHAR), `gr_based_inv_verif` (BOOLEAN), `goods_receipt_flag` (BOOLEAN), `event_count` (BIGINT), `first_event_ts` (TIMESTAMP WITH TIME ZONE), `last_event_ts` (TIMESTAMP WITH TIME ZONE), `final_net_worth_eur` (DOUBLE).

### `events` (7 columns, `1,595,923` rows)
`case_id` (VARCHAR), `event_index` (BIGINT), `activity` (VARCHAR), `timestamp` (TIMESTAMP WITH TIME ZONE), `user_id` (VARCHAR), `org_resource` (VARCHAR), `cumulative_net_worth_eur` (DOUBLE).

## 3. Activity Counts (`42` activities, `diff = 0` for all)

| Activity | Source Count | Target Count | Diff |
|---|---:|---:|---:|
| Record Goods Receipt | 314,097 | 314,097 | 0 |
| Create Purchase Order Item | 251,734 | 251,734 | 0 |
| Record Invoice Receipt | 228,760 | 228,760 | 0 |
| Vendor creates invoice | 219,919 | 219,919 | 0 |
| Clear Invoice | 194,393 | 194,393 | 0 |
| Record Service Entry Sheet | 164,975 | 164,975 | 0 |
| Remove Payment Block | 57,136 | 57,136 | 0 |
| Create Purchase Requisition Item | 46,592 | 46,592 | 0 |
| Receive Order Confirmation | 32,065 | 32,065 | 0 |
| Change Quantity | 21,449 | 21,449 | 0 |
| Change Price | 12,423 | 12,423 | 0 |
| Delete Purchase Order Item | 8,875 | 8,875 | 0 |
| Change Approval for Purchase Order | 7,541 | 7,541 | 0 |
| Cancel Invoice Receipt | 7,096 | 7,096 | 0 |
| Vendor creates debit memo | 6,255 | 6,255 | 0 |
| Change Delivery Indicator | 3,289 | 3,289 | 0 |
| Cancel Goods Receipt | 3,096 | 3,096 | 0 |
| SRM: In Transfer to Execution Syst. | 1,765 | 1,765 | 0 |
| SRM: Awaiting Approval | 1,628 | 1,628 | 0 |
| SRM: Complete | 1,628 | 1,628 | 0 |
| SRM: Created | 1,628 | 1,628 | 0 |
| SRM: Document Completed | 1,628 | 1,628 | 0 |
| SRM: Ordered | 1,628 | 1,628 | 0 |
| Release Purchase Order | 1,610 | 1,610 | 0 |
| SRM: Change was Transmitted | 1,440 | 1,440 | 0 |
| Reactivate Purchase Order Item | 543 | 543 | 0 |
| Block Purchase Order Item | 514 | 514 | 0 |
| Cancel Subsequent Invoice | 491 | 491 | 0 |
| Release Purchase Requisition | 467 | 467 | 0 |
| Change Storage Location | 415 | 415 | 0 |
| Update Order Confirmation | 244 | 244 | 0 |
| SRM: Deleted | 188 | 188 | 0 |
| Record Subsequent Invoice | 167 | 167 | 0 |
| Set Payment Block | 124 | 124 | 0 |
| SRM: Transfer Failed (E.Sys.) | 45 | 45 | 0 |
| Change Currency | 35 | 35 | 0 |
| Change Final Invoice Indicator | 11 | 11 | 0 |
| SRM: Transaction Completed | 8 | 8 | 0 |
| Change payment term | 7 | 7 | 0 |
| SRM: Held | 6 | 6 | 0 |
| SRM: Incomplete | 6 | 6 | 0 |
| Change Rejection Indicator | 2 | 2 | 0 |
