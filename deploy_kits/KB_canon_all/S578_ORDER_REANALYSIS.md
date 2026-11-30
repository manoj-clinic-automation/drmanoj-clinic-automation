# S578 — ORDER RE-ANALYSIS before the cross-check build (Sanjeevni, Fable 5.1, 30-Nov-2026 21:4x IST) — D1185

**What this is.** START_HERE_578 item 2: the CURRENT engine rules (order_rules.py 280c79d9 = S994 + S997) replayed on Darpan's sheet days; why Darpan's items never reach a system list; dealer rhythms replayed on the real sales; and what that changes in the S576 cross-check design. Figures only — nothing built, nothing live touched. Data: the 30-Nov nightly copy (finance_nightly.db 03:19) + the 30-Nov code bundle + S556's 25-Nov spine snapshot (the only off-box spine; covers every test day, all ≤ 23-Nov), in the device VM `$HOME/s578`. Scripts and raw outputs: `evidence\` beside this paper.

**Method and its limits.** S556's `replay_s994.py` (the live engine as of each day: its date, its clock, the holds, the order book rolled back) run for every day 02-Oct → 23-Nov, fix OFF (= the OLD carry rule, S576's basis) and fix ON (= CURRENT). Darpan's lines = `order_sheet_line` by `line_date` (16 dates, 275 lines; S576 counted 273 on 15). The shelf the engine reads is the spine's closing carried to the test day (as_on = the day), but the pace's last-sale reads forward (`days_since_sale` negative on October days) — S556's control put this replay at 81 % agreement with the lists actually stored; October days are weaker than November. "Bought" = a purchase bill line (`purchase_line_now`, to 23-Nov) or a later Darpan sheet line within the window; a full 14-day window exists only for days ≤ 09-Nov.

## (a) The current rules on Darpan's sheet days (16 days, Darpan 275 lines)

| | OLD rule (off) | CURRENT (on) |
|---|---|---|
| system lines on those mornings | 582 (36/day) | **444 (28/day, −24 %)** |
| overlap with Darpan's sheet | 131 = 48 % of his lines | 118 = 43 % (13 lines fewer — the carried lines S556 saw) |
| Darpan-only | 144 | 157 |
| system-only | 451 | **326 (−28 %)** |
| system-only bought within 7 days | 166 (37 %) | **149 (46 %)** |
| system-only with a full 14-day window: bought / never | 190 / **94 of 284 (33 % never)** | 162 / **58 of 220 (26 % never)** |
| shared lines, quantity: Darpan higher / equal / lower | 22 / 56 / 53 | 22 / 51 / **45** |
| optional lines (S994) | — | 31, of which 5 on his sheet |

Reading: the current list is a quarter shorter and cleaner (fewer lines nobody buys), at the cost of ~1 of Darpan's lines a day. **The system's quantities still run above Darpan's in 38 % of shared lines** (equal 43 %, below 19 %) — the "usual lot" and the 14-day cover cap push lines up (e.g. BIO D3 MAX: "usual lot 20 strips instead of 10").

Per day (CURRENT): 2026-10-02 sheet 21 / list 29 / both 7 · 10-06 14/29/5 · 10-12 22/25/6 · 10-15 37/29/17 · 10-19 14/27/8 · 10-23 24/30/12 · 10-31 38/34/20 · 11-04 18/27/7 · 11-09 18/35/12 · 11-13 16/29/6 · 11-20 27/27/9 · 11-23 11/26/3 (full table: `evidence\score_a.txt`).

## (b) Darpan's items that NEVER reach a system list: 54 of his 132 distinct items (Oct–Nov)

Probed on each item's first sheet day through the engine's own gates (`evidence\probe_b.txt`):

| why | items | examples |
|---|---|---|
| **the record says the shelf covers it** (order_strips 0) | **32** | KT ROS DT 299 units = 254 days at 02-Oct · PANTOCID DSR · PRETOL-4 (197 u, 145 d) · KETOROL DT (350 u, 107 d) · FLEXURA D (176 u, 81 d) · TRUECEPROL OD (137 u, 64 d) |
| orthotics section — the engine never orders braces | 17 | CAST SHOE, TYNOR WRIST SPLINT, L S BELT, CLAVICLE BRACE, KNEE SUPPORT XL |
| held after "Nahi mila" / stop | 4 | TOLTRIS PLUS (135 sales in 60 d!), DENGEN PLUS, DOLOGESIC SP, VENTORAN SP |
| sold, never bought on a bill → no supplier | 1 | MAGMAG |

So the "58 never listed" are NOT an engine blind spot in the main: 32 are lines where **Darpan and the stock of record disagree** — he ordered what the record held plenty of (26 of them sell 3+ times in 60 d, and most were indeed bought after). Either the record was high (KT ROS DT's known Marg trouble) or Darpan orders by eye. That is the line the cross-check must surface, not hide.

## (c) Fewer orders — dealer rhythms on the real sales (Jun–Nov; measured Aug-01 → Nov-23)

Today: **18.9 dealer bill-days a week** (492 in 26 weeks, 27 dealers). KEDAR 2.2/wk, GUNINA 2.0, SHIVAAZ 2.0 — on every weekday (Fri most). JANTA, MANNAT, L.K., A.A. ~1.2/wk; nine dealers under one bill a month. The engine's own rule table already sets days — KEDAR Mon+Fri, everyone else Mondays (weekly / fortnightly / monthly) — Darpan's hand bills ignore them. Real shelf of record 23-Nov: 315 medicine items, **Rs 2.92 L** at purchase rate.

Simulation (`evidence\sim_c.py`): 177 medicine items with a known dealer, their actual daily sales; on a dealer's day each item is ordered up to (days to the dealer's next day + lead + safety) × its 28-day pace, in packs; a slow item (≤ 1 sale in 30 d) gets one pack only when empty; an item that runs out more than 2 days before the dealer's next day raises an urgent order. Big three = KEDAR, SHIVAAZ, GUNINA; "mid" = 4 dealers with 6+ of our items; "small" = 17.

| rhythm | regular orders/wk | + urgent | lines/wk | avg shelf (Rs) | empty item-days | lost units |
|---|---|---|---|---|---|---|
| D every day, every dealer (control) | 72.8 | 0 | 190 | 90 k | 12 | 14.2 % |
| **A big three 2×/wk (Mon+Thu), mid weekly, small fortnightly — safety 3 d** | 13.6 | 9.6 | 82 | 1.19 L | 149 | 17.4 % |
| A — safety 7 d | 13.6 | 8.0 | 78 | 1.58 L | 108 | 13.2 % |
| A — safety 10 d | 13.4 | 6.8 | 74 | 1.88 L | 96 | 11.3 % |
| **B big three 1×/wk (Mon), mid weekly, small fortnightly — safety 3 d** | 11.1 | 12.8 | 70 | 1.29 L | 122 | 16.2 % |
| B — safety 7 d | 11.1 | 10.7 | 64 | 1.67 L | 105 | 12.8 % |
| B — safety 10 d | 10.8 | 9.1 | 61 | 1.95 L | 95 | 12.2 % |
| C big three 3×/wk, everyone else weekly — safety 3 d | 21.0 | 7.2 | 103 | 1.04 L | 113 | 16.4 % |

Reading the table honestly:
- The lost-units figure is mostly single big bills no pace foresees (even DAILY ordering loses 14 %); compare rhythms on **empty item-days, urgent orders and shelf value**, not on that column.
- **Fewer regular order days alone do not cut dealer contacts**: with safety 3 d, rhythm A's 13.6 regular + 9.6 urgent ≈ today's 18.9 anyway. The shelf runs out between days.
- **Safety stock is the lever.** At safety 7–10 d, rhythm A (big three twice a week) holds a shelf of Rs 1.6–1.9 L (today Rs 2.9 L), ~13–14 regular orders a week plus 7–8 urgent lines, and runs out LESS often than the current daily hand-ordering simulated (empty days 96–108 vs the control's 12 — but the control orders 73 times a week).
- Rhythm B (big three once a week) saves ~2.5 orders a week over A but needs ~1–3 more urgent orders a week to do it — Sunday-to-Monday gaps hurt.
- Slow movers: 80–96 of the lines a week are the ride-along single packs under the slow rule — they never start an order in any rhythm.

Recommendation to put to him: **rhythm A with safety 7 d** (KEDAR / SHIVAAZ / GUNINA on Monday and Thursday; JANTA, MANNAT, L.K., A.A. weekly on Tuesday; the rest fortnightly on Tuesday) — about 14 regular orders a week instead of 19, a shelf about Rs 1.3 L lighter than today, and fewer run-outs than now, with urgent lines for run-outs riding on the next big-three day where the dealer is one of the three. The rule table already carries days per dealer: this is a setting change plus the safety days, not new code — once the cross-check is live and the match bar has earned trust.

## (d) What (a)–(c) change in the S576 cross-check design (D1184)

1. **Orthotics out of the match bar.** 17 of Darpan's 54 "never listed" items are braces the engine excludes by design; scoring them as system misses would make the bar lie. Darpan-only orthotics lines go as they are, unscored.
2. **A Darpan-only line the record says is well covered is a RECOUNT ask, not a silent pass.** 32 items, most selling, where he ordered against a shelf of 60–250 days on the record. The cross-check shows "the record says X days of stock" in grey on such a line and drops the item onto Darpan's next count list (the S958 road) — nobody's order is refused; the stock of record gets corrected or confirmed. That is where the cross-check pays for itself first.
3. **Held items are shown, folded.** A "Nahi mila" hold that Darpan keeps ordering (TOLTRIS PLUS, 135 sales in 60 d) is a stale hold — one folded line "held since dd-mm; Darpan ordered it 3 times since" with a one-tap release; a hold older than 30 days expires on its own.
4. **The review list ("system only") is ~20 lines a day under the current rules; 46 % get bought within a week, 26 % never.** Keep S576 §3 (sold in 30 days on top, slow zero-stock folded, nothing pre-ticked); add the "bought within 7 d after a past list" count per item so the review learns which lines Darpan always ends up buying.
5. **Quantities: order to the dealer's next day, not to a lot.** In shared lines the system is above Darpan 38 % of the time. The cross-check keeps Darpan's quantity (his rule) and shows the system's in grey; for the system's own lines the quantity rule becomes cover to (next order day + lead + safety) rounded to the pack only — no "usual lot" and no month-start stock-up (D1185). The sim's lines above are on that rule.
6. **The rhythm enters the flow.** The 09:00 system list is made on a dealer's day only (the rule table already says which); on other days a Darpan sheet line for a dealer not due shows "KEDAR's next day is Thursday — N days of stock on the record" and goes today only if he keeps it (an empty shelf always goes today). The 13:00 fallback stays as designed.
7. **The match bar scores medicine lines only, per dealer-day, and shows both error kinds**: system-only never bought (over-listing) AND Darpan-only the record said covered (the record or the hand wrong) — month-edge days kept out as he ruled.

## Caveats
- Replay shelf as-of is the spine's closing carried to the day; the S556 control measured 81 % agreement with stored lists in November. The 01-Dec copy will not change these figures materially (no sheet day is after 23-Nov).
- The simulation is one policy on one pace rule (28-day trailing) with no dealer stock-outs, no schemes, no lead variation; its absolute numbers are indicative, the comparison between rhythms is the point.
- Purchase bills in the copy end 23-Nov (Amir's entries lag); "bought after" for the November days is undercounted.

*S578 · Fable 5.1 · counts and item names only; no patient data touched. Build decisions are his (the rhythm, the safety days, the design changes 1–7); the build by Opus (D1185, F-1865 with it).*
