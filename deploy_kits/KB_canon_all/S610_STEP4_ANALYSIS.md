# S610 · STEP 4 OF PLAN v2 — THE ORDERING SYSTEM: full review, every issue found, and the rules proposed (Sanjeevni, Opus 5.5, 04-Dec-2026 08:xx IST)

**Governs:** `S607_CONSOLIDATION_PLAN_v2` step 4 (one order reader). **His words (04-Dec):** 06:34 — old orders and their undelivered items persist; old undelivered orders could be dropped; an item arriving on an old order after a new order to the same dealer (not re-ordered) gets flagged; too much staff confirmation before the order can be finalised — the system already knows most of it from the scans; minimise it. 06:39 "we refine and finalise the ordering when we are at step 4". 07:55 "Step 4 proceed with the ordering points. Do a thorough analysis and review of the ordering system now to find all issues."
**Inputs:** the 04-Dec 03:20 database copy and code bundle, a spine built in the device VM from the PC's MargArchive (476 readings). Counts only; nothing of the live estate written; nothing built. **Not available in the VM:** the scan app's `assets.db` — anything that depends on a scan's read lines is marked *to confirm on the server*.

---

## 1 · What the ordering system is today

**Size.** 40 files carry ordering, about 40,000 lines. The biggest: `purchase_app.py` 10,259 (57 appended wrappers), `porders_s454.py` 4,558 (18), `order_rules.py` 4,447 (**88 wrappers; `plan()` defined four times**), `stock_watch.py` 3,014, `order_flow.py` 2,535, `order_sheet.py` 2,490, `darpan_kal.py` 2,286.

**Tables.** 45 order tables. The two that hold an order — `purchase_order` (154 orders since 26-Sep) and `purchase_order_line` (373 lines) — are **written by 6 modules each** and read by 22–24. `order_carry` (the "still to come" lines) is written by 6 modules.

**Who decides what state an order line is in — twelve places, not one:**

| # | where | what it decides | reads |
|---|---|---|---|
| 1 | `order_track.light_all` | the five steps (sent · arrived · billed · in Marg · short) | raw columns + taps + scans |
| 2 | `order_judge.judge` (S1057) | rules 1–7 over #1 (came on another bill, not needed now…) | #1 |
| 3 | `order_flow.groups` | late · way · arrived · gap · done (his pages, reception strip, Darpan's tab, the duties, the console) | #1 + #2 + carries + out-of-stock + marks |
| 4 | `order_track.carry_pass` | writes `order_carry` (lines to order again) | **#1 raw, not #3** — F-1949 |
| 5 | `order_rules._on_order_units` | "on the way" subtracted by the system order | **raw `purchase_order_line` columns, its own windows** |
| 6 | `order_d1053_msg.judge_bill` | a bill line "came without an order" | its own 30-day window + name match |
| 7 | `order_s778` | reception's cards (out of stock, order again) | raw |
| 8 | `order_sheetcheck` | Darpan's Marg sheet vs the record | the day's orders, raw |
| 9 | `porders.detect_supplies` | writes `supplied / short / missing` from Marg bills | Marg purchase lines |
| 10 | `order_d1053.questions` / `order_road` | Darpan's late / carry questions, the day's road | #3 since S1084 |
| 11 | `order_kc` | the K-C shadow quantities | its own |
| 12 | `hub_panels` + `stock_figure` arrivals | his Hub arrival panel; the stock record's "waiting" | taps + scans, its own Marg figure |

**Eleven different day-windows** decide "old": `deliver_days 2`, `on_order_days 4`, `old_done_days 7`, `judge_other_days 7`, `in_transit_days 14`, `review_max_days 30` (+7), the bill check's own 30, `old_show_days 60`, `dead_after_days 60`, `never_days 60`, `track_since 12-Oct`. No two pages need agree on whether a line is still coming.

---

## 2 · What the data shows (04-Dec copy, 07:00 IST)

**The flow (`groups`)** reads: late 1 · on the way 2 · arrived 18 · gap 0 · done 111. Open lines 17; two are 45 days old (YUVIKA order of 20-Oct, ANKLE BINDER BAMBOO M and RIB BELT UNIVERSAL: tapped arrived, never tied to a Marg bill — they never leave "arrived").

**I-1 · Two readers disagree on what is still coming (his "old orders persist").** The system order's "on the way" counts **17 items**; the flow's open lines are 16 — and **5 of the order list's 17 the flow already reads as finished**: MAGMAG (order 109, 20-Nov) · GEN D3 NANO (114, 20-Nov — 10 of 80 came) · ROSIKA FORTE 600 (134) · KNEE SUPPORT XL HINGED (144) · DYNAPAR QPS PLUS (145). Their raw columns were never moved (`supplied` empty, `status` still `sent` — **10 orders, five of them from 20-Nov, are still `sent`** in the order table). When the system order is switched back on, it would hold back these five as "coming" — under-ordering.

**I-2 · Lines closed with no reason shown.** 8 lines read "settled" with an empty reason (the five above among them), 8 more read only "removed". He cannot tell from his page why a medicine stopped being chased.

**I-3 · Arrived lines never close.** "Arrived, Marg will confirm" has no time limit. A delivery tapped "Maal aa gaya" whose Marg bill the tracker cannot tie (a name or rate difference) stays open for ever (YUVIKA 45 days). It is really Amir's Marg-entry job, not an order still open.

**I-4 · Bills flagged "came without an order" that were ordered (his point exactly).** 12 bill lines flagged since 24-Nov; **he answered 10 "keep" himself.** At least 7 of the 12 were on the dealer's earlier order: UPRISE (order 130, the day before — the bill reads "UPRISE D3 6L INJ", the order "UPRISE 6L INJ"), ZYLORIC 100 (order 139 named "ZYLORIC"), VOLITRA APS SPRAY (order 137 of 30-Nov, delivered 01-Dec), DOLONEX (dose words), JAKMAC 5 ×2 (three earlier orders), DYNAPAR QPS PLUS. Causes: the bill's printed name is matched to the order by its own word matcher (not the one item list), and "an older order of the same dealer" only counts inside a fixed 30-day window and only if not superseded.

**I-5 · Carries from the raw tracker (F-1949).** The nightly check reads FALSE_CARRY 9: `order_carry` lines the flow does not read as short. 9 carries still OPEN, 41 dropped with 8 different reasons.

**I-6 · Three order lists on an order day (F-1963).** Darpan's Marg sheet (the D1053 road, live), the system order (held since 03-Dec), the K-C shadow — plus the sheet check comparing them. Each reads stock and "on the way" its own way (#5, #8, #11).

**I-7 · Staff and owner taps the data already answers (last 2 weeks).**
- Darpan: 21 per-line answers on late / carried lines ("later · add · not available"); **73 quantity edits on one day (02-Dec)** and 10 removals on the system order; 10 drops of a dealer.
- Reception: "Maal aa gaya" on 60 lines — every delivery is also scanned, so the tap repeats the scan.
- Him: 10 bill-line "keep" answers (I-4), 6 out-of-stock "stop" answers, 10 "pakka" edits, the final OKs.

**I-8 · Double count suspected — *to confirm on the server*.** 8 items (JAKMAC 5, DFO MR, Q2-7, OLMETIME H 20, BRUTAFLAM, CCM, DFO 4X GEL, VOLITRA) are in the stock record as "purchased, Marg entry pending" (their scanned bill) **and** in the order list's "on the way". S1040 was built to drop a line once its scan is read; the VM has no scan readings, so whether it does on the server is checked in K4a's first step, before anything is built on it.

**I-9 · The order list's and the Hub's stock are their own (step 3's K3c, moved here).** `order_rules` / `stock_figure.marg` and `hub_panels → order_flow._marg_stock` read Marg on their own, not the stock record.

---

## 3 · The rules proposed for step 4 (his to OK — these are what his staff and he will see)

1. **One order book.** Every page — his Purchase orders, Darpan's tab, reception's strip, the console, the duties, the item page's "on the way", the system order's "on the way" — reads an order line's state from **one reader**. Nothing else computes it.
2. **A line is one of five things:** on the way · came · short (still to come) · dropped · out of stock. Every closed line says **why**, in words.
3. **Undelivered lines drop by themselves** after the dealer's usual delivery time + 3 days, **7 days at most**: "not supplied — dropped dd-mm". The next order works out the need again from stock. No staff question.
4. **A newer order to the same dealer replaces that dealer's older open lines.** Ordered again → the old line closes "ordered again dd-mm"; not on the new order → "dropped — not on the new order".
5. **Whatever a scanned bill shows arriving is accepted and counted** — against an open, dropped or replaced line of that dealer (last 30 days), matched through the one item list. **No flag.** A flag only when the medicine was ordered from nobody in 30 days **and** (it takes stock well past its cover, or the rate differs from the last bill).
6. **Arrived = the order is done.** Getting it into Marg is Amir's bill-entry job, shown on his list (and on the stock record as "purchased, Marg entry pending") — never an order still open.
7. **The scan is the arrival.** Reception's "Maal aa gaya" tap is kept only for a delivery with no bill scanned by the next day.
8. **Darpan's OK is the only confirmation before an order goes.** No per-line late / carry questions (rules 3–5 settle them). Out of stock: reception or Darpan record the dealer's word once; it shows on his page for information, no answer needed.
9. **One window per idea** (the eleven become three): the dealer's delivery days · the drop limit (rule 3) · the bill look-back (30 days, rule 5).

---

## 4 · The build (Opus, after his OK on §3)

- **K4a · the order book, in shadow.** NEW `order_book.py` — rules 1–9 as one reader, read only, beside today's flow. First: confirm I-8 on the server. Nightly check gains ORDER_AGREE (each page's order figure vs the book) and FALSE_CARRY through the book. Proven on a copy: every line's state and reason; 0 lines without a reason.
- **K4b · the pages on the book.** His Purchase orders, reception's strip, Darpan's tab, the console, the duties, the system order's "on the way", the Hub arrival panel — and the order list's and the Hub's **stock from the stock record** (K3c). A mock-up first of the three screens that change (his, Darpan's tab, reception's strip).
- **K4c · the questions go.** The bill-line flag on rule 5; carries and per-line questions retired; `carry_pass` stops writing; the raw columns no longer read by any page.
- **K4d · the system order restarts — on his word** (D1240 hold), on the book and the record.
- **Closed when:** FALSE_CARRY 0 · ORDER_AGREE 0 · lines without a reason 0 · the bill flags of a week all genuine.

**Not in step 4:** the clean rewrite of `order_rules.py` / `purchase_app.py` / `porders_s454.py` (step 5 measures the five most-patched files at its start — these are the likely ones).
