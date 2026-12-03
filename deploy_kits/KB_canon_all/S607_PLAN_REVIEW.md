# S607 · REVIEW OF THE CONSOLIDATION PLAN (Sanjeevni, Fable 5.1, 03-Dec-2026, 09:0x–09:4x IST)

**What was reviewed:** `S604_CONSOLIDATION_PLAN.md` (FINAL, 03-Dec) against the live code of the 03-Dec bundle, the 03-Dec database copy,
and a spine rebuilt in the device VM from the PC's own Marg archive (`D:\Downloads\margsync\MargArchive`, 470 readings, 107 full closings
31-Mar → 01-Dec; gate passed; stock equal to Marg on every item at the latest checkable closing, 30-Nov). Counts only — nothing built,
nothing live touched, no patient data outside the device VM (D656).

**Verdict in one line:** the plan's order and rules stand; step 2 must be corrected in four places before Opus builds it — it names one item
register where the estate runs **four**, two of its one-time lists are **empty today** and a third is **four lines, not 21**, and its
self-join rule misses the real renames by one day.

---

## 1 · The nightly check — the yardstick, read from the 03-Dec copy

`doctor_run` 1 (00:20:03 IST, 1.5 s, cap 01-Dec): **DOUBLE_ROW 3 · FALSE_CARRY 11 · GHOST_ROW 5 · LEDGER_GHOST 10 · UNROWED 0 · CLIPPED 0** —
exactly the plan's baseline. The 3 double rows are the 3 unticked 10-Oct renames (ANKLE BINDER FLAMINGO M / M FLAMINGO · TYNOR XL / XL TYNOR ·
KNEE IMMOBILISER UNISON M / M UNISON); the 5 ghosts are those 3 old names + PREDNOSIS 8 + KNEE IMMOBILIZER 14 M TYNOR; the 10 ledger ghosts are
9 pre-rename orthotic names of the 09-Oct closing + THIO Q AP TAB (02-Nov).

## 2 · Correction A — there are FOUR item registers, not one (the plan's "the spine" is ambiguous)

| register | file · kit | what it holds today | runs | who reads it |
|---|---|---|---|---|
| **the evidence spine** | `spine/spine_build.py` (S331) — `sp_item`, `sp_alias`, `sp_close_name` in `spine.db` | one key per Marg item = the 20-letter clip; 74 aliases (29 declared · 9 historical · 4 merged · 9 parsed · 1 rename · 22 rename_family); every spelling ever printed as a row | every 10 min 08–23 (cron `# S331_SPINE`) | stock_figure, stock_record, item_ledger, stock_watch, amir_day, order_rules, expiry_watch, loss_piles, stock_statement, marg_billwatch, stock_app |
| **the S229 item spine** | `marg_spine.py` — `marg_item` (409), `marg_item_name` (488), `marg_name_unresolved` (15) | a second canonical-name register, rebuilt nightly (run 290, 02-Dec 23:50) | nightly | `sale_attribution.py` (the sale money per item), `item_alias.py` writes into it |
| **the rename memory** | `item_alias.py` (S404) — `marg_item_rename` (24 ticked, 0 undone) + events | Amir's 22 orthotic renames + VFER → V FER; read by the spine (`rename_aliases`) and by `stock_figure.printed_forms` | on tick | the spine build, stock_figure, stock_record, order_track |
| **the one name list** | `med_names.py` (S628) — `med_name` (5 'marg' pairs, 78 'scan' spellings) | two Marg items that are ONE medicine for ordering (THIO Q AP / THIO Q AP TAB, LINVIZ 600 / 6T) + dealers' printed spellings | learnt at `detect_supplies` | stock_figure.arrival_forms, order_track, purchase pages |

**The call (made, not asked — his 03-Sep rule):** the **evidence spine is THE list.** It is the one the stock truth stands on and the one the
gate proves against Marg every build. Step 2 adds to it one derived table, **`sp_item_current` (k20 → Marg's current name · the closing that
printed it · packing)** — the name of the key in the newest full closing; for a key the newest closing does not print, the last closing that did
and its date ("not in Marg since …"). It is derived at build time from `sp_close_name`; it writes no figure, so the proof "total stock
identical" is automatic (shown in §5). Then: `marg_spine.py`'s register is **retired to a reader** — `sale_attribution.py` takes its item from
`sp_item_current` (one appended read, step 2f) and the nightly `marg_spine build` is switched off once sale attribution has matched for a week;
the rename memory stays as the **input** it already is (a tick is an event, the spine is the state); `med_names` stays as **ordering knowledge**,
never identity (THIO Q AP TAB is a different Marg item that is the same medicine — the plan's rule 3 "one reader per fact" is kept by naming the
fact: identity = spine, same-medicine = med_names).

Without this correction, step 2 "one clean item list" would be closed while two registers still run nightly — the F-1950/F-1951 family would
reopen the first time they disagree.

## 3 · Correction B — the one-time lists, counted on the newest closing (01-Dec, 392 names, 392 distinct keys)

| the plan's list (2c) | the plan assumed | counted today | what it means for the build |
|---|---|---|---|
| clear one-to-one renames not in memory | "S1086 found 3" | **3** — ANKLE BINDER FLAMINGO M → ANKLE BINDER M FLAMINGO · ANKLE BINDER TYNOR XL → ANKLE BINDER XL TYNOR · KNEE IMMOBILISER UNISON M → KNEE IMMOBILISER M UNISON (all: old last printed 10-Oct, new first printed 10-Oct, same words re-ordered) | 2b joins them by itself; nothing to ask |
| unsure renames | "more than one candidate, size sets, changed words" | **3 lines, all small:** PREDNOSIS 8 (last 07-Oct, 0) → METHYL PREDNOSIS 8 (first 08-Oct) — words changed, nothing moves · THIO Q AP TAB (15-Oct → 02-Nov, 12 units, then gone; med_names holds it as THIO Q AP's partner) — merged by Amir? · I-FER 500 TAB (printed in ONE closing, 28-Oct, 12 units, the day VFER → V FER was ticked) — a slip corrected the same day? | one short list to him and Amir, each line with its suggested answer (join / merged / nothing); KNEE IMMOBILIZER 14 M TYNOR (gone 17-Sep at 0) needs no question — it leaves Stock check by rule |
| 20-letter clashes in today's names | "two current Marg items whose first 20 letters are the same" | **0.** Every one of the 392 current names has its own 20-letter key. The spine's "50 families" are historical (pre-10-Oct names and the opening's 03-31 list), not today's shop | the one-time list is EMPTY; the rule lives on only as 2d's morning flag for a NEW clash |
| names cut at 29 | "21 in the closings" | **4 today** (BLING PELVIC XL TRACTION BELT · FINGER EXTENSION SPLINT PERFE · KNEE SUPPORT XXL HINGED UNISO · L S BELT XXXL CONT GRAY UNISO); the size is visible in 3, and FINGER EXTENSION SPLINT PERFE is the only one of its kind (no size hidden). The 21 were counted across every closing since March — 17 of them are gone pre-October names | **0 need a rename today**; 2d's flag catches a new one (a 29-letter name whose first 27 or 20 letters clash) |
| gone names overall | — | 662 of 1,054 names ever printed are not in the newest closing; **657 were last seen before October** (the opening's long tail, stock-outs, discontinued items) | rule 5 ("no history repair before 10-Oct") is right: these are not renames and nothing is rebuilt for them |

So the plan's step 2c shrinks from "lists to the owner and Amir" to **one list of three lines**, and 2d (the standing morning flag) carries the
weight. No screen of his changes shape — the three lines ride the existing Needs-you / console pattern — **no mock-up needed**.

## 4 · Correction C — the self-join rule (2b) as written would miss all three real renames

2b: "an old name gone + exactly one new name with the same words (first printed **after** the old one's last)". On 10-Oct Marg exported twice
(09:xx and the rename-day re-export): the old name's **last** closing and the new name's **first** closing carry the **same date**. The rule must
read **"first printed on or after the old one's last, and never together in one closing"**. The "same words" test is right for these three
(re-orderings) and correctly leaves the abbreviations (SHOULDER IMMOBILISE UNISON L → SHOULDER IMMOB L UNISON, TYNOR WRIST SPLINT … → TYNOR WRIST
SPL …) to the memory / the list — those 22 are already ticked. Add: **a join is never made across a name that the memory already holds** (the
memory wins), and the 10-minute cadence is not a new cron — the join step **rides the existing `# S331_SPINE` run** (evidence → join → build).

## 5 · The proof the plan asks for — already in hand

The spine rebuilt in the VM from the PC archive in 4 s: newest closing **01-Dec, 393 keys, 21,022 units** (the closing's own printed figure
22,010 on 392 names — packs vs Marg's unit, as the spine has always kept it). Adding `sp_item_current` touches no `sp_move`, `sp_close` or
`sp_check` row, so the before/after totals are equal by construction; the three joins move the old keys' histories under the new keys — the old
keys hold **nothing** at the newest closing (not printed since 10-Oct), the new keys already carry Marg's figure (XL TYNOR 2 · M FLAMINGO 0 ·
M UNISON 0) — the shop total is unchanged. S1086's walk (`03_WORKING_PAPERS\S604\S1086\walk_s1086.py`, W03–W05: "a join moves no stock",
"every sale, purchase and opening the same on both spines") is the right harness and is reused as written; the VM build above is its W03.

## 6 · Where a name on a screen comes from today (F-1960, for step 2's build list)

- **Marg's current name already:** the stock of record's printed rows (`sp_close_name` of the cap closing — 397 rows), the Stock list page and the
  Hub's stock lines (they read the record), the Expiry watch (Marg's own batch export).
- **the counter's / the sheet's spelling:** the record's "counted, not printed" rows (the 5 ghosts come from here), Darpan's and Amir's lists
  where a line is born from a count or a shelf answer.
- **any spelling the spine ever saw:** the item ledger (`sp_item … ORDER BY last_seen DESC` — right for a live item, shows a gone name as current:
  the 10 ledger ghosts), the search box (`sp_item LIKE` — returns old spellings as hits), `stock_watch` (7 reads), `amir_day` (3), `loss_piles`,
  `stock_statement`, `marg_billwatch`.
- **a bill's or an order's text:** the purchase pages (27-letter purchase clip, dealers' scan spellings via med_names 'scan'), the order tracker
  (`order_track` through `printed_forms`), the arrival lines on his Hub.
Step 2's build routes every bullet but the first through **one reader, `current_name(k20)`**, and the nightly count "a displayed name that is not
Marg's current name" is taken from each page's own output, not from the tables.

## 7 · What stands unchanged

Rules 0.1–0.9 · step 1 (done) · step 3 (one record on the list — the counted-name rows are its first fix) · step 4 (one order reader; F-1949's
11 false carries are the yardstick) · step 5 · "no new feature until step 5" · the shelved S1086 and its findings · the proof-three-ways rule.

## 8 · The plan after this review — `S607_CONSOLIDATION_PLAN_v2.md` (FINAL on his word)

Step 2 re-written as 2a identity + `sp_item_current` · 2b the self-join (on-or-after, memory wins, rides the spine run) · 2c ONE list of three
lines · 2d the morning flag (new unsure rename · new 20-letter clash · new 29-letter name with a 20/27 clash) · 2e no new data · **2f the S229
register retired to a reader (sale_attribution on the spine), `med_names` named as ordering knowledge, the rename memory as the spine's input.**
Everything else carried word for word.

**Stops here for his word.** Nothing built. Next session (Opus): step 2 on plan v2 — the build is smaller than S604 expected.

*S607_PLAN_REVIEW · Sanjeevni · 03-Dec-2026 · inputs: the 03-Dec bundle, finance_nightly 03-Dec, MargArchive on the PC, `03_WORKING_PAPERS\S604\S1086\`.*
