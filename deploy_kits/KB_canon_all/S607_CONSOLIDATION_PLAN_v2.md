# S607 · THE CONSOLIDATION PLAN — v2 (Sanjeevni, 03-Dec-2026) — FINAL (his OK 09:24 IST 03-Dec); supersedes S604_CONSOLIDATION_PLAN

**The owner's words, 02-Dec 19:21–19:46 and 03-Dec 07:29–08:05 IST:** "why the data is still so bad" → "go" (D1232); "as a rename is
effective, why display the old names"; "if amir renames any products, that shd be caught and sorted by system"; "20 character … a suitable
rename is necessary"; "each size was a distinct item in marg always"; "whats the need for repairs of lists before 10th October renames, our
later data settles everything"; "all Marg item names to be present exactly same in our system, for display and reports"; "proceed step wise
… correcting issues from the root of problem … so that once your items in systems get right, the source of truth becomes single, then the
data built on top of it should become error free"; "roll out the plan with maximum diligence … write your complete plan, so you dont stray
again"; "review plan with fable … fresh session" (D1237). **v2 = the S604 plan with the S607 review's four corrections to step 2
(`S607_PLAN_REVIEW.md`); every other line is carried word for word.**

**This document is the plan. Every Sanjeevni session reads it before any build until step 5 is closed. A build that is not a line of this
plan is not started without his word.**

---

## 0 · THE RULES THAT KEEP THE PLAN ON COURSE

1. **Root first.** The order is fixed: items (the spine) → the stock record → the order reader → clean rewrites. Nothing is built on a layer
   whose step is not closed.
2. **No new add-on on top of a file this plan will rewrite.** A fix inside steps 2–5 is made in the clean version of the file, not as one
   more appended wrapper (the S1086 lesson — shelved, never published).
3. **One reader per fact.** Item identity and name: the evidence spine. Stock: the stock of record. An order line's state: the one order
   reader. "The same medicine under two Marg items" (ordering): `med_names`. No page computes its own.
4. **Marg is the truth for names.** Every name on a page or report is the name in Marg's newest full closing, exactly as printed (29
   letters — Marg prints no more in any export, its item list included, checked 03-Dec). The 20-letter sale clip and 27-letter purchase
   clip stay inside the matching, never on a screen.
5. **No history repair before 10-Oct.** Current stock comes from Marg's daily closing and the counts; orders need recent sales, and eight
   clean weeks exist. Before 10-Oct, the renamed sizes read one plain line, never a figure. (657 of the 662 names no longer printed were last
   seen before October — stock-outs and the opening's tail, not renames; nothing is rebuilt for them.)
6. **Nothing unsure is guessed.** Clear one-to-one renames join by themselves; anything else goes to the owner and Amir with the suggested
   answer.
7. **Every step is proven three ways:** on a copy of the data · side by side with the live version (only the intended items may differ;
   the shop's stock total identical) · and by the nightly check reading 0 for what the step covers, after install.
8. **The live system stays standing.** Each step installs by his publish + one server line, with backups and an undo; the old spine is kept
   until the new one has run clean for a week.
9. **His screens:** a mock-up only where a screen he sees changes. Staff screens: actionable lines only.

---

## STEP 1 · THE NIGHTLY CHECK — DONE (S1085, live 02-Dec 19:56)

`/root/finance/data_doctor.py`, 00:20 IST, read only. The 03-Dec run (the yardstick): **ghost rows 5 · double rows 3 · ledger ghosts 10 ·
false carries 11 · unrowed 0 · clipped 0.** Each later step adds its own count to this check and closes only at 0.

---

## STEP 2 · ONE CLEAN ITEM LIST IN THE SPINE (the root) — v2

**2a · Identity.** The **evidence spine** (`spine/spine_build.py`, `spine.db`: `sp_item` keyed by the 20-letter clip, `sp_alias`,
`sp_close_name`) **is the one item list.** Each real Marg item is ONE key (the clip-matching stays). The build adds one derived table,
**`sp_item_current` (key → Marg's current name · packing · the closing that printed it)**: the key's name in the newest full closing; for a key
the newest closing does not print, the last closing that did and its date ("not in Marg since …"). It is written from `sp_close_name` at build
time and touches no figure. Every reader (pages, reports, messages, staff screens) shows that name through **one function,
`current_name(key)`**, and nothing else. Old names and earlier spellings (74 aliases today) stay searchable, never displayed as items of their
own. A size renamed on 10-Oct starts its own ledger on 10-Oct; before it, one plain line.

**2b · Renames caught by the system.** Inside the existing spine run (cron `# S331_SPINE`, every 10 minutes 08–23: evidence → **join** → build),
Marg's closings are read: an old name gone + exactly one new name with the same words, **first printed on or after the old one's last closing
and never printed together in one closing**, the old one counted → **joined by itself**, audited, undoable. A name the rename memory
(`marg_item_rename`) already holds is never re-judged — **the memory wins**. A taken-back join is never re-made.

**2c · The one-time list — ONE list, three lines, to the owner and Amir, each with its suggested answer** (counted 03-Dec on the 01-Dec
closing, 392 names, 392 distinct keys):
- PREDNOSIS 8 (last 07-Oct, 0) → METHYL PREDNOSIS 8 (first 08-Oct): the same item renamed? — suggested: join (nothing moves);
- THIO Q AP TAB (15-Oct → 02-Nov, 12, then gone; med_names holds it as THIO Q AP's partner): merged into THIO Q AP in Marg? — suggested: merged;
- I-FER 500 TAB (one closing only, 28-Oct, 12 — the day VFER → V FER was ticked): a slip corrected the same day? — suggested: nothing.
The three clear re-orderings (ANKLE BINDER FLAMINGO M → M FLAMINGO · TYNOR XL → XL TYNOR · KNEE IMMOBILISER UNISON M → M UNISON) join under 2b
with no question. **20-letter clashes among today's names: 0. Names cut at 29 that hide a size or strength: 0** (4 at 29, every one
recognisable). The lists the S604 plan expected for these two are empty; nothing is asked of Amir for them.

**2d · From then on — the morning flag:** any new unsure rename · any new 20-letter clash between two current names · any new 29-letter name
whose first 20 or 27 letters clash with another — flagged to the owner and Amir the morning after Marg first prints it, with the suggested
fix (≤ 29 letters, no clash at 20 / 27 / 29) — on his console and Amir's screen (Amir's in Hinglish, actionable only). Once Amir renames in
Marg, the next closing confirms it and the line closes by itself.

**2e · Data needed:** none new. The three daily exports (closing, purchase, sale) carry everything; the item list export adds nothing
(it cuts at 29 too).

**2f · The other three registers, settled.** The S229 item spine (`marg_spine.py`: `marg_item` 409 · `marg_item_name` 488, rebuilt
nightly) is **retired to a reader**: `sale_attribution.py` takes its item from `sp_item_current`; the nightly `marg_spine build` is switched
off once sale attribution has matched for a week, its tables kept read-only. The rename memory (`item_alias.py`, 24 ticked) stays the
**input** the spine already reads — a tick is an event, the spine is the state. `med_names.py` stays **ordering knowledge** (two Marg items
that are one medicine; dealers' spellings), never identity.

**Proven by:** a new spine built beside the live one on a copy from the same exports (S1086's `walk_s1086.py` W03–W05, reused as written) —
every key's figure compared, only the three joined keys may differ, **total stock identical** (the VM build of 03-Dec: 01-Dec, 393 keys,
21,022 units). **Nightly-check counts that must read 0:** ghost rows · double rows · ledger ghosts · unrowed · **NEW:** a displayed name that is
not Marg's current name (read from each page's own output) · an unanswered flag older than its morning · a sale line attributed to an item the
spine does not hold (2f).

---

## STEP 3 · ONE CLEAN STOCK RECORD ON THAT ITEM LIST

`stock_record.py` rewritten clean on step 2's items: one row per current Marg item, its figure, its shelf, its waiting deliveries — the
"counted, not printed" rows born from a counter's spelling (today's 5 ghosts) resolved through `current_name`. A gone item at nothing leaves
Stock check; a gone item with stock on the shelf stays, marked. **Stock check, the item ledger, the search box, the Hub and the order list
read only this record.** The item ledger rewritten clean on it (current name only; old names as part of the item's history — today's 10 ledger
ghosts).
**Proven by:** the old and new record side by side on a copy — every agreeing item identical; every page shows the same figure for an item
(a new nightly count: a page figure that differs from the record → 0).

---

## STEP 4 · ONE ORDER READER

One place decides an order line's state — on the way · arrived · short · done · not needed. The carried-forward lines, Darpan's tab, his
purchase pages, the staff duties and the console all read it (today `carry_pass` reads the raw tracker — F-1949).
**Proven by:** false carries 11 → 0; every order page and duty count equal to the reader's on a copy.

---

## STEP 5 · CLEAN REWRITES OF THE MOST-PATCHED FILES

The five files patched most since their last whole write (measured at the start of step 5, from the kit history) rewritten whole on top of
steps 2–4. Each checked side by side with the old one on a copy; live only when they agree on every page and count.

**No new feature until step 5 is closed.** His asks in between are recorded and placed into the step they belong to.

---

## HOW EACH STEP RUNS

1. Analysis on a copy (counts only; no patient data leaves the device VM).
2. A mock-up only if a screen he sees changes.
3. The build in clean files; the walk on a copy, the side-by-side, a control that must go red, mutants killed, a rehearsal.
4. His publish (`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`) + one server line.
5. The next nightly check reads 0 for the step → the step is closed in the records.

## WHAT IS SHELVED

**S1086_ONE_ITEM_LIST** (built 03-Dec, never published): it added wrappers on the files steps 3/5 rewrite and showed old names as gone
entries. Its findings carry into step 2: the three renames (ANKLE BINDER FLAMINGO M → M FLAMINGO · ANKLE BINDER TYNOR XL → XL TYNOR · KNEE
IMMOBILISER UNISON M → M UNISON), the two gone names at nothing (PREDNOSIS 8 · KNEE IMMOBILIZER 14 M TYNOR), and the spine's family rule
(KNEE IMMOBILISER spelled with S belongs with its family). Its walk is reused as step 2's proof harness.

*S607_CONSOLIDATION_PLAN_v2 · 03-Dec-2026 · supersedes S604_CONSOLIDATION_PLAN (03-Dec) and the four-step outline of D1232 (S603). FINAL on his
OK of 09:24 IST 03-Dec-2026; this text governs from then.*
