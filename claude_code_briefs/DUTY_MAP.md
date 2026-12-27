# Duty map — every recurring staff duty, and the door that shows it

**01-Oct-2026 · kit S444_STAFF_SAFE · decision D648; updated 02-Oct-2026 by S446_AMIR_STAGES_BILLS (D649, D650) and by S452_AMIR_PANEL_FIXES (F-686, F-687; the owner's rulings of 02-Oct evening); 03-Oct-2026 by S454_BILL_REGISTER part 1 (D666, D668, D669: the one-task reception screen, Darpan's order sheet); 03-Oct-2026 by part 2 (D662, D663, D665: pairing on what a scan reads well, Amir asked nothing new, the bill-scan line after purchase.scan_wait_days, manoj.returns_ok on the owner's own rule).** Built from the live box, read only: the tiles each login is shown
(`portal.py` TILES + `tile_grants.json` v30), the per-unit roles (`unit_role` in finance.db), and every pending-work table the
Sanjeevni and finance modules keep (finance.db opened read-only, 21:50 IST). The machine part is `DUTY_MAP.json` beside this
file; a duty's id from that file is shown in brackets, e.g. `[amir.count_vouchers]`.

**05-Oct-2026 · kit S482_BILL_CHAIN (D675 b):** `[shavez.bill_chain_gap]` added — the bill-number chain's gap line on Shavez's *Aaj ki reports*. `DUTY_MAP.json` is v6.

**05-Oct-2026 · kit S485_DARPAN_ORDER_TAB (D677):** `[darpan.order_review]` added — Darpan confirms the system's order list on the second tab of his own page. `DUTY_MAP.json` is v7.

**06-Oct-2026 · kit S488_DATES_AND_WAITS:** `[manoj.salt_list]` and `[manoj.item_lists]` added — the owner's own Marg lists are his duties, silent until a list is late; their limits are setting rows. No staff list changes. `DUTY_MAP.json` is v8.

**07-Oct-2026 · kit S494_AMIR_JOBS_NOTICE_FLAGS (D686):** `[amir.marg_jobs]` added — Amir's one-time Marg jobs on his Marg sudhar card under "Ek baar ke kaam", each gone when proved or tapped. No other login's list changes. `DUTY_MAP.json` is v9.

**11-Oct-2026 · kit S524_AMIR_ONE_JUDGMENT (D706, F-846):** `[amir.count_vouchers]`'s due count is the vouchers Amir can see — the orthotic batches and the batches of a released stage-C lot (a released lot's `since` is its release). No duty added, moved or removed; no other login's list changes. `DUTY_MAP.json` is v10.

**11-Oct-2026 · kit S533_AMIR_DAY_PAGE (D706, D712; F-839, F-863):** Amir's page rebuilt under the charter. `[amir.bills_answer]`, `[amir.own_correction]` and `[amir.salt_list]` carry `amir_day.DUTY_SQL` byte-equal (a bill's since-when is its first sight; answers append-only; the open wait records; one salt rule by `received_at`). `[amir.arrival_bill_entry]` is retired and never due (D712) -- his card counts the scans (`[amir.scan_files]`), the arrival with nothing scanned is the owner's line only. `[amir.marg_jobs]` counts a reopened job as due again. The step and close rows read `amir_step_log`. No other login's list changes. `DUTY_MAP.json` is v11.

**12-Oct-2026 · kit S537_VOUCHER_GUARD (the owner's word of 07:02 IST):** `[amir.count_vouchers]` honours the void -- a batch with a `stock_voucher_void` row (append-only; voucher 29 of count #1 the first) is never due; a voucher line the guard holds (it would take Marg below zero by the item's full name on Marg's newest closing) is never made or released, so it is never due either -- it is the owner's Needs-you line only ("Count #N: <item> -- ... not given to Amir"). No duty added, moved or removed; no other login's list changes. `DUTY_MAP.json` is v12.

**14-Oct-2026 · kit S543_ORDER_SHEET_MARG (D716):** No duty added, moved or removed — reception's order and arrival counts read Marg's open order. `DUTY_MAP.json` is v13.

**14-Oct-2026 · kit S556_REFUSED_TEXT_ROAD (F-893):** No duty added, moved or removed — a report the medical PC's reader stopped on is no staff duty — the owner is told. `DUTY_MAP.json` is v14.

**19-Oct-2026 · kit S593_ORDER_ENGINE_ONE_SOURCE (D743; F-739):** No duty added, moved or removed. `[reception.medicine_orders]`'s `due_sql` gains the **darpan** arm — on `order.source = darpan` the suppliers Darpan made pakka today (`order_proposal` status `darpan_ok`, distinct `supplier_norm`), the same set reception's "Order karna hai" heading counts (charter 13: the door and the owner's line read one rule; the heading now counts the medicine cards, less a card that is only S403's orthotic shortage). `DUTY_MAP.json` is v15.

**20-Oct-2026 · kit S603_AMIR_CALENDAR_SAFE (F-952, F-953, F-769, F-786, F-726 a):** `[amir.salt_tasks]` added — the open lines of his SALT KAAM sheet (rename / create / change / cleanup, and since this kit a salt the owner answered, which rides on tab 1 as "Item ka salt badliye — Dr sahab ka jawab" with the answer as the exact text to copy; the seven he ticked in October on the owner's page stay ticked). The door is step 6's "Salt aur naye item: list kholiye, Marg mein sudhaar kijiye, tick lagaiye" card; no owner line is raised (door, no raise) — the owner's salts page counts them. The sheet's open tasks had no duty row before (D648 rule 1) — closed here. No other login's list changes. `DUTY_MAP.json` is v16.

**20-Oct-2026 · kit S605_ORDER_FIXES (D749; F-959 … F-962):** Darpan's orthotic duty moves — he says yes (or no) to the orthotic list on Kal ka hisaab first, and only the lines he keeps reach reception's Order karna hai (the row under Darpan). Reception's "Sab ko WhatsApp bhejo" asks once on its own screen; the home keeps "Aaj ke order — call karo" once nothing is left to order (the same door, /finance/porders). No duty row added or removed in the JSON (Darpan's is computed — no single SELECT). `DUTY_MAP.json` is v17.

**22-Oct-2026 · kit S618_SCAN_QUALITY (the owner's word of 07:09 IST):** `[reception.rescan]` added — the owner or Shavez sends a pharmacy scan back from "Scans to redo" (blurred / cut off / not a bill); it shows on the Purchase-orders home of reception, Alisha and Shivani (not Darpan) as "Phir se scan karo" above "Bill scan karna hai", until the rescan is in (the rescan sets the old scan aside and closes the ask by itself). No owner line is raised (door, no raise) — the owner's "Scans to redo" shows every open ask. Nothing else moves. `DUTY_MAP.json` is v18.

**22-Oct-2026 · kit S619_ORDER_TRACKER (the owner's rulings of 22-Oct: late = two days, the delivery line, the automatic carry, "either to do"):** `[reception.order_arrival]` is rewritten — it was "Maal aaya? (an order with no bill scan tied)"; it is now **"Order ka maal nahi aaya — call karo"**: an order past its two days (`order.deliver_days`, Sunday not counted, at 18:00) with nothing come or medicines still awaited (a part order), on reception's Purchase-orders home (S605's "Aaj ke order — call karo" retired); "Maal aaya?" stays as the place to record an arrival not yet late. `[reception.medicine_orders]` honours a removal's reason ("Dealer ke paas nahi hai" lifts on a newer Marg sheet); a medicine that did not come rides on its dealer's next card by itself ("pichhle order se baaki"), never a card alone. `[reception.bill_scan]` carries the tie's two asking rules. **`[shavez.order_followup]` added** — Shavez follows up the late orders and the medicines that came short on the order list (/finance/porders/s454/track, the same list as the owner's, Roman Hindi). Darpan reads one line on Kal ka hisaab (no duty). No owner line raised (doors); the owner's Needs-you carries one order-list line (`order_sheet.owner_lines`). `DUTY_MAP.json` is v19.

**24-Oct-2026 · kit S638_EXPIRY_WATCH (D771 / D777 / D780, the owner's yes to the expiry mock-up, 21:47 IST; D778):** `[amir.batch_stock_export]` added — once a month Amir saves Marg's Batch Stock (whole store) as text; his Marg sudhar card shows "Mahine ki report: Batch Stock (poora store) text mein save karein" with the eight steps until the month's file is received. `[amir.expiry_writeoff]` and `[amir.batch_fix]` added — the expired batches to write off or return and the wrong-batch medicines to correct, from the nightly expiry watch; all three rows never hold his day open (his_line False). `[darpan.sell_first]` added — the batches Marg stops selling within two months (expiry.darpan_months), batch and stock, at the top of his order tab: a do-this block, nothing to tap. `[shivani.morning_reports_fallback]` added — 'Aaj ki reports' on her home (tile_grants v38); the page counts the day, not the person. Owner's lines: expiry_watch.needs_you_lines (expired / stops next month; the month's Batch Stock not received by expiry.export_due_day). `DUTY_MAP.json` is v20.

**13-Nov-2026 · kit S815_MARG_WATCH_DARPAN_REPORTS (D959, D960 — the owner's "looks right" of 11:33 IST on the mock-up):** `[darpan.mw_ask]` added — the owner's Marg watch question put on Darpan's own page, *Kal ka hisaab*, drawn first as "Doctor sahab ka sawaal": one tap of the answers offered, an optional short line, no take-back; due while a question stands on his page unanswered (`marg_watch_ask`, `staff_ref = 'darpan:card'`); unanswered two days → the owner's Needs-you (raise, 2 days). `[shavez.mw_report]` added — a sale report (Detail) the owner, or the Marg watch by itself when 3 or more items rise on one closing with no record (D929; his figure), asked for again: one card on *Aaj ki reports* with the dates; it ticks and leaves by itself when the files have come (`marg_watch_report`, open). No existing duty or `due_sql` changed (no `aaj_seed.REWRITE` piece touched, F-1024). `DUTY_MAP.json` is v24.

**30-Nov-2026 · kit S1012_DUTY_ORDERS_GONE (F-1686; the parent, S568 — map v25 → v26):** `[reception.order_arrival]` and `[shavez.order_followup]` learn S958's ONE not-needed rule (a line he stopped or that came, *Ab nahi milta* asked, Darpan's *Abhi nahi chahiye*; his *keep* brings it back) and S628's rule that a line which came on another dealer's bill is *came* and makes its order arrived; Shavez's carries leave the count the same way. On the 30-Nov copy the lines read 7 and 10 while the order page had 3 late orders — now 3 and 6, equal at 98 clock times 13-Oct → 30-Nov. The floor's own piece (`aaj_seed.REWRITE`) is untouched: a new CTE `LN` after `S` reads `main.purchase_order_line`.

**30-Nov-2026 · kit S1025_XRAY_TRUTH (D1182 K1 + K4 carry; the parent, S580 — map v26 → v27):** `[alisha.xray_photo]` counts an X-ray slip day as filed by the ONE rule every X-ray screen now asks (`xray_match.py`: a photo from 3 days before to 14 days after the X-ray day, nearest first, one photo for one day; a filed day takes a further photo only within 2 days or on the date of its other films), leaving out too a day being filed while the table is fresh — read from the table `xray_day_state`, which `xray_match.py --refresh` rewrites every 10 minutes 07:00–22:50 IST (cron tag S1025_XRAY_MATCH); while that table is older than 30 minutes the line also takes the old two-day rule, and keeps every day the table last called filed. `[alisha.check_blood]` and `[sukhveer.blood_mail]` take S1023's blood rules: a report up to 14 days after the order settles it; Check karein's line starts when the test is late (the end of the day; after 5 pm, the next day 11:00) and keeps it 30 days; Sukhveer's looks back 30 days (an order the lab missed leaves at 14). The floor's own pieces (`aaj_seed.REWRITE`) are untouched and still fit.

**01-Dec-2026 · kit S1053_DUTY_XRAY_ONLY (F-1907; the parent, S590 — map v27 → v28):** `[alisha.xray_photo]` takes an X-ray answered *Sirf X-ray — Docterz mein nahi* on Check karein (record_check `xray_only`, S1049) as answered, like *not done* — so the one answer closes the X-ray on Aaj ka kaam too, as S1051 made it close on Report baaki, the 3 pm / 6 pm nudge and Shavez's date strip. The floor's own pieces (`aaj_seed.REWRITE`) are untouched and still fit.

**02-Dec-2026 · kit S1080_DUTY_FROM_FLOW (F-1931; Sanjeevni, S602 — map v28 → v29):** `[reception.order_arrival]` and `[shavez.order_followup]` are counted from `order_flow.groups()` — the ONE reading of the purchase flow (his Purchase orders page, reception's strip, the console) — never by a second SQL of their own. `order_flow_due.py write` (every 5 minutes, 07–22 IST) writes both counts into the table `order_flow_due`; the map's SQL reads that row. Reception: the LATE orders only (the strip's call row). Shavez: the late orders + the orders with a medicine short / came less once their due day has passed (out of stock / substitute wait for the doctor's word). Orders before the staff's floor (`aaj.from`) never count. `aaj_seed.REWRITE`'s two pieces for these duties are dropped (the parent's file, PLANNED line on the board) — the table carries no rows before the floor. Found on the 02-Dec copy: reception counted 1 late order (Ravi Medical, 20-Nov, ordered again 30-Nov — done on his page, 0 late on her strip); Shavez counted 5 (that order + 4 old carries) against his page's 1.

**07-Dec-2026 · kit S1161_SCAN_DUTY_ON_BOOK (Sanjeevni, S644, SJ-6 — map v29 → v30):** `[reception.bill_scan]`'s ORDER half reads the row `reception.bill_scan_orders` of `order_flow_due` (written by `order_flow_due.py` every 5 minutes) — from the ORDER BOOK: a received order asks for its bill paper only when the book reads its goods came on reception's tap alone (no Marg bill, no scan); the map's other conditions unchanged. While the row is absent (`book.pages` without `flow`, a stale book) the old order half counts, word for word — so `aaj_seed`'s REWRITE piece (F-1024) still fits once and `aaj_seed.py` is not touched. Her screen "Bill scan karna hai" lists the same orders (`porders_s454.scan_lines`). The Marg-bill half is unchanged.

**07-Dec-2026 · kit S1162_SCAN_DUTY_FROM_SCREEN (Sanjeevni, S644 — map v30 → v31):** `[reception.bill_scan]`'s MARG-BILL half and its `since` read the row `reception.bill_scan_bills` of `order_flow_due` — her screen's own list (`porders_s454.scan_lines`, read-only, every 5 minutes), so the owner-confirmed suppliers' bills (S749, `purchase.owner_confirm_suppliers`) and the screen's other rules count exactly as she sees them. While the row is absent the old SQL counts, word for word.

**15-Dec-2026 · Sanjeevni S703, with kit S1349_ORDER_RECEPTION_CARD (map v31 → v32; the parent's S706 ask 3):** the `duty` TEXT of `[amir.batch_fix]` and `[darpan.sell_first]` reworded in plain English for his console's Waiting on staff (no S/D numbers, no setting names). No `due_sql`, id, person, door or owner_line changed.

**How to read a row.**
*Due when* = the table and the condition that say the work is waiting. *Door* = the tile on that person's own portal home, and
the page it opens, where the waiting work is shown. *Owner's line* = what reaches the owner if it is missed:
**Needs-you (module)** = already raised by code on the Sanjeevni approvals Needs-you list (or, for the clinic, the clinic owner's
list `clinic_money.owner_queue` on /finance/clinic/money); **JSON** = the duty's owner line is written in `DUTY_MAP.json`, and
the duty-map check (run on every read of Needs-you, read-only) raises it **when the duty has no door** (an orphan) — a duty WITH
a door raises it only once it is marked `"raise": true` in the JSON (none is yet: the owner's call); **none** = nothing reaches
the owner today. A report card the owner has to go and open (the Amir-day card, the hub's Marg card,
the records line) is not counted as reaching him — F-671 showed a line on such a card can sit for twelve days.

**Whose module.** *Sanjeevni* = the pharmacy modules (amir_day, amir_salts, reports_tile, export_watch, darpan_kal, darpan_app,
returns_desk, stock_app, stockmatch, stock_watch, claim_queue, porders, order_rules, purchase_app, supplier_msg, sale_check,
item_alias, sanjeevni_approvals). *Parent's* = the clinic side (clinic_money, clinic_register, slip_log, slip_adjust, records,
petty_book, packs, staff_register, the asset app, portal.py, tile_grants.json).

---

## Amir (login `amir`) — part-time purchase clerk, medical viewer

Home: **Amir ka kaam** (/finance/amir), **Aaj ki reports** (/finance/reports/aaj), Meri attendance.
Parked for him (masked): Forms & Downloads, Scan Purchase, Staff Register, Attendance. His stock board
/finance/stock/page/amir has **no tile**.

| Duty | Due when (system state) | Door on his home (tile → page) | Owner's line if missed |
|---|---|---|---|
| Punch in on arrival (step 1) | no step-1 `amir_step_log` row on a visit day (S533: the row says which button -- punched / no_punch); punch in /root/punches.csv | Amir ka kaam → /finance/amir/step/1 | none (owner's Amir-day card only) |
| Key every purchase and purchase-return bill in Marg exactly as printed (step 2) | no step-2 `amir_step_log` row on a visit day | Amir ka kaam → step 2 | none (Amir-day card: "bills not confirmed entered") |
| Export the purchase pair, 1st to today (step ids 3/4 — shown as positions 4 and 5 on his banner since S587, after Marg sudhar) `[amir.purchase_exports]` | `purchase_export` ITEMWISE + BILLWISE of the day; `export_watch.verdict='red'` on a punched day | Amir ka kaam → step 3 (position 4) "Do report nikaaliye" (and Aaj ki reports, on his days); S587: while a bill is entered after the export, the gate line "Purchase report dobara nikaalni hai — bill entry export ke baad hui hai" and a red band on the later positions | export_watch push to the owner's phone + red line on the Marg Purchases hub (coded) |
| Answer every purchase bill (Theek hai / what was wrong) `[amir.bills_answer]` | `purchase_bill` (bill-wise, from 01-Sep, in a live export) with no `amir_bill_answer` row (by `bill_id`, else the triple); since = the bill's first sight, `purchase_bill.first_seen_day` (S533) | Amir ka kaam → step 5 "Har bill par ek tap" | JSON: "Amir's purchase bills unanswered: N" |
| His own Marg correction, until Marg's next export shows the paper's amount `[amir.own_correction]` (S444) | an open `amir_self_wait` record (`cleared_at IS NULL`) -- S533: the wait records, not a reason column; a system 'ok' row beside his clears it when a later export shows the paper's amount (or a changed amount with no scan), or the bill leaves the live export | Amir ka kaam → step 5 "Marg ki agli export ka intezaar" | Needs-you, amir_day (b) |
| Salt / name work for the day's items (step 6 tick) | `purchase_salt_task.done=0`; a step-6 `amir_step_log` row -- S533: step 6 holds the day only while his card holds a line of his Marg work; the salts sheet's door shows only while it has rows | Amir ka kaam → step 6 → /finance/amir/salts | none |
| Export the SALT WISE ITEM LIST (text or Excel) after salt ticks `[amir.salt_list]` | ticks in `purchase_salt_task` newer than the newest VERIFIED `mi_file` SALT_WISE_ITEM_LIST by `received_at` (S533, F-839: one rule, rule B) | Amir ka kaam → step 6 and the close: "Ek export aur: SALT WISE ITEM LIST" ("Text ya Excel, dono chalte hain") | Needs-you, amir_day (a) -- counted in Amir's visits (`amir.salt_owed_days`, S533; the map's {days} is coded and never prints) |
| Enter the stock count's Marg vouchers BY STAGE `[amir.count_vouchers]` — **door added S444, staged S446 (D649)**: A the orthotic vouchers (7) → verified on the next closing-stock export → B the renames → verified → C the medicine vouchers, **12 a visit, more on request (S452: "Aur voucher kholiye" under the lot)** | `stock_voucher_line` batches, not voided (S537: no `stock_voucher_void` row), with no non-empty newest `stock_voucher_entered` row -- the orthotic batches and the released lots only (S524, F-846; a released lot's `since` is its release); the stage from `stock_stage_event` + the stage proof (S524: read from the spine, one key one judgment) | Amir ka kaam → the "Marg sudhar" card on every step ("Orthotic voucher baaki: N", "Ab closing stock export kijiye", the wrong items named, "Dawa voucher: aaj ke 12 (baaki N)") → his board /finance/stock/page/amir?count=1, which lists only the stage's vouchers, numbered 1..N | Needs-you, amir_day (d), named by stage; "Count #1: Stage …" (one info line) |
| Rename the orthotic items in Marg | `marg_item_rename` planned / amber (22 planned) | Stage B of the same card: "Naam badlo: N naam" — shown only once Stage A is verified (S446; it no longer waits on the medicine vouchers) | Needs-you once: "Orthotics verified and renamed — live orthotic ordering can start" |
| Pick a Sunday for the full stock count `[amir.full_count_sunday]` | `stock_count_plan.status='open'` | **door added S446**: his card, every step — "Poori ginti ka Sunday chuniye — kholiye" → board, section 4 | Needs-you, stock_watch: "Full count is due … Amir picks a Sunday on his board" |
| ~~Key the bill for goods tapped as arrived `[amir.arrival_bill_entry]`~~ **RETIRED S533 (D712)** | never due (`SELECT 0`): the arrival tap is reception's record, not Amir's | his card now counts the SCANS instead: "Scan hua bill Marg mein baaki: N — kholiye" → step 2 `#scans` (`[amir.scan_files]`) | the owner only, coded in amir_day.needs_you_lines: "Goods tapped as arrived on dd-mm from <vendor>: no bill scanned, nothing in Marg (N days)" once `arrival.bill_grace_days` pass with no scan from that supplier |
| Put a selling rate in Marg for each orthotic short line the close-by-rule run could not price `[amir.rate_entry]` (S452) | the newest `stock_writeoff_run` of kind `ortho_close`: its `ortho_loss` lines with no `mrp_p`, less every item that now has a rate — Marg's own item export (the spine: the newest S.RATE or MRP above 0, mirrored into `stock_rate_marg` whenever the list is read) or the server's `stock_rate` — 2 on 02-Oct (FINGER COT SPILNT REMEDE, SOFT COLLAR BODY AID S: S.RATE and MRP 0.0 in Marg) | **door added S452**: his card, every step — "N item ka rate Marg mein daalna hai — kholiye" → board, section 3 (b) Rate daalo | JSON: "Orthotic selling rates not in Marg" (raised only if the door is ever removed — it has a door) |
| Fix lines from the stock traces | `stock_trace` with a fix, `status<>'fixed'` (28 open, all first-count and none carrying a fix today, so nothing shows) | **door added S446**: his card — "Stock trace ke sudhar: N — kholiye" → board, section 4 | Needs-you, stock_watch (trace notices, 7 days) |
| Look at each month's pack ("dekh liya") | `packs.amir_pack(month)`: ready (both Sanjeevni statements on the shelf) and no `pack_tick` amir_seen — every month of the last three, oldest first (S446, F-673: August now) | Amir ka kaam — inside the card, every step ("Mahine ka pack — August 2026", the two statements, "Dekh liya"; S452: the paid NEFT sheet only once that month's NEFT is confirmed, as a PDF) | none |
| Enter the month's supplier payments in Marg once the NEFT is done (S452) | no server state (Marg's own payment entry); the NEFT is confirmed when the bank's SMS is read (`purchase_neft_event.source='sms'`) or a statement line confirms it (`bank_line_id`), or the owner enters it (`source='owner'`) | Amir ka kaam — every step, the NEFT block: one line ("NEFT August 2026 — payment 24-09 ko ho gaya (Doctor sahab ne darj kiya)" / "… bank ka kaam ho gaya, dd-mm") and "Paid NEFT sheet (PDF)"; nothing before it is confirmed | none (no due state: not in the JSON) |
| Upload each scanned medicine bill in Marg's digital entry (S446, D650) | captured pharmacy scans (assets.db) with no `purchase_scan_link` **and, since S452 (F-686), no likely Marg bill and a known supplier** (S440's "Marg ka intezaar", `purchase_scan_state`) — another database, so no JSON line | Amir ka kaam → step 2 "Marg mein daalne ke bill (N)": Download each (`<stamp>_<SUPPLIER>[_<billno>]_<dd-mm-yyyy>.pdf`), "Aaj ke sab" as one zip; a bill leaves by itself when his export links it; a grey line counts the scans held for reception ("N scan reception ke paas hain — abhi Marg mein nahi daalne"; S533: the card id is `scans`, and in the live mode `paper` the card is "Scan ho chuke bill (N)" -- the same list the card's "Scan hua bill Marg mein baaki: N" counts) | none (the owner's monthly Sarvam-against-Marg line counts what was linked) |
| One-time Marg jobs the owner sets for him `[amir.marg_jobs]` (S494, D686): an item's category in Marg, a vendor's bill to scan for its bank details, a payment entry | `amir_job` rows shown (`show_from`), not done, and not said since the newest reopen (S533: a reopen stamps `reopened_at`, what he said is kept) -- the category rows are shown only with his rename list (stage B / C); Marg's next category list proves or reopens them; a vendor's row closes itself when its bank details are on record or a scan is linked to one of its Marg bills | Amir ka kaam → his Marg sudhar card, every step (step 6 the door): "Ek baar ke kaam" -- each job in the owner's words, with its button (Kar diya / Scan ho gaya / Bill nahi mila) | Needs-you, amir_day (S494, coded): bank details to type, a bill not found, an item the category list does not carry, and "Amir's one-time Marg jobs not done: N" after `amir.job_wait_days` (10) |
| **S638 (D771):** once a month, save Marg's Batch Stock (WHOLE store) as text `[amir.batch_stock_export]` | the newest good run did not use a whole-shop Batch Stock of this month, and none reached the door after it (a filtered print brings the card back) | Amir ka kaam → his Marg sudhar card "Mahine ki report: Batch Stock (poora store) text mein save karein" (the eight steps) | Needs-you after expiry.export_due_day (7): "<Month>'s Batch Stock not received yet" |
| **S638:** write off in Marg (Breakage / Expiry) or return the expired batches `[amir.expiry_writeoff]` | `stock_expiry_line` section expired, units > 0, of the newest good run | his card "Marg mein expiry write-off ya stockist ko return karein:" with each batch | the owner's Needs-you "Expiry watch: N expired batches …" (his page) |
| **S638:** correct the wrong-batch medicines in Marg `[amir.batch_fix]` | `stock_expiry_line` section wrong, part batch | his card, folded: "Marg mein in N dawaon ka batch theek karein" | none (the owner's page, section 4) |
| Close the day (step 7) | the day's newest step-7 `amir_step_log` row is not a 'close' (S533: a reopen is its own row; nothing is erased) | Amir ka kaam → step 7 | none (Amir-day card) |

## Darpan (login `darpan`) — pharmacy counter, medical maker

Home: **Kal ka hisaab**, **Daily Sale**, **Vaapsi Desk**, **Stock milaan**, **Purchase orders**, Forms & Downloads, Meri
attendance, Scan Purchase. (Kal ka hisaab also links to his old card /finance/darpan, "din ka card".)

| Duty | Due when (system state) | Door on his home (tile → page) | Owner's line if missed |
|---|---|---|---|
| Each morning: yesterday's cash handed over, and to whom `[darpan.cash_handover]` | a counter `day_entry` since `darpan_kal.log_from`, not covered (`cash_handover_cover`), not approved after the anchor, with no `darpan_kal_day.handed_p` | Kal ka hisaab → /finance/darpan/kal "किसको दिया?" (page drawn by script) | JSON: "Darpan's cash handover not typed for N days" |
| Give a reason when the cash is short | `darpan_kal_day.state='open'` with a difference | Kal ka hisaab "वजह चुनिए" | Needs-you, darpan_kal: "Darpan: N items where his word and the data differ" |
| Answer yesterday's flagged returns | flagged returns of the day (finance_returns_audit) with no `darpan_kal_return_answer` | Kal ka hisaab "कल की वापसी" | Needs-you, darpan_kal (contradictions / 'other' only) |
| Chase the supplier for Amir's bill claims `[darpan.amir_claims]` | `amir_claim.state<>'settled'` (claim #1 settled by the owner's ruling at S444; none open on 02-Oct) | **door added S446**: Kal ka hisaab → "Amir ke claim — N": supplier, bill, amount, raised when; two taps, nothing to type ("Supplier se baat ho gayi" → contacted, "Credit / maal mil gaya" → settled) | Needs-you, amir_day (c) (S444, after 7 days) |
| Spot mornings (Mon/Wed/Sat): count 'Aaj ki ginti' `[darpan.spot_count]` | `stock_spot_roster.answered_at IS NULL` | Stock milaan → /finance/stockmatch "Aaj ki ginti" | Needs-you, stock_watch: "Spot counts: Darpan left the morning list unanswered on N of the last 7 days" |
| Yes / no to Amir's full-count Sunday `[darpan.count_sunday_yes]` | `stock_count_plan.status='picked'` | Stock milaan "Poori ginti" | Needs-you, stock_watch ("Darpan's yes pending") |
| Answer each pursued count shortage, "Bina bill?" `[darpan.count_claims]` | `claim_line.state='open'` | Stock milaan "Bina bill" (also /finance/darpan) | JSON |
| Recount an item the owner asks for ("Phir se gino") | `stock_recount_ask` (0 asks) | Stock milaan | none |
| ~~Vaapsi Desk "jaankari": count the shelf after a flagged return `[darpan.desk_shelf_counts]`~~ **RETIRED S1380** (never due) | `stock_spot_check.status='due'` with no `jaankari_answer` (kind spot) | Vaapsi Desk → /finance/returns/desk "जानकारी चाहिए" (script tab) | JSON |
| ~~Vaapsi Desk "jaankari": name / clinic ID that disagree `[darpan.desk_identity]`~~ **RETIRED S1380** (never due) | `identity_dispute.status='open'` with no `jaankari_answer` (kind dispute) | Vaapsi Desk "जानकारी चाहिए" | JSON |
| **S605 (D749):** say yes (or no) to the orthotic list before it reaches reception — हटाओ a line, then हाँ, ऑर्डर में डालो / इस बार नहीं | the orthotic shortage computed by porders (count + purchases − sales vs keep), less a line whose shelf or family figure is below zero (the owner's line instead), less a line he kept that is not yet ordered, less a line he answered while its shortage has not changed (`ortho_yes`, one row per tap and line) — computed, so no JSON row | Kal ka hisaab → /finance/darpan/kal, section "Orthotic kam hai — N · Yuvika ko order?"; after हाँ "✓ ऑर्डर में गया · HH:MM" and only the kept lines go on Yuvika's card for reception | none (an unanswered list waits on his page); Needs-you, order_sheet: an impossible figure, "<ITEM> — the system's stock figure is −1 (Marg 1): not offered for ordering"; porders' "Orthotic shortages: N items" stays |
| **S454:** after making the order in Marg, save PENDING ORDERS (PURCHASE) as TEXT, the default way `[darpan.order_sheet]` | due only when the newest order-sheet file was refused (`mi_file` not VERIFIED, ORDER_PENDING) and no later sheet was taken — and not when the medical PC's reader stopped on it ("the reader refused it (line N)", S556: the owner's line names it, Darpan's card does not) | Kal ka hisaab → card "Order sheet": "<dd-mm> ki sheet mil gayi · N dawa · M supplier · reception ke paas pahunch gayi", or "Order sheet adhoori thi, system ne nahi li — Marg se dobara TEXT mein save kijiye"; the one instruction always under it | Needs-you, order_sheet: "Darpan's order sheet refused today" |
| Each order day from 09:30: confirm the system's order list `[darpan.order_review]` (S485, D677; while `order.source = darpan`) | an `order_proposal` row of today with status `open`, once `order.darpan_list_time` has passed | Kal ka hisaab → /finance/darpan/kal, the second tab "आज का ऑर्डर": hold a line, add a medicine, − / +, पक्का per supplier (then it is on reception's "Order karna hai" cards) | Needs-you, order_rules: an order not sent rides to its next order day and raises "Order not sent: …" (as on `system`) |
| **S638 (D780):** sell first the batches Marg stops selling soon `[darpan.sell_first]` | `stock_expiry_line` section near, expiry within expiry.darpan_months (2) | Kal ka hisaab → the order tab, at the top: "In batches ko pehle bechein" — "1 Nov se band" … each batch with its stock; nothing to tap | none (information; the owner's page, section 2) |
| Daily Sale by hand — only when the Marg autofile fails | a counter day with no `day_entry` | Daily Sale → /finance/daily | Needs-you (1) once filed: "N days to approve" |

The jaankari lists are shared by every desk login (`returns.desk_users` = darpan, shavez, alisha, shivani, bhawna); the JSON names Darpan.

## Shavez (login `shavez`) — manager; Marg report generator; clinic checker

Home: **Aaj ki reports**, **Morning match**, **Vendor payments**, **Mahine ka kaam**, **Staff Register**, **Check karein**,
**Report baaki**, **OPD & X-ray/Proc Slips**, **Purchase orders**, **Docterz daily collection**, Vaapsi Desk, Call Tracker,
Docterz Revenue, Bhati aaj, Asset Register, Staff Ledger — Entry, Forms & Downloads, Meri attendance, Scan Purchase.

| Duty | Due when (system state) | Door on his home (tile → page) | Owner's line if missed |
|---|---|---|---|
| Before sales: yesterday's bill-wise sale report `[shavez.sale_report]` | counter days (Mon–Sat) after the newest `sale_bill.business_date`, up to yesterday — the newest of them is not counted while a reader stop of SALE_BILLWISE received today has no VERIFIED copy after it (S556: the page says "Report aa gayi … Aapko ab kuch nahi karna", the owner's morning message names it) | Aaj ki reports → /finance/reports/aaj "… ki bikri report aur closing stock nikaliye" | JSON (the hub's Marg card also shows it) |
| Before sales: yesterday's closing stock `[shavez.closing_stock]` | counter days after the newest VERIFIED `mi_file` STOCK_CLOSING / `stock_feed` push snapshot — the newest of them is not counted while a reader stop of STOCK_CLOSING received today has no VERIFIED copy after it (S556) | Aaj ki reports (same card) | JSON |
| 1st–7th: Stock valuation of last month `[shavez.month_reports]` | no VERIFIED `mi_file` STOCK_VALUATION received this month | Aaj ki reports "Stock valuation" row | JSON |
| A gap in Marg's bill numbers: re-export the days the line names `[shavez.bill_chain_gap]` (S482, D675 b) | `mi_bill_chain` holds a row with `gap_before` or `gap_inside` (the chain is rewritten whenever a sale report or an EMPTY day lands; never by the calendar) | Aaj ki reports → /finance/reports/aaj, one red line per gap: "Bill … nahi mile (… se … ke beech) — … ki bikri report dobara banaiye." It leaves by itself when the re-export closes the gap | the tile's own English line (`reports_tile.status` → `line`: "Bill chain: … missing between … — re-export both days."); nothing on Needs-you (a duty with a door raises nothing there) |
| The salt list when Amir's did not come (S533: "Nahi nikli to Shavez subah nikaalega") | same state as `[amir.salt_list]` | Aaj ki reports salt row (S444 adds "N din se baaki") | Needs-you, amir_day (a) |
| Morning match: check reception's first pass `[shavez.match_check]` | `clinic_money_day.status='maker_done'` | Morning match → /finance/clinic/match — lands on yesterday only (older days: see findings) | JSON |
| Morning match first pass himself when reception is away | as `[alisha.match_first_pass]` | Morning match | JSON |
| Staff Register: check and approve each day | staff_register.db `day_review.status='draft'` (none today: September approved to 01-Oct) | Staff Register (tile shows "to approve") | none (other database) |
| Verify present / exit requests | staff_register.db `present_request.status='pending'` (none) | Staff Register | none |
| Month-end checklist | `packs_item` not auto-done and no `packs_done` for the month | Mahine ka kaam → /finance/packs/checklist | Needs-you, packs (after the 10th): "Shavez's month-end checklist for <Month>: N items open" |
| Backup send of a supplier NEFT message unsent 30 min `[shavez.supplier_messages]` | `supplier_msg.status` queued / failed, queued 30+ min, kind neft / cheque (S454: an order message is the order screen's) | **door added S446**: Vendor payments shows "Pichhle mahine ka baaki: N" above the current month while an earlier month holds unsent messages or NEFT lines with no NEFT recorded; one tap opens that month ("Pending — baaki … Bhejo") | Needs-you, supplier_msg: "N supplier messages unsent" |
| **S619:** Follow up the orders on the owner's behalf — the late orders and the medicines that came short `[shavez.order_followup]` (the owner, 22-Oct: "Shavez should have the same flow which I have"; a part order "either to do" with reception) | **S1080:** from `order_flow.groups()` (table `order_flow_due`): the late orders + the orders with a medicine short / came less past their due day | Purchase orders → his home's card "Orders ka haal: N der se · M mein dawa kam aayi · K scan dobara" → /finance/porders/s454/track "Purchase orders ka haal": the five steps per order, Not arrived (late first, part orders too), Bill scanned not in Marg yet (a soft note), Came short, Scans to redo (S618's list, embedded), Saved under another dealer, Complete | none raised (a door); the owner's own order list shows the same |
| Log every slip at the chamber | `slip` against the night's Docterz lines | OPD & X-ray/Proc Slips → /finance/slips | none (night report only) |
| Room ticks Paid / Done when in the X-ray room | `slip` series xp with `paid_at` / `done_at` empty | OPD & X-ray/Proc Slips → room | none |
| Check karein, Report baaki (X-ray), Purchase orders, Vaapsi Desk | shared with the reception desk — see Alisha and Reception | same tiles | as there |

## Alisha (login `alisha`) — reception desk; clinic maker

Home: **Docterz daily collection**, **Morning match**, **Check karein**, **Report baaki**, **Staff Register**, **OPD &
X-ray/Proc Slips**, **Purchase orders**, **Vaapsi Desk**, **Call Tracker**, Docterz Revenue, Bhati aaj, Forms & Downloads,
Meri attendance, Scan Purchase.

| Duty | Due when (system state) | Door on her home (tile → page) | Owner's line if missed |
|---|---|---|---|
| Each night: the counter sheet (cash / UPI / card, physiotherapy too) `[alisha.counter_sheet]` | a day among the last 45 `clinic_day_revenue` days, before today, with no `clinic_register_day` | Docterz daily collection → /finance/clinic/register (opens the newest unfilled day; the list /register/list marks each "— not entered FILL") | JSON (clinic_money adds an owner flag only on days someone opens the match card) |
| Each morning: Morning match first pass `[alisha.match_first_pass]` | a clinic day since 13-Sep with no `clinic_money_day` (maker_done / closed) | Morning match → /finance/clinic/match — yesterday only | JSON |
| Explain each open match flag `[alisha.match_flags]` | `clinic_money_flag.owner=0, status='open'` | Morning match → the day's card | JSON |
| Staff Register: enter each day (maker) | staff_register.db `day_review` missing / draft (none today) | Staff Register (tile shows "to enter") | none |
| Check karein: blood test with no report once late `[alisha.check_blood]` | `blood_order` (from 19-Sep, the last 30 days, late by S1023's rule) with no `lab_report` within 30 days and no live `record_check` answer | Check karein → /finance/checks "Blood test likha tha, report nahi aayi" | JSON |
| Check karein: X-ray file with no clinic ID `[alisha.check_xray_files]` | `xray_filing.state='check'` not answered `not_xray` / `id_fixed` | Check karein "X-ray file ka clinic ID nahi mila" | JSON |
| Check karein: reports patients sent on WhatsApp | `record_wa` not yet saved / answered (none open) | Check karein | none |
| Report baaki: put each X-ray photo in the folder by the 3 pm upload -- a morning X-ray the same day, an evening one from 08:00 the next day (S834, S1422) `[alisha.xray_photo]` | X-ray slip of the last 7 days, DUE (Docterz's shift; no line yet: the slip's own time), not filed by the one rule (`xray_match.py`, read from `xray_day_state`; S1025), not answered 'not done' or 'Sirf X-ray' (S1053) | Report baaki → /finance/slips/pending?t=xray "photo baaki" | JSON |
| Report baaki: place a lab report that came with no clinic ID | `lab_noid` with no ID and no answer, last 7 days (1 open) | Report baaki (blood tab) | none |
| Log a slip at the chamber when Shavez is away | `slip` | OPD & X-ray/Proc Slips | none |
| Follow-up calls | the Call Tracker Google Sheet (no table on the server) | Call Tracker | none |
| Purchase orders, Vaapsi Desk jaankari | shared — see Reception and Darpan | same tiles | as there |

## Shivani (login `shivani`) — reception desk; clinic maker

Home: exactly Alisha's tiles. **Same duties, same doors, same owner's lines as Alisha** — the two share one desk and one set of
queues; `DUTY_MAP.json` names `alisha` for each shared line (`alisha.counter_sheet`, `alisha.match_first_pass`,
`alisha.match_flags`, `alisha.check_blood`, `alisha.check_xray_files`, `alisha.xray_photo`). The staff-eye walk renders both homes.

| Duty | Due when | Door | Owner's line |
|---|---|---|---|
| Counter sheet, match first pass and flags, Staff Register entry, Check karein, Report baaki (X-ray), slips at the chamber, Call Tracker, Purchase orders, Vaapsi Desk jaankari | as in Alisha's table | the same tiles on her home | as in Alisha's table |
| **S638 (D778):** when Shavez is away, the morning reports `[shivani.morning_reports_fallback]` | never due by itself — Shavez's `[shavez.sale_report]` / `[shavez.closing_stock]` carry the day | Aaj ki reports → /finance/reports/aaj (the same steps as Shavez) | Shavez's lines |

## Reception (shared login `reception`) — the phone whose WhatsApp sends the orders

Home: **Purchase orders**, **Call Tracker**, Forms & Downloads, Attendance, Meri attendance, Staff Register, Scan Purchase.
The page asks once per sitting who is working (Shivani, Alisha, Darpan, Sukhveer, Shavez). The same Purchase-orders duties show
on Darpan's, Shavez's, Alisha's and Shivani's homes (`porders.senders`).

| Duty | Due when (system state) | Door on its home (tile → page) | Owner's line if missed |
|---|---|---|---|
**S454 (03-Oct-2026, D666 / D668): the Purchase-orders tile opens "Aaj ka kaam" — the big "Naya bill scan karo" and a row for each kind of work, shown only while it has work.** The old page stays one tap away (`?old=1`, "Purana page" for the owner and Shavez).

| Order from the suppliers still to be ordered `[reception.medicine_orders]` | `porders.simple`=1: Marg's open order (S543; on `order.source`=system: today's open `order_proposal`; on `darpan` (S593): today's `order_proposal` with status `darpan_ok` — the suppliers Darpan made pakka); the orthotic shortage card (S403) beside them | Purchase orders → /finance/porders "Order karna hai" → a card per supplier: "Sab ko WhatsApp bhejo", "Kholiye" (Call karo, the number under it), "Order ho gaya" | Needs-you, order_sheet: a supplier with no number; an order of the sheet never placed; the phone silent while messages wait. One push a day at `order.remind_times` (17:00) naming those still to order |
| **S619:** Call the dealer of an order whose goods did not come in its two days `[reception.order_arrival]` (rewritten; was "when goods come, scan the bill") | **S1080:** from `order_flow.groups()` (table `order_flow_due`): the late orders only. Was: an order sent or received since `order.track_since`, past `order.deliver_days` days (`order.deliver_skip` not counted) at 18:00, with a line still open — nothing arrived, or a part order (a line tapped "Kam aaya" with Marg not in, or a line untapped beside a tapped one); `order_track`'s light half (finance.db only), one SELECT | Purchase orders "Order ka maal nahi aaya — call karo" → a card per late order: dealer, "Order dd-mm · WhatsApp · N dawa · aaj tak nahi aaya" or "N mein se M dawa aayi · X baaki", Call, "Maal aaya" / "Baaki maal aaya". "Maal aaya?" stays for the orders awaited and not yet late ("Bill scan karo") | none raised (a door): the owner's Needs-you line "Orders: N late, M medicines came short (back on the next order)" (order_sheet.owner_lines) |
| **S618:** Rescan each bill sent back `[reception.rescan]` — the logins in `porders.rescan_doers` (reception, alisha, shivani; not Darpan) | `scan_rescan_ask` rows neither done nor withdrawn (the owner or Shavez sent the scan back from "Scans to redo": blurred / cut off / not a bill) | Purchase orders "Phir se scan karo" (directly above "Bill scan karna hai") → each ask: dealer · stamp · what to do (`scan_quality.WORDS`, e.g. "Poora bill nahi aaya — poora bill frame mein laakar scan kijiye") · "Doctor sahab ne bheja" / "Shavez ne bheja" · "Scan karo" (the intake opens on the dealer, the old bill's month, `rescan_of`); the rescan sets the old scan aside and closes the ask by itself | none raised (a door): the owner's own "Scans to redo" lists every open ask (JSON owner line written, not raised) |
| Scan each paper still to scan `[reception.bill_scan]` | orders received on the arrival screen with no bill scan (for `purchase.arrival_scan_days`; S619: never an order whose every line was tapped "Nahi mila", and no longer once every line is answered with Marg in; a Marg bill whose verdict is WRONG is counted, as the screen shows it), and Marg bills of a counted month (`purchase.register_from`) with no scan and no likely scan, not marked "paper nahi mila" | Purchase orders "Bill scan karna hai" → by supplier, five at a time, "Scan karo"; "Koi paper nahi mil raha?" | Needs-you, porders |
| Answer the question about a scan `[reception.scan_questions]` | the matcher's questions (likely bill, amount, supplier), S441's, and "is it a pharmacy bill?" for a paper with nothing read — counted months | Purchase orders "Photo dekh kar bataiye" → one question on the screen, "Sawaal i / N" | JSON |
| A parked month's work (optional) | `purchase.parked_months` (2026-09): its bills to scan and its questions | Purchase orders → "Purana kaam: September" at the foot of the home | none (no count, no reminder, no alert, nothing to Amir) |
| **S454 part 2:** the month's register (owner, English) | `/finance/purchase/page/scans?month=`: every Marg bill in one state -- Verified, Has its scan, Amount differs, No scan, Entered twice in Marg, Accepted without paper -- and the month's scans with no Marg bill | Scan links | Needs-you, scan_register: "Bill scan waiting: N · the oldest X days" (after `purchase.scan_wait_days`), "Paper not found by reception", "Scanned and not yet in Marg for more than 7 days" (owner only) |
| Amir: the scanned bills Marg does not have `[amir.scan_files]` | never due (S454 6: nothing new is asked of him) | Amir ka kaam → step 2 "Scan ho chuke bill (N)" (purchase.entry_mode = paper) | none |
| Shavez: bills to scan, one line | a counted line of "Bill scan karna hai" | Aaj ki reports → "Bill scan baaki: N · sabse purana X din" → Kholiye | (the owner's own line above) |
| Keep the phone's MacroDroid sending supplier NEFT messages | `supplier_msg` queued (18 since 26-Sep 19:49) | **no door** on this home | Needs-you, supplier_msg |
| Follow-up calls | Call Tracker Google Sheet | Call Tracker | none |

## Bhati (login `bhati`) — physiotherapist; petty-book keeper; sale checker

Home: **Medical sale check**, **Petty book**, **Physiotherapy** (view), **OPD & X-ray/Proc Slips**.

| Duty | Due when (system state) | Door on his home (tile → page) | Owner's line if missed |
|---|---|---|---|
| Check each pharmacy day not yet approved ("Sahi hai" / "Galti hai") `[bhati.sale_check]` | `day_entry` submitted / draft since `darpan_kal.log_from` with no `sale_check_day` | Medical sale check → /finance/salecheck "Sahi hai" | JSON (his mistakes: Needs-you, sale_check "Bhati found mistakes on N days") |
| Enter the cash Darpan handed for a checked day | `sale_check_cash` for the day (none ever written) | Medical sale check | none |
| Say whether he comes today ("Aaj aayenge?") `[bhati.availability]` | no `petty_available` row for today or later | Petty book → /finance/petty "Aaj aayenge? … batayein" | JSON |
| Tick each physiotherapy day reception wrote `[bhati.physio_tick]` | `clinic_physio_day` (last 14 days, money > 0) with no `petty_physio_check` | Petty book "Theek hai" | JSON |
| Enter each day's physiotherapy slips in his register so they agree with reception `[bhati.physio_register]` (S553, 14-Oct-2026; floor moved back to 01-Oct by S554 for his backfill; overlaps `bhati.physio_tick`, which stays on until the owner switches it off on his panel) | a day D, the register's floor (setting `physio_book.from`, 01-Oct-2026; S554) ≤ D < today, with `clinic_physio_day` cash + UPI > 0 and his live clinic slips (`physio_session` of a `physio_course` kind `clinic`, `voided_at = ''`) not equal to reception's cash and UPI, mode by mode; n = such days, since = the oldest | Aaj ka kaam line "Physio slips register mein likhiye — reception ke hisaab se nahin mil rahi" → /finance/physio/book?day=<since> (Physiotherapy tile → Physio register), marker "Farq" on the day's match card | the owner's console line "Bhati: physiotherapy slips of <day> not entered in his register, or not agreeing with reception" (aaj_kaam.build_all); no Needs-you line. Lives in /root/finance/aaj_duties.json (the parent's extra lines), not in DUTY_MAP.json -- the list reads both files and would show it twice |
| Petty payments and diary top-ups (Shavez, Darpan) | event-driven: `petty_entry` | Petty book | none |
| Slips at the chamber / room ticks, now and then | `slip` | OPD & X-ray/Proc Slips | none |

## Sukhveer (login `sukhveer`) — lab; slips viewer

Home: **Report baaki** (blood tab), Forms & Downloads, Meri attendance, Scan Purchase.

| Duty | Due when (system state) | Door on his home (tile → page) | Owner's line if missed |
|---|---|---|---|
| Get the lab to mail each blood report, tap "Mail kar diya" `[sukhveer.blood_mail]` | `blood_order` (last 30 days, before today; one the lab missed 14) with no `lab_report` within 30 days, not "not tested", not put off | Report baaki → /finance/slips/pending "der ho gayi" | JSON |

## The owner (login `manoj`)

Home: every doctor tile. His own recurring duties, so the map is whole:

| Duty | Due when (system state) | Door (tile → page) | Owner's line |
|---|---|---|---|
| Approve each pharmacy day `[manoj.approve_days]` | `day_entry.status` submitted / draft | Sanjeevni Medicos → /finance/approvals | Needs-you (1): "N days to approve" |
| OK the counter returns `[manoj.returns_ok]` | returns_kinds' own rule (S406: counter returns, real items, from `returns.act_from` 02-Sep — earlier ones accepted, S219); on 02-Oct: 3 (2 of September, 1 of October). The 7 August rows still marked pending in `darpan_return_approval` predate the rule | Sanjeevni Medicos | Needs-you (3) — **every open month since S446**: "Counter returns waiting for your OK: N, Rs X (oldest dd-Mon)" |
| Clinic money flags that reach him `[manoj.clinic_flags]` | `clinic_money_flag` to_owner, or owner=1 and open / explained / cannot | Morning match → /finance/clinic/money | clinic_money.owner_queue |
| Approve a slip discount / free / cancel `[manoj.slip_adjust]` | `slip_adjust.state='pending'` | OPD & X-ray/Proc Slips → /finance/slips | JSON |
| Mark Darpan's cash received `[manoj.cash_received]` | `darpan_kal_day` handed, `received_at` empty | Kal ka hisaab → /finance/darpan/kal | JSON (amber on the Kal ka hisaab owner card only) |
| Mark physiotherapy money received `[manoj.physio_received]` | `clinic_physio_day.received_at` empty, money > 0 | Physiotherapy → /finance/physio | JSON |
| Confirm money given to Bhati / OK his loan `[manoj.petty_confirm]` | `petty_entry` receive / loan_out not confirmed | Petty book → /finance/petty | JSON |
| Finalise last month's purchases `[manoj.purchase_month_final]` | `purchase_month` of last month not 'final' | Marg Purchases → /finance/purchase/page/hub | JSON |
| Settle a scan amount reception could not `[manoj.scan_amount]` | `purchase_scan_state.amount_state='owner'`, the bill without a verdict and the paper still more than Rs 1 from Marg (S714) | Bill check | his console's Needs you |
| Export Marg's SALT WISE ITEM LIST, weekly `[manoj.salt_list]` (S488) | the newest VERIFIED `mi_file` of type SALT_WISE_ITEM_LIST (as-on = date_from, else the day it arrived) older than `owner.salt_list_days` (8) | **no door** — the work is done in Marg; no page of ours does it (the hub's Marg card names it inside its sentence) | JSON: "Your salt list from Marg is overdue -- due since dd-mm" |
| Export Marg's CATEGORY WISE ITEM LIST and the item list, monthly `[manoj.item_lists]` (S488) | each of CATEGORY_WISE_ITEM_LIST and ITEM_MASTER whose newest VERIFIED `mi_file` is older than `owner.item_lists_days` (35), or never came | **no door** — as above | JSON: "Your monthly Marg lists are overdue: N of 2 (category list / item list) -- due since dd-mm" |
| Approve the medicine buying rules | porders `_rules_ok` | Purchase orders | Needs-you, porders: "Buying rules for medicines await your approval" |
| Record the NEFT once the bank SMS comes | `purchase_neft_event` for the finalised month (August: provisional, no bank line yet) | Vendor payments | Needs-you, bank_sms / supplier_msg |
| Send the month-end pack | `pack_send` for the month | Month-end packs → /finance/packs | Needs-you, packs (empty shelf cells after the 10th) |
| Decide present / exit requests; lock salary | staff_register.db | Staff Register, Salary — approve & lock | none (other database) |

---

## No-door findings

A duty whose waiting state is real but no screen on that person's own home says it is due. **S446 (02-Oct-2026)** gave doors to
findings 1, 2, 3, 4 and 9 (each marked below); 5 is the phone's own step (below); 6 and 7 are the parent's; 8 is reported only.

1. **Darpan — Amir's supplier claims** (`amir_claim`). No page Darpan can open reads this table: only Amir's step-7 counters and
   the owner's Amir-day card. Claim #1 (raised 01-Oct 09:04 IST; S444 settles it by the owner's ruling at install) is the live case. S444 codes the owner's
   line after 7 days, but Darpan still has no door. *Sanjeevni* (amir_day; Kal ka hisaab or Stock milaan would carry it).
   **→ door added S446: Kal ka hisaab, "Amir ke claim".**
2. **Amir — pick a Sunday for the full count** (`stock_count_plan` open). Only on his stock board /finance/stock/page/amir, which
   has no tile; S444's step-6 card opens the board only while vouchers are open. *Sanjeevni* (stock_watch / stock_app).
   **→ door added S446: his card on every step, while due.**
3. **Amir — key the bill for goods tapped as arrived** ("bill entry baaki", `purchase_order_line`). Same board, same gap. *Sanjeevni.*
   **→ door added S446: his card, while due.**
4. **Amir — fix lines from the stock traces** (`stock_trace`, 28 open). Same board, same gap. *Sanjeevni.*
   **→ door added S446: his card, while due** (none of the 28 first-count traces carries a fix today, so nothing shows).
5. **Reception phone — supplier NEFT messages not leaving** (`supplier_msg`, 18 queued since 26-Sep 19:49 IST). The `reception`
   home has nothing that says its phone is not sending; only Shavez's Vendor payments page and the owner's Needs-you show it.
   *Sanjeevni* (supplier_msg). **S446 read the queue door's own log: the phone asked only twice, on 26-Sep 09:08, both refused for a
   wrong key (401) — before the 18 were queued at 19:49 — and never since. The fault is on the phone: its MacroDroid macro must be
   set up again from /finance/purchase/page/phone-setup (a fresh key). Nothing on the server is broken.**
6. **Reception login — seats without tiles.** `reception` holds a clinic maker seat and a checks maker seat (`unit_role`) but
   carries no Docterz daily collection, Morning match or Check karein tile. If the night counter sheet is filled on that phone, it
   has no door. *Parent's* (tile_grants.json).
7. **Morning match — every day but yesterday.** /finance/clinic/match always opens yesterday. The 13 clinic days with no first
   pass (since 14-Sep) and the 2 days waiting for Shavez's check (24 and 25-Sep) open only by typing a dated address.
   *Parent's* (clinic_money).
8. **Spine tasks with no owner** (`marg_task`, 48 open since 07-Sep: 12 questions, 9 ambiguous names, 2 merges, 1 name clash,
   24 renames). No page shows them and no person is named. *Sanjeevni* (marg_spine) — name a person or retire the list.
9. **Shavez — supplier NEFT messages unsent** (`supplier_msg`, 18 queued since 26-Sep). Found by S444's staff-eye walk: his
   Vendor payments tile opens the CURRENT month's sheet (/finance/purchase/page/pay → /pay/2026-09), which shows nothing of them;
   "Pending — baaki … Bhejo" is only on the NEFT month's sheet (/pay/2026-08). The owner's line exists (supplier_msg). *Sanjeevni*
   (purchase_app — READ ONLY in S444): the tile should land on the month whose messages wait. **→ door added S446: "Pichhle mahine
   ka baaki: N" above the current month, one tap to that month.**
10. **The owner — his own Marg lists** (`[manoj.salt_list]`, `[manoj.item_lists]`, S488). The map's first duties with no door: the export is done in Marg, and no page of ours does it. He is told by the duty-map check (amir_day's orphan-duty lines on Needs-you) and by his console; the hub's Marg card also names a late list inside its sentence. The staff-eye walk exempts exactly these two ids from the door check.

**Doors that exist but the work is not being done** (measured 01-Oct 21:50 IST; the JSON check raises each of these the day its
duty is marked `"raise": true` in DUTY_MAP.json — not done in S444, the owner's call):
Vaapsi Desk jaankari — 48 shelf checks and 30 name/ID disputes since 02-Sep, 2 answers ever · counter sheet — 28 clinic days
unfilled in the page's 45-day list (oldest 11-Aug) · Morning match — 13 days with no first pass, 13 staff flags open ·
Check karein — 36 X-ray files with no clinic ID since 20-Sep · Report baaki — 16 X-ray photos not filed since 26-Sep ·
bill scans — 18 since 01-Sep · physiotherapy received — 12 days since 14-Sep · Spot counts — 4 items since 28-Sep.

Outside the nine people: Awdhesh (X-ray room, slips maker) ticks Paid / Done (`slip`, 6 open in the last 7 days); Dr Bhawna
shares the cash-received, physiotherapy-received and petty confirmations.

---

## How to keep this map

Two rules, written into CLAUDE.md by S444 for every later kit:

1. **A kit that adds, moves or removes a staff duty updates `claude_code_briefs/DUTY_MAP.md` and `DUTY_MAP.json` in the same
   kit** — the row, its due state, its door, and the owner's line (or why there is none). A new duty's `due_sql` is one read-only
   SELECT returning one row `(n, since)`, run on the live database before it is written in.
2. **The staff-eye walk.** The kit's walk signs in, on the scratch copy, as every login the kit affects, renders that login's
   portal home and the door page, and asserts that each of its pending duties is visible there (the `door_marker` text). A kit is
   not done until it passes. A page drawn by script (Kal ka hisaab, Vaapsi Desk, Purchase orders, Stock milaan) carries its
   marker in the page it serves; where a kit can, it also checks the same API call the page makes (S444's walk checks the page).

`since` in the JSON may carry a time (`2026-09-27T12:59:13`); compare on its first 10 characters.

**15-Dec-2026 · kit S1361_SHAVEZ_LIST_TRIM (the parent S712):** `[shavez.month_reports]` asks for the Stock valuation only — the Stock expiry was retired (24-Oct, D822), so the duty could never clear. No duty added or moved. `DUTY_MAP.json` is v34.

**15-Dec-2026 · S714 (the Sanjeevni chat):** `[manoj.scan_amount]` counted every bill once marked 'owner', so a settled one stayed on his console for good (Kedar, 13-Oct: paper and Marg both Rs 5,360, verdict CORRECT). It now counts a bill only while it has no verdict and the paper differs from Marg, and opens the purchase check. No duty added or moved. `DUTY_MAP.json` is v35.

**15-Dec-2026 · kit S1380_RETURN_SLIP_ONLY (Sanjeevni S714; his 18:25 ok):** `[darpan.desk_shelf_counts]` and `[darpan.desk_identity]` RETIRED (never due, no owner line) — the Vaapsi Desk keeps only the return slip, with his rule on top: no money back without a printed slip. The questions and the 7 answers are kept. `DUTY_MAP.json` is v36.

**16-Dec-2026 · kit S1413_RETURNS_NOT_BILLS (Sanjeevni S718; his word 14:23):** `[reception.bill_scan]` never counts a purchase return (a minus amount in Marg): the fallback SQL leaves it out of the order half, the bill half and `since`, as her own list now does. The return's paper is the dealer's credit note, on its own row and page "Dealer ka credit note" (/finance/porders/s454/credit) -- a wait, no duty. No duty added or moved. `DUTY_MAP.json` is v37.

**16-Dec-2026 · kit S1422_XRAY_EVENING_DUE (the parent, S726 — map v37 → v38):** `[alisha.xray_photo]` takes an evening X-ray as due from 08:00 the next day (it was 15:00), so last evening's X-rays stand on the morning list of the one who files them (Shivani); the day's morning X-rays stay due at 15:00. Report baaki (`slip_log.py`) the same.

**18-Dec-2026 · kit S1462_REPORT_RIGHT_PATIENT (the parent, S735; map v38 → v39):** `[alisha.check_blood]` and `[sukhveer.blood_mail]` take a lab report up to 30 days after the test (it was 14): a late report clears its line for as long as the line is on the list, as Report baaki and Check karein now do. No duty added or moved.

**27-Dec-2026 · kit S1694_BACK_FORTH (carries S1695; the parent, S804 — map v39 → v40; the owner 12:08 / 13:30):** `[shavez.match_check]` is Shavez's morning task alone, one pass: it counts the clinic days from 26-Dec-2026 not yet closed (`clinic_money_day` status closed), and `aaj_seed` switches his line ON (*Morning match: kal ka din band kijiye*, opening the day itself). `[alisha.match_first_pass]` RETIRED (reads 0; reception makes no first pass) — the console's 'not made for N clinic days' line goes. No REWRITE piece touches either duty (`aaj_seed.REWRITE` holds reception.bill_scan and amir.bills_answer only).
