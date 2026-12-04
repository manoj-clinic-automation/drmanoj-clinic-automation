# S611 · REVIEW OF `S610_STEP4_PLAN` (step 4 of plan v2 — one order book) — Sanjeevni, Fable 5.1, 04-Dec-2026 09:xx IST

**His word (08:36 04-Dec):** "i want fable to review this step 4 final plan before it's build." **Inputs:** `S610_STEP4_PLAN.md` (a8cf1ebc) · `S610_STEP4_ANALYSIS.md` (4c054daf) · `S607_CONSOLIDATION_PLAN_v2` §0, §4 · the 04-Dec 03:20 code bundle and database copy, read in the device VM (counts only; no patient data left it; nothing of the live estate written; nothing built). The scan app's `assets.db` is not in the copy — I-8 stays *to confirm on the server* in K4a.

**Verdict:** the plan's ten rules stand. Six points change the build before Opus starts — one of them architectural (§B). The rest is confirmed by the data. The corrected plan is `S611_STEP4_PLAN_v2.md`; FINAL on his OK.

---

## A · The six review points, each against the data

### (a) Rule 3's 7 days against the dealers' real delivery days — HOLDS; one dealer named
- 290 order lines since 12-Oct carry an arrival or bill date. **Median 0 days from order to arrival; 90 % within 3 days; 12 lines (4 %) past 3 days; 9 (3 %) past 7.**
- By dealer (n ≥ 10): Kedar median 1 (3 of 69 past 7) · Shivaaz 1 (1 of 54) · Gunina 0 (0 of 37) · A.A. 1 (0) · Mannat 0 (0) · Janta 0 (0) · L.K. 1 (2 of 11) · Shraddha 1 (0) · **Yuvika 0 but 3 of 22 past 7 (8, 8, 19 days — braces, lead 2).**
- Kedar's rule row still says *"delivers Thursdays"* (D626, 24-Oct). The data says same or next day (66 of 69 within 3). Thursday is the **no-ordering** day for every dealer (`order.blocked_days SUN,THU`; `order_kc` blocks THU for all) — not Kedar's delivery day. The note is stale; the window must not be built on it.
- The next order to the same dealer comes **within 7 days for the big three** (order-day gaps median 4) and **not** for weekly/fortnightly dealers (L.K. median 10, A.A. 7, Yuvika 7). So rule 3's "ride the next order" section will appear mostly for Kedar / Shivaaz / Gunina; for the others the line will usually drop at 7 and the need is re-read from stock — which is what rule 3 intends.
- **13 lines arrived after a newer order to the same dealer; 7 of them were on the newer order** (C2CALZ waited 30 days through six Kedar orders). Rule 4 closes such a line "ordered again dd-mm"; rule 5 then counts the arrival once against the newer line. No double count, no lost arrival.
- **Correction to the plan:** the window is **the dealer's learned lead + 3, capped at 7** — today lead is 1 for every dealer but Yuvika (2); and **Yuvika's window is fixed at 7** through its own rule row. A line that comes after its drop is still accepted by rule 5 (30-day look-back) and reads "came — after drop dd-mm".

### (b) Rule 5's flag test from the record and the pace, no new source — HALF HOLDS
- **"Takes stock well past its cover": readable.** The figure is the stock of record (`stock_of_record`, 394 rows, step 3); the pace is the per-item `rate_per_day` `order_rules.plan` already computes for every item (28-day pace); the dealer's cover cap is on its rule row (14 / 21 / 45). The test, in words: *the arriving units plus the record's figure cover more than twice the dealer's cap (or the item has sold nothing in 28 days).*
- **"Rate differs from the last bill": NO SOURCE at scan time.** The scan's reading (`claude_reading` in the scan app) carries **names and quantities only** — no rate. The rate is known only when Amir enters the bill in Marg (`stock_rate_marg` / Marg purchase lines) — and rule 5 says the flag clears itself when the bill is in Marg. The rate leg can never fire. **Correction:** the rate leg leaves rule 5. If he wants a rate watch it is a Marg-time information line (a purchase line whose rate moved against the last purchase), its own small kit after step 5 — not an order flag.
- Of the 12 "came without an order" flags since 24-Nov (10 answered "keep" by him), the same-dealer earlier order exists for ≥ 7 by name and for JAKMAC 5 / Yuvika's three by spelling only ("JAKMAC 5MG TAB", "(Unison) Knee Supp Hinged M") — matched through the one item list and `med_names` under rule 5 they would not flag. The one certain "ordered from nobody in 30 days" is XQ-10 (A.A., 01-Dec) — it then meets the cover test. So the flag count under rule 5 is 0–1 of 12 — "a week of flags all genuine" is reachable.

### (c) Rule 7's exception against the 4 orders with no scan of their own — THE TIE IS THE FAULT, NOT THE TAP
- All four (110 Drug Deal 20-Nov · 147 Janta 01-Dec · 148 Yuvika 02-Dec · 150 Bass 03-Dec) were **ordered by call and tapped "Maal aa gaya" by reception 7 to 80 minutes after the order** — the same-evening phone delivery.
- **Three of the four had their bill scanned 3 minutes after the tap** — scans 373, 382, 399 — but the scan was tied to an **older open order of the same dealer** (137 of 30-Nov · **106 of 13-Nov** · 145 of 30-Nov), so the new order's own lines read "came without an order" (flags 3, 7–9, 12 — I-4 exactly). S1058's shared-delivery rule covers same-day orders only.
- Order 110's tap came 7 minutes after ordering and XGESIC LA **never came** (missing 1) — a wrong tap, which is why the general tap goes.
- **Correction:** rule 7's one button stays (for the true no-bill delivery; 0 of these 4 needed it), but the plan must say what replaces the tie: **a scan belongs to a dealer and a day, never to one order; the book matches its lines against every open, pending or dropped line of that dealer in the look-back, oldest first, through the one item list.** F-1919 (one bill credited to one order) closes by this, not by rule 7.

### (d) What the existing flows lose when the per-line questions and `order_carry` go — ALMOST NOTHING; ONE DECISION TO KEEP
- Darpan's per-line questions (`order_d1053_q`, 18: carry 10, late 8): **all 18 unanswered** (`said` empty); the 21 "later" marks are deferrals of the same lines. Nothing is lost by retiring them.
- `order_carry` (73 rows: marg_short 43, tapped_missing 30; 9 open, FALSE_CARRY 9): read by `order_flow`, `order_s778` (reception's "order again" cards), `order_sheet`, `order_d1053`, `porders_s454`, `data_doctor` **and `expiry_watch`** (its "waiting" line — a reader the plan's twelve do not name). `order.carry_on_card` is already 0 and `order.engine_carry` 0: carries are already off reception's card and out of the engine. Retiring `carry_pass` loses nothing visible once the book feeds those pages.
- The dealer's "ab nahi milta" (`order_s778_na`, 15 lines, 6 of them his own "stop") — rule 3 keeps it as the one out-of-stock tap. ✔
- **The owner's "move to another dealer"** (`order_s778_wd`, 4 outcomes "moved": PRETOL 8 → Kedar, JAKMAC 5 → Gunina, GEN D3 NANO → Jubilee, OSTOVAXL DM → Shivaaz; 3 by him, 1 by Darpan) is a real decision rule 3 has no home for. **Correction:** an out-of-stock line names the other dealer that last supplied the medicine (purchase history / `med_names`), and the next order picks that dealer by itself; where no other dealer is known the line is on his page for information, as rule 5's flags are. No question to anyone.

### (e) Whether K4a–K4d each install and undo alone — ONLY K4a AND K4d DO; THE ORDER IS FORCED
- **K4a** (shadow book + nightly counts): installs alone; undo = the file and the cron line. ✔
- **K4b** (pages on the book): needs K4a. It touches ~10 files, two of them shared (the duties' `DUTY_MAP` / `aaj_seed` — the parent's, REWRITE fit F-1024; his console through a Sanjeevni function). **Correction:** K4b splits — **K4b-1** Sanjeevni's own screens (his Purchase orders, Darpan's tab, reception's card, the Hub panel, the item page, the order list's "on the way", the WhatsApp text) · **K4b-2** the shared readers (duties, console) under PLANNED lines. Each page switches by one setting (`book.pages`), so a page can go back alone.
- **K4c** (questions, carries, the general tap, the flag): needs K4b — `order_s778` reads `order_carry` for reception's cards until K4b-1 moves it. Undo by setting (`order.engine_carry` exists).
- **K4d** (restart on his word): a setting flip; but **only after K4b** has moved `order_rules._on_order_units` (#5) to the book — else the restart repeats I-1 (five finished lines held as "coming", under-ordering).
- So: K4a → K4b-1 → K4b-2 → K4c → K4d, each with its backup and undo, none skipped.

### (f) Readers the plan misses — FIVE, AND THE WRITERS
Reading the raw order columns today, beyond the plan's twelve: **`reception.bill_scan` duty** (`aaj_seed`, raw SQL) · **`stock_watch`** (his Hub's provisional arrivals / expected stock, 3 raw reads) · **`expiry_watch`** (waiting line, carries + lines) · **`supplier_msg`** (will carry the pending section — must read the book, not the sheet) · **`order_sheet_pdf` / `order_today`** (Darpan's print sheet's "on the way" — F-1963's third reader). `med_names` reads lines for dealer spellings only — knowledge, not state; stays.

---

## B · The architectural finding: one reader over SIX writers is not one book
`purchase_order_line`'s state columns (`supplied · short · missing · arrived_* · billed_* · other_*`) and `purchase_order.status` are **written by six modules**: `porders` (7 writes, Marg bills), `hub_panels` (6, his arrival taps), **`record_judges` (5, Marg bills again — a second Marg writer)**, `purchase_app` (3), `order_sheet` (1), `porders_s454` (1). I-1 (ten orders still `sent`, five finished lines "coming") is the direct result: no writer owns the state, so none moves it. A book that only *reads* these columns inherits the contradiction and adds a thirteenth opinion.

**Correction (rule 1 sharpened):** the book is **events in, state out**. The events are the order (lines as placed), the taps (rule 7's one button, out of stock, Darpan's OK), the scans' read lines, the Marg purchase lines, the newer orders. The book derives each line's state and reason from them — and **no module writes a state column any more**: K4c retires those writes (the columns stay for history; the book's own table `order_book_line` is the state; `ORDER_AGREE` compares every page to it). The two Marg writers become one event reader. This is the only way "nothing else computes it" is true.

## C · Two things the plan leaves unsaid, now said
1. **The book and the stock record lean on each other:** the record's "waiting deliveries" = the book's on-the-way lines; the book's cover test (rule 5) reads the record's figure **without** waiting units. Order of build: the book first (K4a), the record reads it in K4b-1 (its `waiting_json` from the book, not from `stock_figure`'s own tie).
2. **A pending line counts as on the way** for the system order's quantity until it drops (that is what "never added again to the new quantities" means). On Darpan's tab, adding a medicine that is already in the dealer's pending section **changes that line's quantity** — it never makes a second line, so the dealer's message never carries it twice.

## D · Confirmed as written (no change)
Rules 2 (five states; "not needed now" D1214 and "ordered again" are reasons under dropped; "came — after drop" a reason under came) · 6 · 8 (his 08:24 clarity; the 13:00 reminder as now; reception's one send) · 9 (his 08:31: no message text on the card; "List dekho" fold for a call dealer) · 10 (three windows) · K4a's first step (I-8 on the server) · "closed when" · step 5 untouched · his look before K4b (one board: Darpan's tab, reception's card, his page, the vendor message with the "ordered on dd-mm" section).

## E · Numbers for the records
Lines since 12-Oct 323, dated 290 · past 7 days 9 · arrived after a newer same-dealer order 13 (7 re-ordered) · per-line questions 18, answered 0 · later marks 21 · carries 73 (open 9) · out-of-stock words 15 · dealer moves 4 · bill flags 12 (kept 10, open 1, cleared 1) · state-column writers 6 · raw readers outside the twelve 5.

*S611_STEP4_REVIEW · Sanjeevni · Fable 5.1 · 04-Dec-2026 · counts from the 04-Dec 03:20 copy in the device VM · nothing built.*
