# Phase 4: Waiting Time Bottlenecks & Rework (Q2)

All durations are measured in **days** within the valid log period (`2018-01-01` to `2019-01-31` UTC) where step A precedes step B (`event_index_A < event_index_B` and `ts_B >= ts_A`). Groups with `< 30` cases are excluded.

## Q2 Top 5 Longest Waits (Overall Process Steps)

| Rank | Step Transition | Cases (`n >= 30`) | Median (`p50`, days) | 90th Percentile (`p90`, days) | Mean (days) |
|---:|---|---:|---:|---:|---:|
| 1 | IR -> Clear | 183,269 | 42.05 | 97.11 | 48.17 |
| 2 | Remove Block -> Clear | 49,135 | 28.90 | 93.04 | 37.93 |
| 3 | GR -> IR | 194,010 | 11.28 | 47.97 | 20.57 |
| 4 | PO -> GR | 234,479 | 10.02 | 34.12 | 15.48 |
| 5 | Vendor Invoice -> IR | 207,572 | 9.58 | 45.44 | 18.46 |

## All Milestone Step Transitions (Overall)

| Step Transition | Cases | Median (`p50`, days) | `p90` (days) | Mean (days) |
|---|---:|---:|---:|---:|
| IR -> Clear | 183,269 | 42.05 | 97.11 | 48.17 |
| Remove Block -> Clear | 49,135 | 28.90 | 93.04 | 37.93 |
| GR -> IR | 194,010 | 11.28 | 47.97 | 20.57 |
| PO -> GR | 234,479 | 10.02 | 34.12 | 15.48 |
| Vendor Invoice -> IR | 207,572 | 9.58 | 45.44 | 18.46 |
| IR -> Remove Block | 55,791 | 6.18 | 58.02 | 19.71 |
| Req -> PO | 46,585 | 0.45 | 1.45 | 0.92 |

## Split by Item Category (`n >= 30`)

| Item Category | Step | Cases | `p50` (days) | `p90` (days) |
|---|---|---:|---:|---:|
| 3-way match, invoice before GR | IR -> Clear | 173,299 | 42.92 | 97.85 |
| 3-way match, invoice before GR | Remove Block -> Clear | 47,362 | 29.21 | 93.68 |
| 3-way match, invoice after GR | IR -> Clear | 9,667 | 26.32 | 70.86 |
| 3-way match, invoice after GR | GR -> IR | 11,128 | 26.04 | 79.54 |
| 3-way match, invoice after GR | Vendor Invoice -> IR | 10,656 | 23.63 | 63.52 |
| Consignment | PO -> GR | 13,466 | 19.96 | 46.02 |
| 3-way match, invoice after GR | Remove Block -> Clear | 1,773 | 16.73 | 60.88 |
| 2-way match | Vendor Invoice -> IR | 643 | 12.50 | 35.47 |
| 3-way match, invoice before GR | GR -> IR | 182,882 | 10.86 | 45.18 |
| 3-way match, invoice before GR | PO -> GR | 206,474 | 9.74 | 33.10 |
| 3-way match, invoice before GR | Vendor Invoice -> IR | 196,273 | 9.32 | 43.26 |
| 3-way match, invoice after GR | IR -> Remove Block | 2,228 | 8.28 | 65.38 |
| 3-way match, invoice before GR | IR -> Remove Block | 53,562 | 6.12 | 57.97 |
| 2-way match | IR -> Clear | 303 | 5.21 | 22.00 |
| 3-way match, invoice after GR | PO -> GR | 14,539 | 4.07 | 29.21 |
| Consignment | Req -> PO | 2,799 | 0.62 | 2.41 |
| 3-way match, invoice after GR | Req -> PO | 1,220 | 0.54 | 1.33 |
| 3-way match, invoice before GR | Req -> PO | 42,566 | 0.44 | 1.44 |

## Top 5 Slowest Spend Areas on `IR -> Clear` (`n >= 30`)

| Spend Area | Cases | `p50` (days) | `p90` (days) |
|---|---:|---:|---:|
| Packaging | 76,608 | 69.03 | 108.10 |
| Titanium Dioxides | 572 | 58.12 | 80.27 |
| Latex & Monomers | 3,079 | 57.96 | 76.04 |
| Specialty Resins | 1,591 | 56.02 | 73.81 |
| Solvents | 1,793 | 54.84 | 76.12 |

## Top 5 Slowest Vendors on `IR -> Clear` (`n >= 30`)

| Vendor ID | Vendor Name | Cases | `p50` (days) | `p90` (days) |
|---|---|---:|---:|---:|
| vendorID_0136 | vendor_0135 | 10,598 | 105.94 | 120.12 |
| vendorID_0103 | vendor_0103 | 3,855 | 99.67 | 112.01 |
| vendorID_0278 | vendor_0270 | 940 | 99.18 | 111.21 |
| vendorID_0633 | vendor_0610 | 40 | 93.05 | 103.58 |
| vendorID_0120 | vendor_0119 | 10,506 | 91.72 | 108.48 |

## Top 5 Slowest Vendors on `PO -> GR` (`n >= 30`)

| Vendor ID | Vendor Name | Cases | `p50` (days) | `p90` (days) |
|---|---|---:|---:|---:|
| vendorID_1101 | vendor_1048 | 183 | 133.32 | 151.70 |
| vendorID_0056 | vendor_0056 | 119 | 119.78 | 161.01 |
| vendorID_1382 | vendor_1319 | 58 | 115.29 | 122.91 |
| vendorID_1085 | vendor_1034 | 89 | 94.20 | 125.65 |
| vendorID_0555 | vendor_0539 | 763 | 84.93 | 148.86 |

## Rework Counts (Changes, Reversals & Blocks)

- **Cases with at least one rework/block activity:** `91,389`
- **Cases with repeated occurrences (`>1`) of the same rework/block activity:** `5,861`

| Type | Activity | Events | Cases Affected | Cases with Repeated (`>1`) |
|---|---|---:|---:|---:|
| Block | Remove Payment Block | 57,136 | 55,839 | 1,110 |
| Change | Change Quantity | 21,449 | 17,590 | 2,472 |
| Change | Change Price | 12,423 | 11,224 | 870 |
| Reversal | Delete Purchase Order Item | 8,875 | 8,839 | 36 |
| Change | Change Approval for Purchase Order | 7,541 | 4,377 | 869 |
| Reversal | Cancel Invoice Receipt | 7,096 | 6,471 | 420 |
| Change | Change Delivery Indicator | 3,289 | 2,975 | 277 |
| Reversal | Cancel Goods Receipt | 3,096 | 2,470 | 250 |
| Change | SRM: Change was Transmitted | 1,440 | 1,440 | 0 |
| Block | Block Purchase Order Item | 514 | 499 | 14 |
| Reversal | Cancel Subsequent Invoice | 491 | 476 | 14 |
| Change | Change Storage Location | 415 | 364 | 30 |
| Change | Update Order Confirmation | 244 | 227 | 14 |
| Reversal | SRM: Deleted | 188 | 143 | 35 |
| Block | Set Payment Block | 124 | 122 | 2 |
| Change | Change Currency | 35 | 35 | 0 |
| Change | Change Final Invoice Indicator | 11 | 11 | 0 |
| Change | Change payment term | 7 | 7 | 0 |
| Change | Change Rejection Indicator | 2 | 1 | 1 |
