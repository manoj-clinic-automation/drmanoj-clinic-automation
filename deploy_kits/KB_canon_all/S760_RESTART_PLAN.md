# S760 · THE SYSTEM ORDER'S RESTART — THE PLAN (Sanjeevni, Fable 5.1, 23-Dec-2026, 14:4x IST) — FINAL on his delegation of 14:11 IST

Governs with `S607_CONSOLIDATION_PLAN_v2_1` (written with this paper; v2 + this plan's placings). Evidence: the 23-Dec 03:25 copy of the database and the 23-Dec code bundle, read in the device VM; the 22-Dec system list (11 dealers, 19 medicines, `order_proposal`); the whole item list (`stock_of_record`, 392 names). Nothing here is built; kit numbers are taken as each kit starts, on Opus.

---

## PART A — for Dr Manoj (one page)

**The decision (14:11, yours to me):** plan V2's order holds. The system order is not switched on before step 4 is closed; the variant fault is repaired inside step 5's first clean rewrite, not as one more patch. Nothing you see changes until kit D, which comes with a mock-up first.

**What was wrong on the preview, and why.** Marg has four medicines that exist under two names because the pack changed: LINVIZ 600 (1×10) and LINVIZ 600 6T · ONKET DT (1×10) and ONKET DT 15T · TRAMATEE P TAB and TRAMATEE P TAB 15T · CORCIUM K2 and CORCIUM K2 15T. The ordering engine treats each name as a medicine of its own, so it sees ONKET DT at 0 stock and orders 25 strips while ONKET DT 15T holds 430 tablets, and orders LINVIZ 600 6T at 0 beside LINVIZ 600 at 111 tablets. POWERGESIC 100 and 200 are two strengths, not one medicine: the 100 was ordered on its own sales; the 200 shows no sale under its own name (2 patches left), which is the wrong-strength case of the pack-and-strength rulings, not this fault.

**What you get, in this order**

1. **Kit A — one medicine, several packs** (this week, Opus). The system keeps the four families and learns a new one the morning Amir makes it. The pack bought now (the newest Marg purchase line) is the one ordered; stock, sales and the last purchase are counted across the family in tablets; the old pack sells out by itself and is never ordered. A doubtful pair is asked of you and Amir on the morning card with the suggested answer, as renames are. Two strengths are never joined; both are ordered on their own figures and shown side by side on your section.
2. **Kit B — the order book reads the family** (this week, Opus). ONKET DT ordered and ONKET DT 15T billed reads "came — as the new pack", not "not supplied". (F-2132's order-book half.)
3. **Step 4 closed** when the nightly counts read 0 across the clean nights (kit 9's tidy-up and kit 10 inside it) — about 31-Dec if the nights stay clean.
4. **Kit C — the ordering engine written clean** (step 5's first file, first week of January). The family rule and the on-order rule inside it; LINVIZ (F-2118) and the variant fault (F-2397) closed by it. Proven beside the old engine on seven days of copies: only the family lines may differ.
5. **Kit D — your order section written clean** (second week of January; mock-up for your OK first). The column says "Marg stock"; − / + on every line; your OK or Darpan's sends the final list to reception (as already built); on a day Darpan makes his Marg sheet, the cross-check as built; the preview page folds into the section.
6. **The restart** — one switch, on your word, after one day read side by side (the system's list beside Darpan's sheet).

**What you see change:** kit A — one line on your morning card when a doubtful pair appears; kit D — your section (mock-up first). Nothing else.
**Waiting on you:** nothing now. Later: one look at kit D's mock-up; one word for the restart.

---

## PART B — the builder's detail

### B1 · The family rule (kit A — `med_names.py`, plan v2 rule 0.3's own place; step 2g of v2.1)

- **A family** = names of the item list (`sp_item_current` through `item_name`) equal once the trailing pack word is removed (`15T`, `6T`, `TAB`, `TABS`, `1*N`) and whose `pack` differs; plus the pairs `med_name` (kind marg, state sure/yes) and `pack_link` already hold. A rename-memory pair (`marg_item_rename`) is one item, never a family. Counted 23-Dec: four families; `med_name` holds one of them (LINVIZ), `pack_link` the same one, reversed.
- **Not a family:** names equal but for a number that is a strength (POWERGESIC 100 / 200 PATCH, NEWTEL 40 / 80): two medicines. The strength rule: the differing token is a number with no pack letter after it. A pair the rule cannot settle is **asked**, never guessed (rule 0.6).
- **The current member** = the member with the newest Marg purchase line (`purchase_line`, `cur=1`, max `bill_date`); tie → the member Marg prints with stock. The others are *retired packs*. Today: LINVIZ 600 (21-Dec) over 6T (02-Nov) — `pack_link`'s 17-Oct direction is superseded by the data; ONKET DT 15T (16-Dec) over ONKET DT (01-Dec); TRAMATEE P TAB 15T; CORCIUM K2 15T.
- **The figures across the family, in units (tablets / pieces), never strips:** stock = Σ members (`stock_of_record` units: Marg closing + late bills + shelf), on order = Σ members' open book lines, pace = Σ members' sales (the spine, by key), last purchase / lot = the current member's, else the newest member's converted by pack. The order line = the current member, qty in its packs, rounded up.
- **The ask:** a new family (a new name equal to an old one but for the pack, first printed in a closing) → `med_name` state `ask` with the suggested answer → `questions()` → his console (Needs you) and Amir's morning card (Hinglish in Devanagari), the morning after Marg first prints it, as step 2d's flags. Until answered the members stay separate (today's behaviour) and the system list carries the line "pair not yet answered" on his section only.
- **The nightly count (data_doctor):** `FAMILY_ORDER` — a system-list line on a retired pack → RED; an unanswered family ask older than its morning → AMBER. RED must read 0 before kit C is installed.
- **Readers:** `med_names.family(con, item) -> {members, current, units_by_member}` and `current_of(con, item)`; kit B and kit C read these and nothing else. No page changes but the ask line.

### B2 · Kit B — the book reads the family (`order_book.py`, a step-4 fault repair, before step 4 closes)
- A bill line of a family member is the arrival of an order line of another member of the same family (same dealer, the book's window), reason "came as <current member> (new pack)"; units compared, packs noted (`bill_packs` as 6a). Closes F-2132's order-book half; the engine half is kit C.
- Proof: the S742 bed; ONKET DT line 411 and the 50-strip line of 23-Dec read came; MATCH_AGREE RED 0; 171 pages × 3 logins unchanged but those lines.

### B3 · Step 4's close
Kit 9's tidy-up (K4c-g, F-2398's two lines) and kit 10 (S1033's comparison copy, Darpan's per-line questions retired) as §2B rows 2–3; then ORDER_AGREE, FALSE_CARRY, MATCH_AGREE, FAMILY_ORDER at 0 on consecutive nights (the plan's "at least three" after the last of them) → step 4 CLOSED in the records.

### B4 · Kit C — `order_rules.py` written clean (step 5, file 1)
- **Why this file first (the measure, 23-Dec bundle):** `order_rules.py` 4,496 lines · 41 redefinitions (`# noqa: F811`) · 37 kits; `plan()` defined four times, `_snapshot_inputs` and `_on_order_units` three times. Beside it: `purchase_app.py` 11,097 / 43 / 74 · `darpan_kal.py` 2,715 / 13 / 50 · `stock_watch.py` 3,254 / 8 / 42 · `porders.py` 1,931 / 9 / 39 · `order_sheet.py` 2,661 / 7 / 26 · `order_today.py` 1,751 / 14 / 11. The restart needs `order_rules.py` and his section; the rest of step 5 follows A-D286's list.
- **What the clean file keeps, written once:** the levels model (S644), the pace and lot reads (S470/S593), the on-order from the book (S1157, the one reader), the interim / optional / held sets (S994, S997), the day's edits (S997), the return box not stock (S1053), the arrivals from scans (S1040), the owner's rules and words (S704). **What it gains:** the family read from `med_names` (B1) at `_snapshot_inputs` — stock, pace, on-order and lot per family, the line on the current member. **What it drops:** the four shadowed `plan()`s, the dead first `_snapshot_inputs`, every `_before_s###` chain.
- **Proof (plan v2 §HOW):** the old and the new engine run on the copies of 16–23 Dec (eight days of `order_proposal`), every line equal but the family lines (LINVIZ 6T and ONKET DT gone from the list; their need, if any, on the current member); mutants on each rule; the nightly ORDER counts 0 after install; the walk's expected rows guarded by `later()` (S1559's lesson). Closes F-2397, F-2118.

### B5 · Kit D — his order section written clean (step 5, file 2; mock-up first)
- One clean file for the owner's section of `/finance/porders` (today spread over `order_today.py`'s owner half, `sys_preview.py`, `order_road.py`'s doctor OK): the day's list by dealer, the column **Marg stock** (Marg's closing + "N purchased, Marg entry pending" — S1040's words — + shelf where counted), **− / +** on every line (writes `s997_set_qty`, audited), **OK** (his, two taps, no dialog — D1240's hold lifted by the switch, not by the button), the day's road shown in one line ("Darpan's Marg sheet is in — the cross-check is on his tab" / "no sheet — his OK or yours sends it"), a strength pair side by side with the other strength's stock. The preview page becomes this section while `sysorder.on` is 0 (read-only, the banner), and the section itself when 1; `/finance/porders/system-preview` redirects.
- Darpan's tab: not changed by this kit (S1027 / S1033 / S1505 as built). Reception: not changed.
- Mock-up: one canvas, PC-first, his OK before the kit number is taken.

### B6 · Kit E — the restart
- `sysorder.on` 0 → 1 and `sysorder.push` 0 → 1 by one server line (his), after kit C and kit D are live and one day's list has been read beside Darpan's sheet by the assistant. Undo: the same line back to 0 (`sysorder.s608_hold_was` carries the before-values). D1240's hold ends with it; D1624's both roads are S1027's modes: a Marg-sheet day runs as before with the cross-check, a day without one runs on his or Darpan's OK.

### B7 · Order of work and who
| step | what | on | when (if the nights stay clean) |
|---|---|---|---|
| 1 | 24-Dec: 6b's first morning, S1559's first day (entry point rows 2–3) | Fable / Opus | 24-Dec |
| 2 | kit A (families, the ask, FAMILY_ORDER) | Opus | 24–26 Dec |
| 3 | kit B (the book reads the family) | Opus | with kit A |
| 4 | kit 9 tidy-up · kit 10 · step 4 CLOSED | Opus | by ~31-Dec |
| 5 | kit C (`order_rules.py` clean) | Opus, fresh session | first week of January |
| 6 | mock-up of his section → kit D | Fable (mock-up) · Opus | second week of January |
| 7 | the restart (kit E) | his one line | after kit D, on his word |

### B8 · Faults and decisions to mint at the close (numbers from the board then)
- D: the owner's delegation of 14:11 — the restart's placing under plan V2 is the assistant's call; plan v2.1 written on it.
- D: plan v2.1 FINAL — step 2g (families), step 5's measure and its first two rewrites, the restart as their gate.
- F: F-2397's root — four pack-families in the item list unknown to the engine; `pack_link`'s one row reversed by later purchases (LINVIZ) — repaired by kits A and C.
- F-2132 (order-book half) → kit B; F-2118 → kit C.

*S760_RESTART_PLAN · Sanjeevni · Fable 5.1 · 23-Dec-2026 · FINAL on his delegation; kits A–E taken on Opus one at a time.*
