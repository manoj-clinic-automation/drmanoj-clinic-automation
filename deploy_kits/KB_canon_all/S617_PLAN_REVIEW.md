# S617 · REVIEW OF THE BILL-NAME MAP PLAN (S613 Part B) — and Part B v2

*Sanjeevni chat, session 617 (Fable 5.1), 05-Dec-2026 22:5x → 23:4x IST. Read on the 05-Dec 03:27 database copy and the 05-Dec code bundle in the device VM (D656); counts only. Nothing built. For his OK; the build is Opus's.*

## The short of it (for him)

1. **The map already exists.** Since 03-Oct the pharmacy has been learning each dealer's printed medicine names against Marg's items (`s454_item_name`: **119 names, 18 dealers, 0 conflicts, none struck**). `VOLITRA APS SPRAY 1'S` was learnt on 03-Oct and `JAKMAC 5MG TAB` on 24-Oct — the very two spellings that broke the order book this week. **The fault is not a missing map; it is that only one reader (the Sarvam bill check) reads it.** The order book, the order tracker and the "arrived, Marg entry pending" list each match names their own way and never look.
2. **So the plan changes shape:** no new table beside the old one — the existing map becomes THE map (widened, keyed by the item list, with a certainty), and one reader `item_name.of_bill_line()` is put in front of it; every matcher moves to that reader. Same result as S613's Part B, one table fewer, three months of learnt names kept.
3. **The learner is about to go quiet.** It runs only inside the "Sarvam trial", whose end date (`purchase.sarvam_trial_until`) was **02-Dec-2026**. From 03-Dec names are learnt only when he opens two pages by hand. It must ride the nightly rematch instead.
4. **The numbers say the plan is worth it:** of the lines the bill check read on October–November papers, **92–94 % pair with Marg's line** by the check's own rule; a one-time backfill learns about **90 more spellings**; what would be left for Amir is about **10 unsure lines a month — roughly one per visit**.
5. Nothing in Part B breaks plan v2's rules 0.1–0.9 or A-D211/212/216/217/218, once the map is keyed by the item list (A-D212) and no second table is added (0.2, A-D211).

## C1 · What the data says

| question | answer | where it comes from |
|---|---|---|
| Linked papers (scan ↔ Marg bill) | Sep 69 of 88 · **Oct 81 of 82 · Nov 77 of 77** | `purchase_scan_link` vs `purchase_bill` |
| Lines the bill check read, and paired at ≥ 0.9 | Sep 98 of 166 (59 %) · **Oct 151 of 170 (89 %) · Nov 157 of 167 (94 %)** | `purchase_sarvam_check.detail` |
| Marg lines per linked bill | ~2.2 (Oct 164 lines / 81 bills; Nov 168 / 77) — ambiguity inside one bill is low | `purchase_line` (ITEMWISE, current export) |
| Distinct (dealer, printed spelling) seen Oct–Nov | 171; **in the learnt map 55**; pairable now but never learnt **91**; left unsure ~25 | `s454_item_name` vs the check's detail |
| Conflicts (one spelling learnt as two items) | **0** of 184 pairs across all months | the check's own pairs |
| Dealers bought from Oct–Nov with no learnt name yet | 5 of 23: Bass, Daanshi, Ravi Medical, Saisun, Singhal | `s454_item_name` |
| Amir's *unsure* lines per month after the backfill | ~10 (November's unpaired lines) ≈ 1 per visit | the check's detail, Nov |
| Distinct items bought Oct–Nov | 153; 149 of them appear on linked papers | `purchase_line` |

**Why the learner missed VOLITRA/JAKMAC's lesson for the book:** `item_check.learn()` learns a pair only from a VERIFIED paper whose read lines are as many as Marg's lines (S454 11.2). It did learn both spellings — and nothing but `purchase_app._s446_compare_one` ever asks it.

## C1 · The readers that match on their own (A6 completed)

Read from the 05-Dec bundle, `/root/finance`:

| reader | what it matches | how | reads the learnt map? |
|---|---|---|---|
| `order_book.near()` + `med_names.loose()` | a paper's line ↔ an order line | its own size list, `difflib` ≥ 0.9 | **no** (this week's fault) |
| `order_track.name_score / _name_score_s619` (+ S1082's strength rule) | a paper's line ↔ an order line | `difflib`, strict number rule | **no** |
| `provisional_s781.pair_lines()` | a paper's line ↔ Marg's line (the "arrived, Marg entry pending" list; also read by `stock_figure`, `item_ledger`, `hub_panels`, `order_flow`, `purchase_month_line`, `scan_ask`) | hints from the bill check's detail, else `difflib` ≥ 0.6 | only second-hand |
| `purchase_app._s446_compare_one` (the Sarvam bill check) | a paper's line ↔ Marg's line | learnt names first, then `difflib` | **yes** (the only one) |
| `item_check.pairs_of / names_akin` | the learner itself | quantity + rate unique on the bill, name akin ≥ 0.4 | writes it |
| the book's flag, "no sale in 28 days" | the printed spelling ↔ Marg's sales | string lookup | no (F-1982) |
| `order_kc._norm`, `hub_panels._norm`, `order_flow._norm`, `marg_right._norm` | Marg name ↔ Marg name | their own fold | not the map's business — but outside `current_name()` (A-D212), as are 24 pharmacy modules today (only `item_ledger`, `stock_record`, `order_book`, `sale_attribution`, `data_doctor`, `marg_spine` read `item_name`) |

So A6's "no map" row is wrong, and A6's list of guessers missed `provisional_s781.pair_lines` (which feeds the stock record's "purchased, Marg entry pending" figure) and the learner's own `names_akin`.

## PART B v2 — the corrections (what changes against S613's B1–B10)

- **B1 → one map = the existing `s454_item_name`, widened in place** (plan v2 rule 0.2: no second table for the same fact): add `item_key` (the evidence spine's key, resolved from `marg_item` through `item_name.key_of`), `certainty` (known · likely · unsure), `source` (marg-pair · amir-tap · backfill), `times_seen`, `first/last_seen`; keep the S488 strike table and his strike door. **One reader** `item_name.of_bill_line(dealer, printed) → (item_key, certainty)`; nothing else decides a paper line's item (A-D218). Every name shown through `current_name(item_key)` (A-D212) — so a Marg rename never strands a learnt spelling.
- **B2 stands, with the learner's gate widened:** S454's "as many lines as Marg's" becomes S613's one-to-one pairing on the bill (quantity + free, rate, order, name-akin), kept only when unique. **And the learner leaves the trial:** it rides the nightly `purchase_app.py rematch` (23:59) and the purchase push, not `purchase.sarvam_trial_until` (expired 02-Dec).
- **B3, B4, B6, B7 stand as written.** B4's "likely never closes a line" is A-D218 already.
- **B5 — the readers to move, named:** `order_book.near()` (retire), `order_track.match_lines` (retire the name score; S1082 folds in), `provisional_s781.pair_lines` (hints → the reader), the flag's no-sale lookup (by item_key), `purchase_app._s446_compare_one` (through the reader, not its own copy). `item_check.pairs_of` stays as the learner's pairing rule.
- **B8 — backfill from every linked paper since 10-Oct** (rule 0.5): expected ≈ 90 new spellings; nightly counts BILL_NAME_UNSURE and MAP_CONFLICT added to `data_doctor` (today's conflicts 0).
- **B9 — where it sits:** before K4b, as S613 says; it is step 2 part C (names) and touches no file step 5 rewrites except by reading it (A-D211). The order book and `item_name.py` are new, clean files — the right home.
- **B10 stands;** `assets.db` read only; nothing of the Scan App's changed (owner line on the board, `coord_S617_owners`).

**Proof at build (unchanged in kind):** replay on the 05-Dec copy — o136/o137 read "came"; the 14 false flags gone, the 5 real kept; the backfill count and the first week's BILL_NAME_UNSURE under 15.

*S617_PLAN_REVIEW · Sanjeevni · Fable 5.1 · 05-Dec-2026. Supersedes S613 Part B as the text for his OK; S613 Part A stands.*
