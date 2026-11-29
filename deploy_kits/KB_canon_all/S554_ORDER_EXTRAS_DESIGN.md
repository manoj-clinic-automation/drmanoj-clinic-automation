# S554 — Why the system's order list carries ~30 medicines Darpan does not order, and the fix (DESIGN, for Fable's review)

Owner's word 29-Nov 13:23–13:35 IST: soft start system ordering stepwise — the system's list, seen and changed by Darpan AND the
owner, made final by EITHER of them, then reception as today. First: why the extras; "fix the faults in a way that they apply properly
to all issues adequately, and review plan with fable if needed".

## Measured (29-Nov 03:18 db copy, VM only; every Darpan Marg sheet since 02-Oct is compared with the engine's list in order_sheet.cmp)
Sheets 9–13 (04-Nov..23-Nov): 149 'only system' lines = 59 distinct medicines (the same ones daily).
By the proposal's own `why` on its day: carried short-supply 43 lines / 17 items · lot/box rounding or 'kept for one large sale' 42 / 21 ·
normal need 51 / 31 · no detail 13 / 10.
By what happened after: Darpan ordered/bought within 14 d — 32 items (timing) · bought in the 10 d before — 8 · system stock far below
Marg — 2 (VFER 500, NORTIMER TAB: both are carry lines, whose on_hand is a snapshot lookup that misses) · never ran short in 14 d — 8 ·
ran out later, nobody ordered — 9 (incl. TOLTRIS PLUS, which the owner stopped: 26-Nov).
All Nov proposal lines: 565 = normal 319 · lot/box 139 · carried 94 · spike 13.

## Root causes (code: /root/finance/order_rules.py v1.0 kit S644, purchase_app.py)
R1 CARRY. order_rules.plan() adds `pa._carried_shorts()` to every proposal unconditionally: a line short-supplied on a RECEIVED order
   within CARRY_DAYS that no later order of the same stockist repeats is put on today's list at its shortfall — no stock or need check,
   on_hand from a snapshot lookup (0 when the key misses). Examples: PANTAVIN 40 on hand 417 tabs, sold 15 strips in 30 d, carried daily
   since 14-Nov; CHYMORAL AP 180 tabs, 0 sold; CALFLIP CQ since 17-Oct. This is the 22-Oct auto-carry ruling that the owner REVISED on
   13-Nov (a medicine that did not come waits in the red 'Purane order' box, goes to the dealer only on 'Dobara order karo'); reception's
   cards follow the revision (order.carry_on_card=0), the engine's proposals do not.
R2 FLOOR + LOT for slow sellers. order_rules (S644 model) keeps a floor for 'one large sale' in the window and then applies the usual
   LOT (median bought units, 180 d): an item with no rate-need gets 'usual lot 10 strips instead of 0 strips' (TYRASE: 2.2 strips on
   hand, one 3-strip sale on 30-Oct, proposed 10 strips every day). plan_line's box rounding ('the box is 10x what is actually needed')
   does the same on the need path.
R3 TIMING (not a fault): the engine proposes the day an item dips; Darpan batches every 3–4 days. Ends when the list IS the list.
R4 NOT-NEEDED: confirm the engine reads the one not-needed rule (S958, D1078) — TOLTRIS PLUS was proposed.

## The fix (one kit, Sanjeevni's own files; owner screen unchanged in this kit)
F1 No carry in the engine: drop _carried_shorts from order_rules.plan() (setting order.engine_carry, default 0 = the 13-Nov ruling).
   A short is handled only by the old-line step (Darpan's D1053 questions / reception's Purane order box). A medicine genuinely needed
   is proposed by its own need from the stock of record.
F2 Floor and lot: a floor line orders the GAP to the floor (rounded to the selling pack), not a whole lot; a floor is kept only when the
   large sale repeats (>= 2 such days in the window — a setting) ; when the lot or box is >= 3x the need (a setting) the line is kept
   but marked 'optional' — shown, not counted in the order unless Darpan/the owner ticks it.
F3 The engine honours every not-needed / stopped mark (S958's one rule) and the out-of-stock marks.
F4 Proof before install: re-run the engine on the db copy for every day 04-Nov..28-Nov with the fix (rehearsal path), compare with
   Darpan's sheets again: extras by cause, misses (Darpan ordered, system did not) must not rise, every month's value; the 9 'ran out,
   not ordered' items listed for the owner's word on screen.

## Then (separate kits, after the owner sees the side-by-side)
K-B: the system's list through the D1053 flow (final by Darpan OR the owner, WhatsApp lock, old-line step, sent record, nudges) on
     order.source=darpan; the owner's own view with the same edits. K-C: the switch (setting), fallback = order.source back to marg_sheet.

---------------------------------------------------------------------------------------------------------------------------------------
## v2 — FINAL after Fable's review (29-Nov 13:5x IST; scripts $HOME/s554/fable_review/a1-a6.py, t1.py in the device VM)
CORRECTION to the measures above: an2.py/an3.py compared stock_snapshot's dd-mm-yyyy text with ISO dates, so the 'after' split
(ran out 9 / never short 8 / below Marg 2) is unreliable — to be redone in F4. TOLTRIS PLUS was stopped 22-Nov and last proposed
13-Nov: the need path honours stop rules; R4's real breaches are the carry and the out-of-stock-awaiting-owner marks.
R1 CONFIRMED (worse): of 15 lines carried on 28-Nov, 8 already closed in the old-line flow, 6 under a stop/out-of-stock mark, 5 bought
   since, 3 still open. F1 SAFE: only callers order_rules.py:867 (patch) and the legacy purchase_app plan (leave); reception, order_track,
   S778/D1053, Darpan's tab read order_carry. No carried-only item was a real need the need path missed. plan() is defined twice
   (788 + the S704 wrapper at 3033): patch the loop at 867.
R2: the FLOOR is the fault (12 items, 1,668 units proposed, 28 sold in 14 d); the usual LOT is NOT (37 items, 21 sold through stock).
   Box rounding 3x over. F2 REWRITTEN: keep the lot; drop the floor unless the large sale repeats (>= 2 days in the window, setting);
   judge the FINAL quantity (after lot, box and the owner's 10-then-tens _staff_qty) by days of cover: a line is 'optional' (shown, not
   ordered unless ticked) only when stock on hand > 0 AND (cover after ordering > 45 days, setting, OR sold on <= 3 days in 28,
   setting); NEVER optional at zero stock.
R3: pace ran a median 2.2x actual on first proposals (one bulk sale inflating the 28-day rate; the 7-day boost to 200%). F5 NEW: a one-day
   bulk sale is excluded from the rate (as the spike rule already words it), and the 7-day boost capped lower (setting
   order.rate_short_cap_pct 200 -> a value chosen in F4).
F3: read order_s778.hidden() (out of stock, awaiting the owner) in BOTH plan() and interim_plan(), plus the stop rules.
F4 MUST: control first (fix OFF reproduces the stored proposals); optional lines counted as not ordered; report 'dropped but sold through
   stock in 14 d' (0 for zero-stock items); dates corrected; misses ('only_sheet') must not rise.
Into K-B (before the switch): orthotics (13 of 88 Darpan-only lines are braces/belts the engine never plans: Darpan's add-ins + the
   orthotic door), the double-order guard (an item both in the Purane order box and on the need list ordered once — ARSEODEO, C2CALZ,
   CALFLIP CQ now), Darpan's add-ins shown to the owner (41 of 88 misses had 14+ days' stock: bought early or for known patients).
Build: one kit (S992 or the next), Sanjeevni's own order_rules.py; by Opus in a fresh Sanjeevni session; the owner sees the side-by-side.
