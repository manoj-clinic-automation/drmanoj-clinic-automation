# S646 · SJ-7 (K4c) — the plan, v1 (Sanjeevni, Fable 5.1, 07-Dec-2026 12:xx IST) — for his OK

Governs with `S611_STEP4_PLAN_v2` (K4c) and `S617_BUILD_SEQUENCE` row 10. Evidence: the live bytes (the 07-Dec bundle + today's eleven installed kits laid over it), the 07-Dec database copy, and Monday 07-Dec's order day read live. **Two kits of this row are already live today** (his "proceed with sj7" 10:34, "ok build" 11:27): S1163 (the print sheet from the cards) and S1164 (a stop lifted by Darpan's newer Marg order, told to him).

## 1 · What Monday showed (why the row matters)

Darpan's Marg sheet of 10:07 carried 39 lines. The cards (reception, Darpan's tab, the WhatsApp texts, his page) carried 36; the printed sheet 38; his November "Stop it everywhere" of CHEXID D and LINVIZ 600 — both nearly out — had dropped them from the cards **silently**. Three readers of one order, three answers. That is exactly what K4c exists to end: **one reader (the order book / the cards), no silent state, flags to him never blocks.**

## 2 · What the live bytes hold today (measured, not estimated)

| what | where | count |
|---|---|---|
| modules that WRITE order state columns (`purchase_order_line.supplied/short/missing/arrived_*/billed_*/other_*`, `purchase_order.status='received'`) | porders (detect_supplies · _close_complete_orders · api_arrive) · hub_panels (_act · s1075_sub_line) · record_judges (scan_repair) · purchase_app (_arrive) · order_sheet (_tie) · porders_s454 (api_arrive · _s711_dealer_undo) · order_s778 · order_rules | 8 files, 22 sites |
| of those, **events** (a person's word — reception's "Maal aaya" tap, his "never came") — these STAY as events | porders.api_arrive · porders_s454.api_arrive · hub_panels._act (owner:never_came) | 3 sites |
| of those, **derived state** (Marg / scan detection deciding "came", "billed", "received") — these are the book's job now | porders.detect_supplies + _close_complete_orders · record_judges.scan_repair · hub_panels bill-match (437/440) + s1075_sub_line · purchase_app._arrive (received) · order_sheet._tie (received) | 6 modules, ~16 sites |
| modules that still READ the raw state columns (not the book) | **stock_figure (43 reads — the stock of record's tapped arrivals)** · order_track (18) · hub_panels (20) · porders (22) · aaj_seed (7) · order_judge (7) · order_rules (7) · med_names (4) · stock_record (3) · order_d1053_msg (2) · order_today (1) | 11 files |
| `order_carry` writers (`carry_pass` off; setting order.carry_on_card = 0 since S820) | darpan_book · order_d1053 · order_flow · order_s778 · order_sheet · order_track · porders_s454 | 7 files |
| day-windows live (H5) | order.deliver_days 2 · on_order_days 4 · in_transit_days 14 · old_done_days 7 · old_show_days 60 · arrival.bill_grace_days 3 · expiry.arrived_days 7 · sheet_max_age_days 7 · s1033.hold_days 30 · book.window_fixed (Yuvika 7) · the bill look-back 30 | 11 |
| "second scan" rows (`purchase_scan_state.why = 'dup'`) | 44 · 46 · 78 · 122 · 150 · 167 · 183 · 262 (the sequence named five; three more since) | 8 |
| `came_unordered` events (H10: extra units beyond an order, not unordered goods) | order_book_event | 148 · flags 0 |
| S1033 (the Marg-sheet check, the holds, the comparison copy) | `order_sheetcheck.on()` is FALSE while the system order is held (sysorder.on = 0) | dormant |
| Darpan's per-line questions | `order_d1053.questions` pending = 0 since S1084 | neutralised |

**The one finding that sets the order of the kits:** the stock of record (`stock_figure.arrivals_open` → `shelf`) adds reception's tapped arrivals to the shelf until Marg carries them, reading `arrived_at / supplied / billed_bill_no` on the raw lines — and `porders.detect_supplies` is what writes `billed_bill_no` when Marg's bill comes. **Stop that writer before the stock record reads the book, and the shelf figure drifts.** So the readers move first, the writers stop last — exactly plan v2's rule 0.1 (root first).

## 3 · The kits, in the order they must go (each: his publish + one line; switch; undo; proven on a copy side by side)

| # | kit | what | his part |
|---|---|---|---|
| ✓ | S1163_PRINT_FROM_CARDS | the print's new rows from the cards (live 11:22) | done |
| ✓ | S1164_STOP_LIFTED_BY_SHEET | a stop lifted by Darpan's newer Marg order, told to him (live 11:41) | done |
| 3 | **K4c-a · Shavez's track page and the old-order lists on the book** (F-2051) | `/finance/porders/s454/track` (order_track_page) and the red "Purane order" box (order_s778.red_lines ← order_track.old_of) read `order_book.lines` for state and reason; the words unchanged | none |
| 4 | **K4c-b · the stock of record's waiting deliveries from the book** (the K4b-1 item not yet done) | `stock_figure.arrivals_open` / `stock_watch._arrivals` take the book's `came` lines whose goods are not yet in Marg (tap or scan, came_packs × pack size) — behind `book.pages` 'stock'; **proof = the shelf figure of EVERY item identical before/after on the copy** (the stock of record is single; S933) | none |
| 5 | **K4c-c · the remaining raw readers to the book**: hub_panels' arrived panels (the rest of them), porders' lower lists, aaj_seed's order duties (the parent's — PLANNED line; DUTY_MAP already reads the rows S1161/S1162 write), order_judge, order_d1053_msg, order_today's line, med_names' "last bought" (a purchase fact — stays on purchase_line) | none |
| 6 | **K4c-d · the derived writers stop** — `detect_supplies`, `_close_complete_orders`, `scan_repair`'s writes, hub_panels' bill-match writes, `_arrive`'s and `_tie`'s 'received'; the tap/never-came EVENT writes stay; `carry_pass` off `order_carry` (already 0, the code goes); behind `book.writers_off`; gate: data_doctor ORDER_AGREE 0 and FALSE_CARRY 0 for 7 nights after kit 5 | none |
| 7 | **K4c-e · the general "Maal aaya?" tap goes** — reception's strip cards (`/s454/maal`, `/s454/late`'s "Maal aaya"/"Baaki maal aaya") lose the tap; the one explicit button stays on her order screen ("माल आया — bill साथ नहीं आया", S1132); the scan is the arrival (rule 7) | **his yes on the screen** (a one-line mock-up: the strip card without its button) |
| 8 | **K4c-f · the "second scan" rule inside the pass** (F-1987, F-1988, A-D220): a dup only on an EXACT match (dealer + full number + total); same number + different total = a corrected re-issue → the new paper takes the bill, the old becomes its second scan; a PROBABLE match never asks staff; the 8 old 'dup' rows re-read once against their papers (data step, each named in the install's [5/6]) | none |
| 9 | **K4c-g · the windows and the words** — the eleven windows → three (the dealer's lead on its rule row · the pending/drop window lead+3 ≤ 7 · the bill look-back 30): `on_order_days`, `in_transit_days`, `old_done_days`, `old_show_days` retired with their last readers (kits 3–6); `deliver_days` stays as WHEN an order is late (S1160's decision); `bill_grace_days` and `expiry.arrived_days` are not order windows (Marg-entry grace, the expiry page) and stay; `sheet_max_age_days` and `s1033.hold_days` go with S1033 (kit 10). H10: the event `came_unordered` renamed `came_extra` (order_book + its two readers data_doctor, owner_book) | none |
| 10 | **K4c-h · S1033, the comparison copy, the two-road switch and Darpan's per-line questions retired** — all dormant or neutralised today; retired as code in **step 5's clean rewrite** of order_sheet / order_d1053 / order_today (rule 0.2: no add-on on a file step 5 rewrites), or with K4d when the system order restarts — whichever comes first | none |

Kits 3–6 are one build each, proven with the stock figure side by side (`PYTHONHASHSEED=0`, every item, every day of the copy's range). Kit 7 changes a staff screen — his look first. Kits 8–9 are small. Nothing of kit 10 is built before step 5 / K4d.

## 4 · Decisions (the assistant's, per his 03-Sep rule)

1. **Events stay in their columns; only derived state stops.** The book already reads the tap/never-came columns as events (`ev_orders`); moving them to an event table is step 5's work, not K4c's.
2. **The readers move before the writers stop** (§2's finding). The order of §3 is the order; kit 6 waits for a week of ORDER_AGREE 0 after kit 5.
3. **A stop is lifted by Darpan's newer Marg order, never an 'asked' row** (built, S1164). The Out of stock page's buttons are unchanged.
4. **The print follows the cards, not Marg's raw group** (built, S1163). Every paper and screen says the same number.

## 5 · What waits on him

- His **yes** to kit 7's screen (the strip card without the general tap) — a one-line mock-up comes before that kit.
- His **OK** on this plan — then kits 3–6 are built in a fresh session (Opus; the stock-figure side-by-side is long), one at a time.

*S646_SJ7_PLAN · Sanjeevni · Fable 5.1 · 07-Dec-2026 · v1 for his OK.*
