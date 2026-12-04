# S609 · STEP 3 OF PLAN v2 — ONE CLEAN STOCK RECORD: the analysis and the build list (Sanjeevni, Opus 5.5, 03-Dec-2026 21:0x IST)

**Governs:** `S607_CONSOLIDATION_PLAN_v2` step 3 (his OK 09:24 IST 03-Dec). **His word:** "START" 21:02 IST. **Rule 0.1 kept:** nothing of
step 3 is installed before step 2 is closed — tonight's 00:20 nightly check must read DOUBLE_ROW 0 · UNSURE_RENAME 0 · SALE_NO_ITEM 0.
Analysis only tonight; counts only; the 03-Dec 03:12 database copy + a spine built in the device VM from the PC's MargArchive
(476 readings) with S1087 + S1088 laid in; the three 10-Oct joins made on the copy. Nothing of the live estate written.

## 1 · The yardstick after step 2 (the copy, stock_record v1.3 rebuilt on the new spine)

| count | before step 2 (02-Dec) | after step 2 (copy) | step 3 must make it |
|---|---|---|---|
| stock of record rows | 397 | **394** = 392 live keys + 2 gone | 392 + only gone keys that still hold stock |
| DOUBLE_ROW (two rows, one key) | 3 | **0** | 0 |
| a row's name ≠ Marg's current name | ~ (F-1960) | **0** | 0 |
| a row whose key the item list does not hold | 5 (counter spellings) | **0** | 0 |
| GHOST_ROW (gone, at nothing, still on Stock check) | 5 | **2** — KNEE IMMOBILIZER 14 M TYNOR · PREDNOSIS 8 (both 0) | **0** |
| LEDGER_GHOST (the ledger lists a gone pre-rename name) | 10 | **8** — ANKLE BINDER BAMBOO L · BLING PELVIC TRACTION BELT L · KNEE SUPPORT HINGED M · L S BELT CONT GRAY UNISON XXX · SHOULDER IMMOBILISE XL UNISON · TYNOR WRIST SPLINT LF L / RT L ELAST (all last 09-Oct) · THIO Q AP TAB (merged, last 02-Nov) | **0** |
| a page figure ≠ the record (NEW count) | not measured | — | **0** |

**PREDNOSIS 8.** His rename back (03-Dec ~20:15) is in Marg's item report. From tomorrow's closing PREDNOSIS 8 is live and METHYL
PREDNOSIS 8 is the gone key. Both stood at 0 with no sales since 07-Oct — nothing to join, nothing to carry; METHYL PREDNOSIS 8 simply
leaves Stock check under step 3's rule (gone at nothing).

## 2 · Where a stock figure reaches a screen today (the readers step 3 moves onto the record)

| reader | today reads | step 3 |
|---|---|---|
| Stock check (`stock_check.py`) + Stock list (`stock_list_page.py`, its api rows) | the record | stays — the record itself made clean |
| item ledger head figures (`item_ledger.py`) | the record | stays |
| **the search box** (`item_ledger.find`) | `sp_item LIKE` (every spelling ever seen) + the raw newest `sp_close` figure | current names only (old spellings find the current item); the record's figure |
| **the item ledger's item** (`item_ledger.item`) | `sp_item … ORDER BY last_seen` — a gone pre-rename family shown as an item | `current_name(key)`; old names one plain history line ("before 10-Oct sold as …"), never an item of their own |
| **his Hub arrival panel** (`hub_panels` → `order_flow._marg_stock`) | its own Marg figure ("as old name" when dead) | the record's figure, the current name |
| **the order list's stock** (`order_rules`, `stock_figure.marg/capture_at`) | its own Marg-at-time figure | the record (the system order is HELD until step 3 closes, D1240 — no live order is moved by the switch) |
| `order_sheetcheck`, `purchase_return`, `voucher_judge` | the record's table | stay |
| `stock_watch` (count rosters, `stock_figure.shelf`) | the record's own parts (inputs, not a displayed figure) | unchanged in step 3 |
| Expiry watch | Marg's own batch export | unchanged (batch level, not item level) |

## 3 · The build list (Opus, the session after the 00:20 check reads 0)

- **K3a `stock_record.py` v2.0, clean** (820 lines; one appended S1040 wrapper folded in; nothing else changes its rules): rows only for the
  item list's keys — live keys, and a gone key only while it still holds a figure (Marg, shelf or waiting ≠ 0), marked "not in Marg since
  <day>"; every name through `current_name`. **Proof:** the old and new record side by side on a copy — every agreeing item identical, only
  the two gone-at-nothing rows leave; the shop's total identical.
- **K3b the item ledger, clean** (`item_ledger.py`, 1,755 lines, 56 kit marks): search and item on current names, figures from the record,
  old names inside the item's history. **His screen changes in two spots** (a search result; the history line) — a one-board mock-up before
  the build (rule 0.9).
- **K3c the readers:** the Hub arrival panel and the order list's stock read the record.
- **K3d the nightly check:** PAGE_FIGURE — each page's own output (Stock check api rows, the ledger's find, the Hub panel, the order list)
  against the record → 0. GHOST_ROW and LEDGER_GHOST must read 0.
- **Closed when** the next nightly reads 0 on GHOST_ROW · LEDGER_GHOST · PAGE_FIGURE. Then step 4 (one order reader, F-1963) and the
  system-order restart on his word.

**Not in step 3:** the S229 build (`spine_cadence.py`) stays on — six files still read its tables (`scan_register`, `hub_panels`,
`item_check`, `purchase_app`, `marg_right`, `item_alias`); their move is step 5's.
