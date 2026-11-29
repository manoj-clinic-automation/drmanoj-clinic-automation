# S552 — PURCHASE LINES: ONE ROW OF RECORD PER BILL LINE (F-1710) — the design
*Sanjeevni — Pharmacy & Marg · session 552 (Fable 5.1) · 29-Nov-2026 · analysis only (D1127); nothing built. The build by Opus after his ok.*

## 1 · What is wrong today — measured on the 29-Nov database copy (finance.db, 03:18 IST), code from the 29-Nov bundle

**The writer.** `/root/finance/purchase_app.py` `_store_lines()` (line 624) INSERTs every row of every ITEMWISE / BILLITEMWISE export it accepts. An export of a period Marg has already sent inserts the same bill lines again. Nothing is ever deleted (by design — the archive); the only mark is `purchase_export.superseded_by` (export level: "a newer export of the same family contains my period").

**The table.** `purchase_line`: **5,715 rows for 1,466 real bill lines** (Apr – 25-Nov). 844 lines are stored once; the rest 2–20 times (Sep lines up to 20 copies; this month's bills up to 7). 308 of 700 bills have lines from more than one export.

| month | rows stored | Rs (net) stored | rows a "live export" reader sees (EFF_LINE) | Rs | **one row per bill line** | **Rs** | purchase_bill (the bills' own total) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Apr | 185 | 3,90,898 | 185 | 3,90,898 | 185 | 3,90,898 | 3,82,177 |
| May | 185 | 3,72,124 | 185 | 3,72,124 | 185 | 3,72,124 | 3,68,048 |
| Jun | 211 | 4,46,253 | 211 | 4,46,253 | 211 | 4,46,253 | 4,46,252 |
| Jul | 217 | 4,77,396 | 217 | 4,77,396 | 217 | 4,77,396 | 4,76,393 |
| **Aug** | 416 | 9,85,491 | **256** | **6,12,353** | **150** | **3,54,433** | 3,54,924 |
| Sep | 2,073 | 47,86,426 | 193 | 4,38,984 | 193 | 4,38,984 | 4,31,016 |
| Oct | 1,750 | 38,56,022 | 168 | 3,72,608 | 168 | 3,72,608 | 3,72,609 |
| Nov (to 25) | 678 | 13,86,834 | 157 | 3,13,465 | 157 | 3,13,465 | 3,13,383 |
| **total** | **5,715** | **1,27,01,444** | **1,572** | **34,24,079** | **1,466** | **31,66,160** | 31,44,802 |

(Apr/May bills vs lines differ by ~Rs 4–9k from bill-level discounts / rounding — unrelated to F-1710; Jun–Nov agree within Rs 1k.)

**Three findings.**
1. **A reader that does not fold the copies sees 3.7× the purchases** (Sep: Rs 47.9 lakh for a Rs 4.4 lakh month).
2. **The "live export" fold (EFF_LINE) is right for every month but August.** The ITEMWISE exports of 01–26 Aug and 28–29 Aug (stamped 27/30-Aug) and the BILLITEMWISE export of 01–31 Aug (stamped 22-Sep) are ALL live, because ITEMWISE and BILLITEMWISE are kept as two separate families at the push (`_s864_family` unifies only BILLWISE/SUPPLIERWISE). 101 August bill lines are live twice: August reads **Rs 6.12 lakh / 256 lines instead of Rs 3.54 lakh / 150** to every EFF_LINE reader that sums or lists without its own second fold.
3. **The fold is re-invented reader by reader — seven different idioms, one of them "none":**
   - (a) `pa.EFF_LINE` / its copies (`expiry_watch.EFF_LINE_S693`, `item_ledger` inline ×2, `amir_day` `live`, the Scan App's `sorting_desk._S835_EFF_LINE`) — right but for August;
   - (b) `stock_app._dead_exports()` (the same rule written as a Python set) — same;
   - (c) "the newest `source_md5` among the bill's rows" (`scan_ask`, `provisional_s781`, `marg_right`, `purchase_app` 7435) — right;
   - (d) "the largest export per bill" (`section_count.purchases()`) — right;
   - (e) `line_type='ITEMWISE'` + a `seen` set (`item_ledger`, `expiry_watch._s693_place`) — right, and silently drops BILLITEMWISE-only lines;
   - (f) `purchase_app` month view: a candidate set per (supplier, bill) across (line_type, md5) — right;
   - (g) **no fold at all**: `hub_panels` (his Hub's order-line panel), `scan_register` (×3: the returns' line quantities, rates since a day, last bill date by item), `order_flow` (×5), `order_s778`, `marg_billwatch`, `stock_app` lines pages (`_purchases_since` folds by dead exports; the two listing routes at 4854/4889 fold by hand), `claim_queue` (existence checks only — harmless).
   - **The spine is NOT affected**: `spine_build.py` reads the Marg files itself and keeps ONE authority export per day (`auth_pl`), so `sp_purchase_line` already holds one row per bill line; the stock of record (`stock_figure`) reads the spine. S952's judgments are not inflated.

**What he sees wrong today (figure by figure, the live copy):**
- **His Hub, an order line's panel — "Marg's purchases from KEDAR since 01-Nov (141 lines)"**: 33 real lines; the pick list repeats each bill line up to 7 times and caps at 60 rows, so later real lines never reach the list. SHIVAAZ 122 for 24, GUNINA 75 for 19, YUVIKA 61 for 18, L.K. 41 for 9.
- **The purchase page's August** (and any item's August receipts on the item ledger's purchase list where the second fold is absent): the month's lines Rs 6.12 L / 256 where the bills total Rs 3.54 L / 150.
- The returns tracker (`scan_register` `lines_of`): return bills have one copy today (8 of 8) — correct by luck; the next re-export covering a return's month doubles the quantity it matches.
- Everything that reads the spine (Stock check, the record, the judges, Darpan's counts) — correct, unchanged.

## 2 · The decision (made; one line)
**`purchase_line` keeps every copy (the archive stays, nothing deleted), gains `seq` (the line's place in its bill in its export) and `cur` (1 = the copy of record), one marking pass sets them after every push, a view `purchase_line_now` shows the record, and every reader reads the record — the fold lives in ONE place, the same rule the spine already uses (one authority export per day).**

### 2.1 The key of one bill line
`(supplier_norm, bill_no, bill_date, seq)` where `seq` = the row's 1-based position among its bill's rows **within its own export** (Marg prints a bill's lines in entry order; every export of the bill prints them in the same order). A line Marg itself repeats on a bill (same item, batch, qty twice) is two rows with seq n and n+1 — kept as two, never merged. (Item name / batch are NOT in the key: a re-export after Amir corrects a name or batch must replace the line, not add a second.)

### 2.2 The copy of record (`cur = 1`)
For each bill date D: the **authority export** A(D) = the newest-stamped **live** export of the lines family (ITEMWISE **or** BILLITEMWISE — one family here, exactly as `spine_build.auth_pl`) whose period contains D. A row is current when its `source_md5 = A(bill_date)`. Every other copy of that bill's lines: `cur = 0`. A bill present in an older live export but absent from its day's authority: its rows `cur = 0` (the authority export is the day's truth — Marg deleted or re-keyed the bill; the same as the spine). An undated row (bill_date NULL — none today): current while its export is live.
→ This cures August by itself (the 22-Sep BILLITEMWISE is the authority for 01–31 Aug: 150 rows current; the 106 ITEMWISE rows `cur = 0`). `superseded_by` and the push's supersession rules are **not changed** (no new semantics at the export level).

### 2.3 "A re-export updates instead of adding"
The push still inserts the new export's rows (the archive). In the **same transaction**, `_mark_current(con)` runs after `_redate_lines()`: the new rows of every bill date the export is now authority for become `cur = 1`, the older copies `cur = 0`. To every reader the bill line was updated; to the archive a copy was added. Storage: ~700 rows a month — nothing.

### 2.4 Folding the existing copies (the install, once)
`ALTER TABLE purchase_line ADD COLUMN seq INTEGER; ADD COLUMN cur INTEGER` → `_mark_current` over all 5,715 rows → expected **1,466 current** (Apr 185 · May 185 · Jun 211 · Jul 217 · Aug 150 · Sep 193 · Oct 168 · Nov 157), 4,249 kept aside with `cur = 0`. Ids never change; nothing deleted; a table `s9xx_fold (id, cur_before)` records the pass for the undo. `purchase_audit` gets one row (`fold_s9xx`, counts per month).

### 2.5 The readers
- `pa.EFF_LINE` becomes `"l.cur = 1"` — `porders`, `order_rules`, `order_sheet`, `item_check`, `order_d1053` follow with no edit of their own.
- Kit B edits the rest to the same one test: `hub_panels` · `scan_register` ×3 · `order_flow` ×5 · `order_s778` ×2 · `marg_billwatch` · `section_count.purchases()` · `stock_app` (`_dead_exports` callers + the two listing routes) · `claim_queue` ×4 · `item_ledger` ×2 · `expiry_watch` (`EFF_LINE_S693`) · `amir_day` (`live`) · `scan_ask` · `provisional_s781` · `marg_right` · `purchase_app` 7435 and the month view (the per-bill candidate set stays — it chooses the line_type to show — on current rows only). The "newest md5" / `seen` steps may stay (harmless on current rows) — removed only where the walk proves the figure identical.
- **The Scan App's** `/root/assetapp/sorting_desk.py` `_S835_EFF_LINE` → `l.cur = 1`: ONE constant; a PLANNED line on `board/_numbers` first (D646), built on the newest bundle, the Scan App chat told at the close.
- **The parent:** no file. `month_read.py` reaches purchases through `purchase_app` (bills, not lines).
- **The spine:** untouched. The kit's control compares `purchase_line_now` with `sp_purchase_line`: rows per month equal, net per month within Rs 1 per bill (the spine's own gate G).

### 2.6 Going forward: the daily self-check
One line in S952's daily record check (`record_judges.py`, Sanjeevni's own): *current rows per month = the spine's rows per month; no bill line with two current copies other than seq-repeats; no month whose current net differs from its bills by more than 1 %* — red on his Stock check header and the health page leg as the other record lines are.

## 3 · The kits (for Opus, after his ok) — both Sanjeevni's own
**Kit A — `S9xx_PURCHASE_LINE_CUR`** (`/root/finance/purchase_app.py` only + the install): the two columns · `_mark_current()` (called from the push after `_redate_lines`, and by `_ensure` once when `cur IS NULL` rows exist) · the view `purchase_line_now` · `EFF_LINE = "l.cur = 1"` · the fold of the 5,715 with `s9xx_fold` and the audit row · the self-check line.
**Kit B — `S9xx_PURCHASE_LINE_READERS`**: the 15 Sanjeevni files of §2.5 + the Scan App's one constant (PLANNED line first). Figure by figure on the live copy before/after (A-D165): every month but August identical for every reader; August and the Hub's order-line panel change as §1 says.

**The walk (both kits, made-up root, the 29-Nov copy):** push a made-up ITEMWISE month (3 bills, one with a repeated line) → 1 current copy per bill line, 2 for the repeat · re-push with one line's batch changed and one bill gone → the changed line replaced (old `cur = 0`), the gone bill's rows `cur = 0`, ids unchanged · a BILLITEMWISE export containing the month → it becomes the authority, the ITEMWISE rows `cur = 0`, the month's net unchanged · a part list (S795) → superseded as today, marks nothing · the live copy: current rows per month = the table in §1 and = `sp_purchase_line` per month · `_redate_lines` after the mark: a late BILLWISE re-dating a bill moves its lines' `cur` with the date (the mark re-runs) · the readers' figures (kit B) old vs new per §1.
**The control that goes red on today's files:** on the FROM bytes `SELECT cur FROM purchase_line` has no column (red) and the Aug live count is 256 ≠ 150 (red); on the TO bytes both green.
**The undo:** `.bak_S9xx_*` restores the FROM files (the columns stay, ignored by the old code — EFF_LINE on the old bytes reads as before); `s9xx_fold` restores `cur` to NULL; the audit row says so.
**Rehearsal:** dry · red@4 · install · again (no second fold, counts equal) · undo · wrong FROM. Cold review + second look + re-look by separate agents; NO_PHONE_NUMBERS on the kit's files; his publish + one server line.

## 4 · Open questions — none for him. Decisions above are mine (D at the close): the key (§2.1), the authority rule = the spine's (§2.2), the archive kept (§2.3), the Scan App constant by PLANNED line (§2.5).

*S552_PURCHASE_ONE_ROW_DESIGN · 29-Nov-2026 · measured on finance_nightly.db 2026-11-29 03:18 IST and code_nightly.tar.gz 2026-11-29 03:18 IST (purchase_app.py c124adf3). Nothing built.*
