# Phase 3: Process Map, Variants & Conformance (Q1)

## Q1 Answer: Share of Purchase Order Items Off the Expected Path

- **Total PO items analyzed:** `251,734`
- **Off-path (all rules `R1`–`R6`, across all items):** `9,480` / `251,734` (**3.77%**)
- **Off-path (core matching/change rules `R1`–`R5` only, excluding post-facto PO `R6`):** `5,932` / `251,734` (**2.36%**)
- **Off-path among closed/evaluable items (`conformant + violation = 197,625`):** **4.80%**
- **Lifecycle separation (not counted as violations unless a rule triggered):** `188,145` conformant completed, `35,022` open recent (`>= 2018-11-01`), `10,294` stale incomplete (`< 2018-11-01`), and `8,793` cleanly deleted items.

## Category Breakdown

| Item Category | Total | Conformant | Violation (R1-R6) | Core (R1-R5) | Open Recent | Stale Incomplete | Deleted Clean | Off-Path % (All) | Off-Path % (Evaluable) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3-way match, invoice before GR | 221,010 | 165,744 | 8,166 | 5,528 | 31,747 | 7,340 | 8,013 | 3.69% | 4.70% |
| 3-way match, invoice after GR | 15,182 | 8,970 | 709 | 393 | 2,371 | 2,780 | 352 | 4.67% | 7.33% |
| Consignment | 14,498 | 13,388 | 0 | 0 | 617 | 71 | 422 | 0.00% | 0.00% |
| 2-way match | 1,044 | 43 | 605 | 11 | 287 | 103 | 6 | 57.95% | 93.36% |

## Rule Breakdown by Category

| Item Category | R1 Missing GR | R2 Cleared No IR | R3 Wrong Order | R4 Post-Approval/IR Change | R5 Forbidden Step | R6 Post-Facto PO | Info: Worth Shift |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3-way match, invoice before GR | 673 | 1,515 | 89 | 3,939 | 0 | 2,726 | 655 |
| 3-way match, invoice after GR | 1 | 41 | 0 | 354 | 0 | 362 | 3,977 |
| Consignment | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2-way match | 0 | 2 | 0 | 9 | 0 | 605 | 0 |

## Top 5 Process Variants & Top Directly-Follows Edges per Category

### 3-way match, invoice before GR
**Top 5 Variants:**
- `#1` (`47,959`, `21.70%`): `Create Purchase Order Item -> Vendor creates invoice -> Record Goods Receipt -> Record Invoice Receipt -> Clear Invoice`
- `#2` (`29,410`, `13.31%`): `Create Purchase Order Item -> Record Goods Receipt -> Vendor creates invoice -> Record Invoice Receipt -> Clear Invoice`
- `#3` (`10,854`, `4.91%`): `Create Purchase Order Item -> Vendor creates invoice -> Record Goods Receipt -> Record Invoice Receipt -> Remove Payment Block -> Clear Invoice`
- `#4` (`9,694`, `4.39%`): `Create Purchase Order Item -> Receive Order Confirmation -> Record Goods Receipt -> Vendor creates invoice -> Record Invoice Receipt -> Clear Invoice`
- `#5` (`8,835`, `4.00%`): `Create Purchase Order Item -> Vendor creates invoice -> Record Invoice Receipt -> Record Goods Receipt -> Remove Payment Block -> Clear Invoice`

**Top 5 Process Map Transitions:**
- `Record Invoice Receipt` -> `Clear Invoice` (`125,258`)
- `Record Goods Receipt` -> `Record Invoice Receipt` (`106,525`)
- `Vendor creates invoice` -> `Record Goods Receipt` (`103,438`)
- `Create Purchase Order Item` -> `Vendor creates invoice` (`98,700`)
- `Vendor creates invoice` -> `Record Invoice Receipt` (`89,499`)

### 3-way match, invoice after GR
**Top 5 Variants:**
- `#1` (`2,327`, `15.33%`): `Create Purchase Order Item -> Vendor creates invoice -> Record Goods Receipt -> Record Invoice Receipt -> Clear Invoice`
- `#2` (`1,388`, `9.14%`): `Create Purchase Order Item -> Record Goods Receipt -> Vendor creates invoice -> Record Invoice Receipt -> Clear Invoice`
- `#3` (`529`, `3.48%`): `Create Purchase Order Item -> Vendor creates invoice -> Record Goods Receipt -> Record Invoice Receipt -> Remove Payment Block -> Clear Invoice`
- `#4` (`482`, `3.17%`): `Create Purchase Order Item -> Record Goods Receipt`
- `#5` (`342`, `2.25%`): `Create Purchase Order Item -> Record Goods Receipt -> Record Invoice Receipt`

**Top 5 Process Map Transitions:**
- `Record Service Entry Sheet` -> `Record Service Entry Sheet` (`139,107`)
- `Record Goods Receipt` -> `Record Goods Receipt` (`40,624`)
- `Record Goods Receipt` -> `Record Service Entry Sheet` (`23,151`)
- `Record Service Entry Sheet` -> `Record Goods Receipt` (`19,183`)
- `Record Invoice Receipt` -> `Clear Invoice` (`9,427`)

### Consignment
**Top 5 Variants:**
- `#1` (`8,776`, `60.53%`): `Create Purchase Order Item -> Record Goods Receipt`
- `#2` (`1,710`, `11.79%`): `Create Purchase Requisition Item -> Create Purchase Order Item -> Record Goods Receipt`
- `#3` (`511`, `3.52%`): `Create Purchase Order Item -> Record Goods Receipt -> Record Goods Receipt`
- `#4` (`468`, `3.23%`): `Create Purchase Order Item -> Receive Order Confirmation -> Record Goods Receipt`
- `#5` (`433`, `2.99%`): `Create Purchase Order Item -> Change Quantity -> Record Goods Receipt`

**Top 5 Process Map Transitions:**
- `Create Purchase Order Item` -> `Record Goods Receipt` (`11,938`)
- `Create Purchase Requisition Item` -> `Create Purchase Order Item` (`2,790`)
- `Record Goods Receipt` -> `Record Goods Receipt` (`1,674`)
- `Change Quantity` -> `Record Goods Receipt` (`881`)
- `Create Purchase Order Item` -> `Change Quantity` (`855`)

### 2-way match
**Top 5 Variants:**
- `#1` (`226`, `21.65%`): `Create Purchase Order Item -> Change Approval for Purchase Order`
- `#2` (`217`, `20.79%`): `Vendor creates invoice -> Create Purchase Order Item -> Change Approval for Purchase Order -> Record Invoice Receipt`
- `#3` (`93`, `8.91%`): `Change Approval for Purchase Order -> Change Approval for Purchase Order -> Create Purchase Order Item -> Change Approval for Purchase Order`
- `#4` (`76`, `7.28%`): `Vendor creates invoice -> Create Purchase Order Item -> Change Approval for Purchase Order -> Record Invoice Receipt -> Clear Invoice`
- `#5` (`32`, `3.07%`): `Vendor creates invoice -> Create Purchase Order Item -> Change Approval for Purchase Order -> Record Invoice Receipt -> Clear Invoice -> Change Approval for Purchase Order -> Change Approval for Purchase Order`

**Top 5 Process Map Transitions:**
- `Change Approval for Purchase Order` -> `Change Approval for Purchase Order` (`1,407`)
- `Create Purchase Order Item` -> `Change Approval for Purchase Order` (`982`)
- `Change Approval for Purchase Order` -> `Record Invoice Receipt` (`595`)
- `Vendor creates invoice` -> `Create Purchase Order Item` (`426`)
- `Change Approval for Purchase Order` -> `Create Purchase Order Item` (`325`)

## Hand-Traced Flagged Cases (10 Verification Examples)

### Trace 1: `4508071078_00010` | 3-way match, invoice after GR | Rules: `R1,R2` | Status: `completed` | net_gr=-1, net_ir=-1
- `[0]` `2018-11-28 10:53:00Z` | **Create Purchase Order Item** | user=`user_040` | worth=334.0
- `[1]` `2018-11-28 12:11:00Z` | **Cancel Goods Receipt** | user=`user_224` | worth=334.0
- `[2]` `2018-11-29 06:55:00Z` | **Change Price** | user=`user_040` | worth=334.0
- `[3]` `2018-11-29 22:59:00Z` | **Vendor creates debit memo** | user=`NONE` | worth=334.0
- `[4]` `2018-12-12 06:09:00Z` | **Cancel Invoice Receipt** | user=`user_001` | worth=334.0
- `[5]` `2019-01-10 14:45:00Z` | **Clear Invoice** | user=`user_002` | worth=334.0

### Trace 2: `4507039457_00050` | 3-way match, invoice before GR | Rules: `R1,R2` | Status: `completed` | net_gr=-1, net_ir=0
- `[0]` `2018-06-27 10:02:00Z` | **Create Purchase Order Item** | user=`user_193` | worth=10289.0
- `[1]` `2018-06-27 10:11:00Z` | **Cancel Goods Receipt** | user=`user_375` | worth=10289.0
- `[2]` `2018-06-30 21:59:00Z` | **Vendor creates debit memo** | user=`NONE` | worth=10289.0
- `[3]` `2018-06-30 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=10289.0
- `[4]` `2018-07-10 13:53:00Z` | **Change Price** | user=`user_193` | worth=10289.0
- `[5]` `2018-08-21 10:57:00Z` | **Cancel Invoice Receipt** | user=`user_020` | worth=10289.0
- `[6]` `2018-09-04 11:48:00Z` | **Record Invoice Receipt** | user=`user_015` | worth=10289.0
- `[7]` `2018-09-04 11:51:00Z` | **Clear Invoice** | user=`user_015` | worth=10289.0

### Trace 3: `4507005462_00010` | 3-way match, invoice before GR | Rules: `R2` | Status: `completed` | net_gr=1, net_ir=0
- `[0]` `2018-01-25 14:34:00Z` | **Create Purchase Order Item** | user=`user_068` | worth=6998.0
- `[1]` `2018-02-16 10:18:00Z` | **Record Goods Receipt** | user=`user_058` | worth=6998.0
- `[2]` `2018-02-27 22:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=6998.0
- `[3]` `2018-03-14 15:23:00Z` | **Record Invoice Receipt** | user=`user_001` | worth=6998.0
- `[4]` `2018-03-19 16:11:00Z` | **Remove Payment Block** | user=`user_006` | worth=6998.0
- `[5]` `2018-04-05 13:48:00Z` | **Clear Invoice** | user=`user_002` | worth=6998.0
- `[6]` `2018-04-18 21:59:00Z` | **Vendor creates debit memo** | user=`NONE` | worth=6998.0
- `[7]` `2018-07-24 11:16:00Z` | **Cancel Invoice Receipt** | user=`user_001` | worth=6998.0
- `[8]` `2018-08-03 15:03:00Z` | **Clear Invoice** | user=`user_002` | worth=6998.0

### Trace 4: `4507076093_00020` | 2-way match | Rules: `R2,R6` | Status: `deleted` | net_gr=0, net_ir=0
- `[0]` `2018-02-28 22:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=6496.0
- `[1]` `2018-02-28 22:59:00Z` | **Vendor creates debit memo** | user=`NONE` | worth=6496.0
- `[2]` `2018-04-04 13:07:00Z` | **Create Purchase Order Item** | user=`user_602` | worth=6496.0
- `[3]` `2018-04-04 13:28:00Z` | **Change Approval for Purchase Order** | user=`user_603` | worth=6496.0
- `[4]` `2018-04-06 09:52:00Z` | **Record Invoice Receipt** | user=`user_359` | worth=6496.0
- `[5]` `2018-05-03 12:27:00Z` | **Cancel Invoice Receipt** | user=`user_359` | worth=6496.0
- `[6]` `2018-05-03 12:28:00Z` | **Clear Invoice** | user=`user_359` | worth=6496.0
- `[7]` `2018-05-04 08:32:00Z` | **Delete Purchase Order Item** | user=`user_602` | worth=6496.0

### Trace 5: `4507036089_00020` | 3-way match, invoice before GR | Rules: `R3` | Status: `completed` | net_gr=1, net_ir=1
- `[0]` `2018-06-12 22:07:00Z` | **Create Purchase Order Item** | user=`user_057` | worth=597.0
- `[1]` `2018-06-20 21:59:00Z` | **Vendor creates debit memo** | user=`NONE` | worth=597.0
- `[2]` `2018-06-20 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=597.0
- `[3]` `2018-07-23 11:22:00Z` | **Record Invoice Receipt** | user=`user_001` | worth=597.0
- `[4]` `2018-08-02 10:05:00Z` | **Cancel Invoice Receipt** | user=`user_015` | worth=597.0
- `[5]` `2018-08-02 10:05:00Z` | **Clear Invoice** | user=`user_015` | worth=597.0
- `[6]` `2018-09-26 06:34:00Z` | **Record Goods Receipt** | user=`user_207` | worth=597.0
- `[7]` `2018-11-01 09:42:00Z` | **Record Invoice Receipt** | user=`user_001` | worth=597.0
- `[8]` `2018-11-07 08:36:00Z` | **Remove Payment Block** | user=`user_015` | worth=597.0
- `[9]` `2018-11-08 15:43:00Z` | **Clear Invoice** | user=`user_002` | worth=597.0

### Trace 6: `4507007881_00010` | 3-way match, invoice after GR | Rules: `R4` | Status: `completed` | net_gr=16, net_ir=10
- `[0]` `2018-02-06 09:54:00Z` | **Create Purchase Order Item** | user=`user_223` | worth=601021.0
- `[1]` `2018-02-26 15:43:00Z` | **Change Price** | user=`user_223` | worth=601021.0
- `[2]` `2018-02-28 17:19:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[3]` `2018-02-28 17:19:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[4]` `2018-02-28 22:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[5]` `2018-03-21 10:07:00Z` | **Record Invoice Receipt** | user=`user_001` | worth=601021.0
- `[6]` `2018-03-29 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[7]` `2018-03-31 13:10:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[8]` `2018-03-31 13:10:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[9]` `2018-04-05 11:26:00Z` | **Record Invoice Receipt** | user=`user_006` | worth=601021.0
- `[10]` `2018-04-26 09:16:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[11]` `2018-04-30 12:05:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[12]` `2018-04-30 12:05:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[13]` `2018-04-30 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[14]` `2018-05-23 14:25:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[15]` `2018-05-23 14:25:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[16]` `2018-05-24 11:37:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[17]` `2018-05-31 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[18]` `2018-06-01 13:18:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[19]` `2018-06-01 13:18:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[20]` `2018-06-29 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[21]` `2018-06-30 11:51:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[22]` `2018-06-30 11:51:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[23]` `2018-07-13 11:44:00Z` | **Record Invoice Receipt** | user=`user_001` | worth=601021.0
- `[24]` `2018-07-19 09:06:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[25]` `2018-07-19 09:06:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[26]` `2018-07-19 09:16:00Z` | **Record Invoice Receipt** | user=`user_004` | worth=1803064.0
- `[27]` `2018-07-20 10:31:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[28]` `2018-07-26 16:09:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[29]` `2018-07-31 15:29:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[30]` `2018-07-31 15:29:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[31]` `2018-07-31 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[32]` `2018-08-29 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[33]` `2018-08-31 17:00:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[34]` `2018-08-31 17:00:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[35]` `2018-09-18 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[36]` `2018-09-25 08:54:00Z` | **Record Invoice Receipt** | user=`user_004` | worth=601021.0
- `[37]` `2018-09-28 11:58:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[38]` `2018-09-28 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[39]` `2018-10-02 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=601021.0
- `[40]` `2018-10-04 12:43:00Z` | **Record Invoice Receipt** | user=`user_001` | worth=601021.0
- `[41]` `2018-10-08 12:45:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[42]` `2018-10-08 12:45:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[43]` `2018-10-09 09:17:00Z` | **Record Invoice Receipt** | user=`user_012` | worth=601021.0
- `[44]` `2018-10-11 11:47:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[45]` `2018-10-23 13:52:00Z` | **Record Invoice Receipt** | user=`user_020` | worth=601021.0
- `[46]` `2018-10-26 09:04:00Z` | **Clear Invoice** | user=`user_005` | worth=601021.0
- `[47]` `2018-10-31 17:12:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[48]` `2018-10-31 17:12:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[49]` `2018-11-29 15:17:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[50]` `2018-11-30 18:08:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[51]` `2018-11-30 18:08:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[52]` `2018-11-30 18:28:00Z` | **Change Price** | user=`user_223` | worth=601021.0
- `[53]` `2018-11-30 18:29:00Z` | **Change Price** | user=`user_223` | worth=601021.0
- `[54]` `2018-11-30 18:35:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[55]` `2018-11-30 18:35:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[56]` `2018-12-13 13:52:00Z` | **Record Invoice Receipt** | user=`user_015` | worth=601021.0
- `[57]` `2018-12-14 15:50:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0
- `[58]` `2018-12-21 13:54:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[59]` `2018-12-21 13:54:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[60]` `2018-12-21 13:58:00Z` | **Change Price** | user=`user_223` | worth=601021.0
- `[61]` `2018-12-21 13:59:00Z` | **Change Price** | user=`user_223` | worth=601021.0
- `[62]` `2018-12-21 14:08:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[63]` `2018-12-21 14:08:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[64]` `2018-12-21 16:28:00Z` | **Record Goods Receipt** | user=`user_273` | worth=601021.0
- `[65]` `2018-12-21 16:28:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=601021.0
- `[66]` `2018-12-31 10:52:00Z` | **Record Invoice Receipt** | user=`user_013` | worth=2404086.0
- `[67]` `2019-01-07 16:05:00Z` | **Remove Payment Block** | user=`user_015` | worth=601021.0
- `[68]` `2019-01-10 14:46:00Z` | **Clear Invoice** | user=`user_002` | worth=601021.0

### Trace 7: `4507005345_00010` | 3-way match, invoice before GR | Rules: `R4` | Status: `completed` | net_gr=1, net_ir=1
- `[0]` `2018-01-25 10:21:00Z` | **Create Purchase Order Item** | user=`user_091` | worth=41896.0
- `[1]` `2018-01-30 22:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=41896.0
- `[2]` `2018-01-31 13:29:00Z` | **Record Invoice Receipt** | user=`user_012` | worth=41896.0
- `[3]` `2018-02-12 13:21:00Z` | **Record Goods Receipt** | user=`user_031` | worth=41896.0
- `[4]` `2018-02-12 15:25:00Z` | **Remove Payment Block** | user=`user_006` | worth=41896.0
- `[5]` `2018-03-13 22:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=41896.0
- `[6]` `2018-03-19 11:39:00Z` | **Record Invoice Receipt** | user=`user_020` | worth=41896.0
- `[7]` `2018-03-22 16:45:00Z` | **Change Quantity** | user=`user_091` | worth=41896.0
- `[8]` `2018-03-24 08:34:00Z` | **Remove Payment Block** | user=`user_006` | worth=41896.0
- `[9]` `2018-03-29 13:09:00Z` | **Clear Invoice** | user=`user_002` | worth=41896.0
- `[10]` `2018-05-24 11:34:00Z` | **Clear Invoice** | user=`user_002` | worth=41896.0
- `[11]` `2018-12-20 13:17:00Z` | **Cancel Invoice Receipt** | user=`user_073` | worth=41896.0

### Trace 8: `4507075968_00070` | 2-way match | Rules: `R6` | Status: `stale_incomplete` | net_gr=0, net_ir=1
- `[0]` `2018-01-22 10:39:00Z` | **Change Approval for Purchase Order** | user=`user_603` | worth=22115.0
- `[1]` `2018-02-21 13:08:00Z` | **Change Approval for Purchase Order** | user=`user_602` | worth=22115.0
- `[2]` `2018-02-21 13:22:00Z` | **Change Approval for Purchase Order** | user=`user_603` | worth=22115.0
- `[3]` `2018-03-05 11:07:00Z` | **Change Approval for Purchase Order** | user=`user_602` | worth=22115.0
- `[4]` `2018-03-05 11:09:00Z` | **Change Approval for Purchase Order** | user=`user_603` | worth=22115.0
- `[5]` `2018-05-21 07:55:00Z` | **Change Approval for Purchase Order** | user=`user_602` | worth=22115.0
- `[6]` `2018-05-21 09:46:00Z` | **Change Approval for Purchase Order** | user=`user_603` | worth=22115.0
- `[7]` `2018-05-25 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=22115.0
- `[8]` `2018-06-06 12:20:00Z` | **Change Approval for Purchase Order** | user=`user_602` | worth=22115.0
- `[9]` `2018-06-06 12:20:00Z` | **Create Purchase Order Item** | user=`user_602` | worth=22115.0
- `[10]` `2018-06-06 12:37:00Z` | **Change Approval for Purchase Order** | user=`user_603` | worth=22115.0
- `[11]` `2018-06-07 08:33:00Z` | **Record Invoice Receipt** | user=`user_359` | worth=22115.0
- `[12]` `2018-09-14 06:56:00Z` | **Change Approval for Purchase Order** | user=`user_602` | worth=22115.0
- `[13]` `2018-09-14 07:22:00Z` | **Change Approval for Purchase Order** | user=`user_603` | worth=22115.0

### Trace 9: `4507007050_00020` | 3-way match, invoice after GR | Rules: `R6` | Status: `completed` | net_gr=1, net_ir=1
- `[0]` `2018-02-07 22:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=39.0
- `[1]` `2018-03-06 16:06:00Z` | **Create Purchase Order Item** | user=`user_164` | worth=39.0
- `[2]` `2018-03-07 05:46:00Z` | **Record Goods Receipt** | user=`user_173` | worth=39.0
- `[3]` `2018-03-07 05:46:00Z` | **Record Service Entry Sheet** | user=`NONE` | worth=39.0
- `[4]` `2018-03-07 09:10:00Z` | **Record Invoice Receipt** | user=`user_007` | worth=39.0
- `[5]` `2018-03-22 12:32:00Z` | **Clear Invoice** | user=`user_005` | worth=39.0

### Trace 10: `4507005362_00030` | 3-way match, invoice after GR | Rules: `R2` | Status: `completed` | net_gr=1, net_ir=0
- `[0]` `2018-02-05 09:22:00Z` | **Create Purchase Order Item** | user=`user_216` | worth=1594.0
- `[1]` `2018-03-20 13:05:00Z` | **Change Quantity** | user=`user_216` | worth=1594.0
- `[2]` `2018-03-31 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=1594.0
- `[3]` `2018-03-31 21:59:00Z` | **Vendor creates debit memo** | user=`NONE` | worth=1594.0
- `[4]` `2018-04-19 21:59:00Z` | **Vendor creates invoice** | user=`NONE` | worth=1594.0
- `[5]` `2018-04-20 17:15:00Z` | **Record Goods Receipt** | user=`batch_02` | worth=1594.0
- `[6]` `2018-06-07 11:12:00Z` | **Clear Invoice** | user=`user_002` | worth=1594.0
- `[7]` `2018-06-25 12:05:00Z` | **Record Invoice Receipt** | user=`user_012` | worth=1594.0
- `[8]` `2018-06-26 00:20:00Z` | **Remove Payment Block** | user=`batch_02` | worth=1594.0
- `[9]` `2018-07-05 12:12:00Z` | **Clear Invoice** | user=`user_002` | worth=1594.0
- `[10]` `2018-11-01 15:27:00Z` | **Clear Invoice** | user=`user_002` | worth=1594.0
- `[11]` `2018-12-20 13:44:00Z` | **Cancel Invoice Receipt** | user=`user_073` | worth=1594.0

