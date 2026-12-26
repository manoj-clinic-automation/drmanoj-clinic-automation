# S780 — THE STATIONERY SYSTEM REVIEWED (read-only) — 26-Dec-2026, the Scan App chat, Fable 5.1

*Written for Dr Manoj (part 1, short) and for the Opus build session that follows (parts 2–4). Nothing was changed: no
code, no data, no switch. Evidence: the 26-Dec 03:25 bundle's bytes (stationery.py 7cc31178 · stk_numbers.py 197bdc0a ·
stk_history.py 946268e2 · stk_give.py e600fe5b), the live pages read from his login 06:4x–07:0x IST, the 26-Dec
finance database copy (numbers only, read in the device VM and removed), and three independent code reads
(REPORT_A/B/C.md beside this file). Every item below was checked against the bytes before it was written here.*

---

## PART 1 · FOR DR MANOJ — what is wrong today, in plain words

The stationery system's bones are sound: one stock formula everywhere, voids propagate, the statement flow does not
double-count, permissions hold, the book sizes come from one place. But the same pattern as yesterday's five faults
runs through it: **a later kit fixed one kind of item or one door and left the others**. Seven things on your page
are wrong or misleading right now, and ten more will go wrong on the next ordinary event.

### Wrong on your screen today

1. **OPD slip — "No. 20400 in use" is false.** Since 15-Dec reception writes slips from the spare book **18401 – 18800**
   (Shavez set it as the current book on the slip desk at 13:27 that day; the slips run 18401 → 18526 on 25-Dec).
   The Stationery page still calls 20001–20400 the book in use and 18402–18800 "a spare below it", because its reader
   takes the HIGHEST slip number ever written, not the slip desk's current book. The count of slips left (4,258) happens
   to be right; the in-use number, "lasts about", and the next challan's suggested range are not.
   Two data slips ride on this: the spare was entered as **18402**–18800 (the book starts at 18401), and the big print
   **20401–24384** is "16 short" of ten books of 400 (the history line says so) — most likely 24,400. The Physio print
   **4601–4972** is 28 short of a book. **His word 07:07:** the books really had numbers missing and were entered as
   found — so 24384 and 4972 STAND; no data fix. The spare's 18402 also stands (one number; the slip desk did record
   No. 18401 on 15-Dec — noted, not changed).
2. **NK-side lines on a challan count into nothing** (the other half of yesterday's F-2437). Yesterday's fix made a
   numbered NK line ask its numbers. A counted or regular NK line — NK report pad, NK report envelope, NK Ayushman pad,
   a Lab register marked NK — is still added to no stock, no "came", no Lab shelf, no order. The old page even says so
   in words ("kept apart — never added"). Live case: the Ayushman pad's 26-Oct challan line (2,000) is voided and a
   hand entry of **1,000 on 07-Dec "no challan yet"** stands instead. **His word 07:07: "maybe both — should be in
   challans."** So: both deliveries are real; the record must come from challans. For the build: once NK-side lines
   count (kit 1), the 26-Oct line's void is lifted (data step) and the 07-Dec hand entry stays until its challan is
   found; Sukhveer's next count (1–5 Jan) sets the true figure anyway (a counted item).
3. **Variety's monthly statement has never been made.** 21 lines on 8 challans since 24-Aug stand "unbilled" (oldest
   124 days); 14 of them have no rate, so the system cannot say what is owed (₹1,668 is only the rated lines). One tap
   makes November's. **His word 07:07: not now; the rates he or Shavez will fill.** Nothing to build; carried as an
   owner item (the statement, when he says).
4. **Receipt book — Clinic** is a numbered item with no print and no reader: nothing is tracked. **His word 07:07: the
   clinic doesn't use one.** → retire the row (kit 2's data step; `item_used` guard first so the retire is a retire,
   not a delete).
5. **Staff pages still in Hinglish/Devanagari** on most stationery surfaces (the one page's words for a manager, the
   issue screen, the order and check pages, Who uses what, Shavez's Count fold, the "Numbers to enter" card, the
   "page is off" line) — yesterday's F-2443 was fixed on the history panel only. Decision taken: **English everywhere**
   (your 15-Dec rule; the older D1623 "Devanagari for staff" on the numbers card gives way). No question for you.
6. **The lab's books never show as "low"** anywhere but the issue-screen row: the demand order, the "N to order" tile
   and the console ignore the Booking slip, both receipt books — at 0 books left the order page says nothing is low.
7. **The NK receipt book's history and row disagree** until giving is switched ON (panel says "10 books left / old book
   still in use", the row says "10 books (25-12)"). Cosmetic; goes with the give switch.

### Will go wrong on the next ordinary event

8. **Any edit to a sorted challan loses the numbers tie.** Correct one rate on B-0484 and its numbered lines come back
   to "Numbers to enter"; typing the true range is then refused as "already entered". Only exits: a false "No numbers
   on these", or a second range (double stock).
9. **A challan sorted after a count is counted twice.** A line's clock is the moment of sorting; the stock book adds
   everything after the last count. Delivered 28-Nov, counted 1-Dec, sorted 3-Dec → added on top of the count.
10. **A monthly set issued for 3 months ahead is 3 months of use today.** Every "used a month", "lasts", the demand
    order's suggestion and the Lab shelf's "used last month" read the move's day (today), not its month.
11. **X-ray envelopes can be issued** (the set editor and three save doors accept them) — then the page subtracts them
    twice (the issue and the X-rays), fires a false "low" and a 500-lot order.
12. **A voided slip number becomes the number in use.** The OPD / X-ray reader ignores a slip's state: one typo
    (56789 for 5678) undone on the desk sets "in use" to 56789 for ever → every book "used", stock nil.
13. **Variety's monthly BILL sorted on the desk into Stationery & packaging** counts every item a second time and
    re-enters the account and the next statement (only challans are protected from the desk).
14. **"Packets of N" is not checked in the Variety flow**: "Token 100" pre-filled as 100 packets of 100 enters 10,000.
15. **A print of a finished book entered "for the record" RAISES the books left** on the Booking slip / NK receipt book
    (the later readers ignore the 'used' and 'spare' marks).
16. **A challan dated before 14-Dec, sorted now, never asks its numbers** (the card filters on the paper's date).
17. **Delete** in Settings is offered for Booking slip, OPD slip, the receipt books (their only records are prints) —
    one tap orphans prints, books given and ties.

**What I suggest:** three kits in a fresh Opus session (part 3), the data fixes of items 1–4 as one data step on your
answers, and this session closed EOS-light. Nothing live needs touching before that.

---

## PART 2 · THE FINDINGS, WITH EVIDENCE (for the build session)

Severity: H = wrong figures on the page now or on an ordinary event · M = wrong on a less common event · L = small.
Line numbers are the 26-Dec bundle's. "Reader" = the function that shows the figure.

### 2.1 The way in — purchases and receipts (REPORT_A)

| # | Sev | Finding | Where | Fix sketch |
|---|---|---|---|---|
| A1 | **H** | NK-side regular/counted lines counted nowhere: `_counted_sql` requires `side='clinic'` AND the clinic lane; S1626 widened only the numbered card. received_rows / came / stock / Lab shelf / order 'came' / history all follow it. | stationery.py:404-406 (`_counted_sql`), 2388-2399, 2450, 3128, 4407-4408; stk_history.py:252; stk_numbers.py:141 | one `_counted_sql`: `(side='clinic' AND _paper_sql) OR (side='nk' AND item in stk_meta place='lab' AND (_paper_sql OR NK_LANE))`. Every reader follows. |
| A2 | **H** | A listed supplier's BILL/estimate sorted on the desk into Stationery & packaging counts stock a second time and re-enters account + next statement (S739 guards challans only; `stmt_join` sets only `stationery_stmt.bill_id`). | sorting_desk.py `_s739_flow`, `_s568_post` 3573-3577, `_s715_lines` 4082-4101; stationery.py:396-401, 1494-1496, 1612, 1694 | desk: listed supplier's bill/estimate → drop `st_lines`, say "counted from the challans; join it to the statement"; `_counted_sql` + `account_rows` exclude any paper that is a statement's bill. |
| A3 | **H** | A line's `ts` = the sort moment (first save) while `day` := the paper's date; `stock_book` counts by `ts` after the last count → a challan sorted after a count is added on top of the count. stk_recv already back-dates correctly (2867). | stationery.py:553-555, 1447-1449; sorting_desk.py:4104-4111; stock_book 627-629 | when `day < today`, `ts = _s1214_ts(day, 12)`; one data step re-stamps existing lines from their day. |
| A4 | M+ | Packets of N (S624, F-979) defeated: `to_sort` pre-fills the ITEM's unit ("packet of 100") with the READ qty; `pack_check` skips non-piece units; the staff flash drops the Check text. | stationery.py:1366-1369, 280-281, 1999 | pre-fill the read unit; pack_check against it; qty/N offered when qty is a multiple; Check shown to staff. |
| A5=B1 | **H** | Re-save (Change form, desk re-save, "Check the challan") voids every line and inserts new ids; `stk_numfor(line_id PK)` is not carried → the card re-asks; `cand` excludes linked prints; the true range → "already entered". A voided / set-aside / credit-noted paper never voids its prints. | stationery.py:557-562, 580-593; stk_numbers.py:54, 131, 142, 160-161, 205-216 | key `done` on (bill, line_no, item) across voided lines, or re-point stk_numfor/_part in `save_lines`; `void_lines` voids tied prints (and refuses while a stk_book_issue hangs on one). |
| A6 | M | `pending()` filters on the PAPER's date (`l.day >= numfor_since`), so a challan dated before 14-Dec sorted now never asks numbers. | stk_numbers.py:140-142 | filter on the sort time (`l.at`). |
| A7 | M | An unmatched read name becomes a NEW regular item on Shavez's Save, silently (flash hides "n new product") → a numbered item received under a near-name never asks numbers, its order never closes. | stationery.py:1368, 1438, 1450, 1999, 2300-2302 | an unmatched name on the staff screen is an explicit choice before Save; flash names new products on both logins. |
| A8 | M− | A listed challan joined as a page into the bill (papers page "Join") drops out of stock, account and statement. | clinic_papers.py:461, 1435-1441; stationery.py:393-394, 1496 | refuse the join for a listed supplier's challan, or count a joined listed challan as live. |
| A9=B12 | L+ | Orders: numbered 'came' matched by print `day >= order day` (S1626 prints carry the paper's date, S1628 taken prints their old day → never counts); `keep_post` numbered text not "a–b" → never auto-closes; 'came' = every receipt since the order's MIDNIGHT (a challan sorted earlier the same day closes the order at once — C7); numbered suggestion = size of the LAST stk_print row (a 1-book fragment after S1628). | stationery.py:3421-3424, 3450-3459, 3570-3572, 4399-4431 | match numbered receipts via stk_numfor_part → the line's ts; compare with `stk_order.at`; suggest books × size from the last challan LINE. |
| A10=B8 | L | Void of a print (k1) leaves stk_numfor/_part "done" and stk_book_issue rows live → the line can never be re-asked; give's state still says "With NK now". | stationery.py:2877-2894; stk_numbers.py:382 | print void voids its ties and its live book issues. |
| A11 | L | 'ns' (not-stock) lines never reach the statement (`account_rows` `not_stock=0`) — a delivery charge is never billed. Possibly intended. | stationery.py:1496 | owner's call. |
| A12 | L | Staff Save answer on the sort page "Save ho gaya — …" (and it is the carrier of A4/A7). | stationery.py:1999 | English, full text. |

### 2.2 The numbered items (REPORT_B + the live read)

| # | Sev | Finding | Where | Fix sketch |
|---|---|---|---|---|
| N0 | **H** | **The in-use reader ignores the slip desk's current book.** `MAX(slip_no)` over the whole series = 20400, while finance.db `slip_book` says opd = 18401–18800 (set by shavez 2026-12-15 13:27:41; prev 20001–20400) and the slips of 15–25 Dec run 18401 → 18526. The page: "No. 20400 in use", 20001–20400 "the book in use", 18402–18800 "spare, 274 left". Right by luck: the total left. Wrong: the in-use number, the book order, "lasts", the next suggested range. The parent's `slip_log.next_no` reads `slip_book` correctly — ours should too. | stationery.py:2333-2342 (`s1214_slips`), 3689-3727 (`s1260_books`); finance slip_log.py:433-450 | in use = MAX(slip_no) within `slip_book(series)`'s first_no..last_no (state ok/missing); that book is "in use", any book above is stock, any other below is spare (used numbers read from `slip`). Data: print 18402 → 18401. |
| B2 | **H** | The OPD / X-ray reader ignores `slip.state` (void, missing): a voided typo becomes MAX for ever → every print "used", stock nil, 30-day count inflated. Physio filters voided; opd/xp do not. | stationery.py:2341, 2342, 3682; parchi_desk.py:808-813, 862 | `AND state IN ('ok','missing')` (or `<> 'void'`) on all three. |
| B3 | M+ | `stk_print.state` ('used' / 'spare', S1260) ignored by every later reader: stk_give `books()` offers a 'used' print's books; `booking_state()` counts a finished booking book as LEFT; history adds it. Entering a finished book "for the record" raises books left by one. | stk_give.py:114; stk_numbers.py:415; stk_history.py:295 | one `live_prints()` = `voided_at='' AND COALESCE(state,'')<>'used'` used by all three and by pending()'s top. |
| B4 | M | `stationery.give_from.<item>` written once at mount, never moved: a book printed below it that comes later (the skipped 10801–10900) is silently "used", never offered. | stk_give.py:142-151, 161-162 | 'old' = books of prints NOT tied to any challan line below the lowest tied print — the tie, not a setting. |
| B5=C5 | M | Books-left from stk_give / booking_state never reach `rem` → `is_low`, the demand order's "now", the console, the home tile all ignore the lab's books; at 0 books nothing is low. | stationery.py:2425-2429, 3426, 3727, 3730, 4916-4919, 5520; scanapp_home.py:146 | re-bind `s1214_model` after the readers mount: rem = books × size, used = 30-day count, is_low from low_level. |
| B6 | M | `stk_numbers.save` drops S1260's 'spare' rule (a print with to_no < in use is inserted with no state → the whole book counted used at once). | stk_numbers.py:228 vs stationery.py:3907-3911 | the same test after the insert. |
| B7 | M | The card assumes the line's qty is BOOKS: a line in pieces ("Booking slip 1000") pre-fills 1000 × 100 numbers; MAX_SPAN 100000 lets it pass; the JS total agrees with itself. | stk_numbers.py:153-157, 197, 273, 310 | if the unit is not book-like, qty = numbers; cap the prefilled To; show the unit. |
| B9 | M | "Numbers to enter" card and its row words in Devanagari for staff (`_w()` → HI unless owner; docstring cites D1623). | stk_numbers.py:74-87, 467-487 | `_w()` returns EN always (the 15-Dec rule wins). |
| B10 | L | A numbered item can be issued like a regular one by three server doors (`issue()` has no kind test; `s1215_add_post` accepts any active item; `s1371_save_post` accepts `i<numbered id>`). | stationery.py:637, 3296-3316, 3365-3371, 3873-3877, 5615-5627 | `issue()` refuses kind numbered (and counted — C2). |
| B11=C14 | L | A 'spare' Physio book counts as wholly unused: `s1260_used_in("physio")` reads `slip`, not `physio_session`. | stationery.py:3676-3686, 3698, 3710, 4315 | read physio_session for src physio. |
| B13 | L | `give()` is read-then-insert with no unique guard: two phones can both give 10301. | stk_give.py:194-202 | partial unique index (item_id, from_no) WHERE voided_at='' → 409. |
| B14 | L | History: a booking book whose only use is a lab_slip_cancel row (no day) gets ts 1.0 → listed under 1970, running count −1; NK receipt facts read stk_give.state regardless of the switch (panel ≠ row until ON). | stk_history.py:338-340, 423-429 | use the book's print day; facts follow the switch. |
| B15 | L | "No numbers on these" has no way back; a mis-tap drops the books from every count. | stk_numbers.py:256-259 | an undo on the owner's history line. |
| — | data | Booking slip "5 used in 30 days" is right but counts only since NK began recording the counter book (24-Dec); "lasts" is thin until a month has passed. No code change; the row could say "since 24-Dec". | stk_numbers.py:457 | words only. |

### 2.3 The way out, the counts, the readers (REPORT_C)

| # | Sev | Finding | Where | Fix sketch |
|---|---|---|---|---|
| C1 | **H** | A set issued N months ahead = N months of use TODAY: each month's lines go through `issue()` which stamps today; only `stk_set_issue.ym` knows the month; every 30-day / this-month reader, the demand order (sug = 2×use − stock), the Lab shelf's "used last month" and the history facts read the move's day. Stock itself right. | stationery.py:3871-3882, 649, 3410-3413, 4000-4006, 2477, 3151-3154; stk_history.py:438 | a set move for a month ahead gets `day = ym-01` (ts stays now so the stock book counts it today), or one helper `_set_month_of(db)` → {move_id: ym} used by every "used" reader (stk_history._set_moves already does). |
| C2 | **H** | A counted item (X-ray envelopes) can be issued — set editor offers every non-numbered item; the old one-item screen, many_post, s1371_save_post, issue() check active only — and S1364 then subtracts it twice (the issue in stock_book, the X-rays since the count) → false low, console line, 500-lot order. | stationery.py:3223-3224, 990, 1034-1076, 5605-5647, 637-651, 5032-5039, 2458 | `issue()` refuses counted/numbered; the set editor lists regular only; an existing counted set line shown "(counted monthly — not issued)" and skipped. |
| C4 | M | Hinglish/Devanagari still served to staff on: the one page (WORDS_S1371/WJS_S1371, groups, saved/flash), the S1357 issue screen, the order/check pages, Who uses what, Shavez's Count fold (GINTI_TPL via DIYA_TPL), OFF_LINE, the numbers card; and `issue()`'s errors flash Hinglish to the OWNER ("Kya diya — list se chuno", "Kisko diya — … chuno", which also omits DTH). | stationery.py:4319-4320, 4585-4587, 5489-5491, 5282-5315, 5233-5261, 5507, 5629-5645, 4568-4582, 4714-4738, 4790-4794, 5758, 5651-5658, 5710-5733, 818-829, 750, 641-646, 1017-1024, 964, 5944; stk_numbers.py:74-87 | `_W = lambda en, hi: en` (every table then serves its English half) + OFF_LINE, GINTI_TPL, issue() errors, the switch's words in English; DTH added to the place list words. |
| C6 | M− | A set issue has no double-tap guard and no uniqueness (plain form; deferred transaction; two workers) → two issues of one month; `done` keeps one row, the other's moves live with no Void. | stationery.py:3251-3259, 3850, 3881, 3205 | unique index `stk_set_issue(place, ym) WHERE voided_at=''` → "already issued"; button disabled on submit. |
| C7 | M− | An order counts a challan sorted earlier the SAME day as 'came' (midnight compare) → opens as received in full and settles itself. | stationery.py:4399-4408, 3450-3459, 4416-4431 | compare with the order's own moment (`stk_order.at`). |
| C8 | L+ | Delete offered for items whose only records are prints / stk_recv / set lines / names / books given (`item_used` checks line/move/count only). | stationery.py:311-316, 793, 947-951 | add stk_print, stk_recv, stk_set, stk_use, stk_shelf, stk_book_issue to `item_used`. |
| C9 | L | Envelope use under-counted: slips whose studies have no size land in `out[""]` (no reader); X-rays with no slip (xray_noslip) never subtracted; `s.day > after` skips X-rays on the count day after the count. | stationery.py:4998-5004, 2455; parchi_desk.py:92-94, 281-283 | '' counted as small and shown; read xray_noslip's rows; compare the count's ts. |
| C10 | L | "Stationery stock nil — …" on the console / one page for regular items never counted or received (stock_book default 0.0), while the model row says "—". | stationery.py:4454-4456, 4916-4919, 2478 | reuse `touched()`; say "not counted yet". |
| C11 | L | 30-day windows disagree (`>` vs `>=`) across the order's use, the list's "used a month", slips, physio, history, give. | stationery.py:3411, 2342, 4349, 4003; stk_history.py:438; stk_numbers.py:457; stk_give.py:165-168 | one `_since30()` and one comparison. |
| C12 | L | History "In stock now" ≠ the page for envelopes (history never subtracts the X-rays since the count). | stk_history.py:437-441, 382 | for ENV_SRC show the page's now and say "less N X-rays". |
| C13 | L | A second count the same day (resent ginti form, or Shavez's Count fold) makes last/prev the same day → "used last month" ≈ 0 until next month. Live: A4 paper has two 12-12 counts. | staff_jobs.py:626-661; stationery.py:654-670, 2444-2449 | a second count the same day replaces the first. |
| C15 | L | Voiding a month's set says "back on the shelf" even when a later count stands (void_post knows the rule, the set void does not). | stationery.py:3401-3405 vs 1110-1118 | the same pre-check and sentence. |
| C16 | verify | `xray.auto_order` is written in assets.db settings by the Switches card; S1365 (finance, not in this read) must read assets.db (the Book §53 says mode=ro — consistent). | stationery.py:5103-5111 | one look at xray_order.py at the build. |
| C17 | L/verify | The S1371 merge can leave two live set lines for one (place, item). | stationery.py:5811-5813 | guard at merge; one query on the live db at the build. |

### 2.4 Checked and sound (do not rebuild)
One stock formula (`stock_book`) behind every regular figure — page row, S1357/S1371 rows, order "now", low flag, console,
set "shelf has", history stock-after (`_final`). The staff sheet (HISTORY_BY) excluded everywhere. Voids propagate
(set issue → its moves; a voided print out of every count; a voided line out of pending). `save_lines` idempotent on an
equal set. Statement flow: one per month/supplier, void returns lines, refused once billed/paid, no challan-vs-statement
double count in the normal flow. `_place` before counting; all-NK → lab_purchase and `account_rows` still carries it.
Desk cannot pull a listed challan off the flow (S739) or flip a stored NK side. stk_recv refuses numbered, back-dates,
counts toward orders. Book size from one function `_s1357_book` (BOOK_S1357). `s1260_books` with gaps, out-of-order
ranges, a spare below in-use; overlap tests; S1628's taken-print rule. stk_give's order, 409 on a stale `from`, undo
rules, switch registered. Permissions: owner-only posts stay owner-only after every re-binding; Sukhveer reaches only
/staff-jobs/ginti; reception nothing. Dates: the box clock is IST; back-dated moments use explicit IST; day and ts
written together. ENV_PRINT 500 read at call time everywhere. month_read.py reads challan lines and the statement only.

---

## PART 3 · THE BUILD PLAN FOR THE OPUS SESSION (kits in this order; each per BUILD_NORM_v1)

Before any kit: read the live rows from his login (F-2442); `stk_numbers.py` has 6 patches since its build — read it
whole and consolidate (the drift line of START_HERE_780); stationery.py's c2 fold (S724 plan) can ride on kit 1.

**Kit 1 — the stock counts right** (`stationery.py` + a desk guard in `sorting_desk.py`, the Scan App's own files;
`sorting_desk.py` is ours): A1 (NK-side lines for lab-place items counted; one `_counted_sql`), A3 (line ts from the
paper's day + the data step re-stamping existing lines), C2+B10 (`issue()` refuses counted/numbered; set editor regular
only), A4 (pack check in the Variety flow), A2 (listed supplier's bill on the desk not counted / not re-entered),
C7+A9 (orders: compare with the order's moment; numbered 'came' via the tie; suggestion from the last challan line),
C6 (set issue unique + button guard), C8 (`item_used` widened), C13 (same-day count replaces). Walk must carry the
live shapes: B-0484, the voided Ayushman line + its stk_recv, the 12-12 double count, a set issued ahead.

**Kit 2 — the numbers right** (`stk_numbers.py` consolidated, `stk_give.py`, `stk_history.py`, the S1214 reader
re-bound): N0 (in use from finance.db `slip_book`; the book in use / above / spare from it), B2 (slip state), A5=B1
(the tie survives a re-save; ties voided with the line/paper), A10=B8 (print void voids ties + book issues), B3+B6
(state 'used'/'spare' honoured by every reader; save keeps the spare rule), B4 (give's 'old' from the tie), A6 (pending
by sort time), B7 (qty in pieces), B11 (physio spare from physio_session), B5=C5 (lab books reach rem/is_low → the
order, the tile, the console), B13 (give unique), B14, B15, B12. Data step: retire "Receipt book — Clinic" (his word:
not used). The prints 18402–18800, 20401–24384, 4601–4972 stand as entered (his word: numbers were missing in the books). Walk: the real slip_book rows (opd 18401–18800 since 15-Dec; xp 1801–2200
since 24-Dec), a voided slip above MAX, a re-save of B-0484 with one rate changed, a print marked 'used'.

**Kit 3 — sets and words** (`stationery.py`): C1 (a set move carries its month, or the readers map it), C4+B9+A12
(English for every login: `_W` returns EN; OFF_LINE, GINTI_TPL, issue() errors, the numbers card; DTH in the place
words), C9 (envelope use: unsized studies, no-slip X-rays, the count day), C10, C11, C12, C15, A7 (unmatched name an
explicit choice; new products named in the flash), A8 (the papers-page join refused for a listed challan), C17.

**Decisions taken here (technical, no question to him):** English on every scan-app surface (D1623's Devanagari card
gives way to the 15-Dec rule) · the in-use book is read from finance.db `slip_book`, not from MAX · a numbered or
counted item is never issued · a line's stock clock is the paper's day.

**His word, given 07:07 (part 1, items 1–4):** the short ranges stand as entered (numbers were missing in the books) — NO
change to 24384 / 4972 / 18402 · Ayushman pad: both deliveries real, "should be in challans" — kit 1's data step lifts the
26-Oct line's void, the 07-Dec hand entry stays · the Variety statement: not now (he or Shavez fills the rates) · the
clinic receipt book: not used — retire the row in kit 2's data step. Kit 2's data step therefore holds ONLY the retire.

**Faults to mint at this close (F-candidates, one each):** A1 (NK-side counted/regular lines counted nowhere) · N0 (the
in-use reader ignores slip_book — wrong on his page since 15-Dec) · A3 (line ts = sort moment) · C1 (months ahead = use
today) · C2 (a counted item can be issued and is subtracted twice) · A5/B1 (re-save loses the numbers tie) · B2 (slip
state ignored) · C4 (Hinglish for staff on the stationery surfaces beyond F-2443's panel). The rest ride as items of the
kits' READMEs. One D: the review's decisions above.

---

## PART 4 · WHAT WAS READ AND HOW
The 26-Dec bundle (`D:\Downloads\_kbtools\vps_code\code_nightly.tar.gz`, MANIFEST-checked; pins = the START_HERE_780
pins). Fourteen code files staged read-only to the review workspace (code only; no database left the device VM).
Live pages from his login (`whoami` manoj): `/scanapp/stationery`, `?view=old`, `/scanapp/stationery/diya`, and the
history doors of items 15, 16, 17, 18, 19, 25. The 26-Dec `finance_nightly.db.gz` opened read-only in the device VM
under the session's home for `slip`, `slip_book`, `physio_session` numbers only, then removed. Three independent
reads (REPORT_A.md, REPORT_B.md, REPORT_C.md, in `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S780\`), their top
findings re-read on the bytes by the main session before this document was written.
