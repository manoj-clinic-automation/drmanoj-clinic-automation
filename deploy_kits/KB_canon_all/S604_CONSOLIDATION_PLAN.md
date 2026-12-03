# S604 · THE CONSOLIDATION PLAN — FINAL (Sanjeevni, 03-Dec-2026)

**The owner's words, 02-Dec 19:21–19:46 and 03-Dec 07:29–07:55 IST:** "why the data is still so bad" → "go" (D1232); "as a rename is
effective, why display the old names"; "if amir renames any products, that shd be caught and sorted by system"; "20 character … a suitable
rename is necessary"; "each size was a distinct item in marg always"; "whats the need for repairs of lists before 10th October renames, our
later data settles everything"; "all Marg item names to be present exactly same in our system, for display and reports"; "proceed step wise
… correcting issues from the root of problem … so that once your items in systems get right, the source of truth becomes single, then the
data built on top of it should become error free"; "roll out the plan with maximum diligence … write your complete plan, so you dont stray
again".

**This document is the plan. Every Sanjeevni session reads it before any build until step 5 is closed. A build that is not a line of this
plan is not started without his word.**

---

## 0 · THE RULES THAT KEEP THE PLAN ON COURSE

1. **Root first.** The order is fixed: items (the spine) → the stock record → the order reader → clean rewrites. Nothing is built on a layer
   whose step is not closed.
2. **No new add-on on top of a file this plan will rewrite.** A fix inside steps 2–5 is made in the clean version of the file, not as one
   more appended wrapper (the S1086 lesson — shelved, never published).
3. **One reader per fact.** Item identity and name: the spine. Stock: the stock of record. An order line's state: the one order reader. No
   page computes its own.
4. **Marg is the truth for names.** Every name on a page or report is the name in Marg's newest full closing, exactly as printed (29
   letters — Marg prints no more in any export, its item list included, checked 03-Dec). The 20-letter sale clip and 27-letter purchase
   clip stay inside the matching, never on a screen.
5. **No history repair before 10-Oct.** Current stock comes from Marg's daily closing and the counts; orders need recent sales, and eight
   clean weeks exist. Before 10-Oct, the renamed sizes read one plain line, never a figure.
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

## STEP 2 · ONE CLEAN ITEM LIST IN THE SPINE (the root)

**2a · Identity.** Each real Marg item is ONE spine item, keyed internally as today (the clip-matching stays), carrying **its current Marg
name** from the newest full closing. Every reader (pages, reports, messages, staff screens) shows that name and nothing else. Old names and
earlier spellings (LINVIZ / ZZLINVIZ, LEUKOCRAPE / LEUKOCREPE, VFER / V FER, VINTAZ P 4500 INJ …, about 70 today) become aliases of the item:
searchable, never displayed as items of their own. A size renamed on 10-Oct starts its own ledger on 10-Oct; before it, one plain line.

**2b · Renames caught by the system.** Every 10 minutes Marg's closings are read: an old name gone + exactly one new name with the same
words (first printed after the old one's last), the old one counted → **joined by itself**, audited, undoable. A taken-back join is never
re-made.

**2c · The one-time lists — to the owner and Amir, each line with its suggested fix:**
- unsure renames (more than one candidate, a size set, a name with changed words, a strip-size change that made a new item);
- **20-letter clashes in today's names** — two current Marg items whose first 20 letters are the same (the sale export cannot tell them
  apart) → a suggested new name for one of them, ≤ 29 letters, no clash at 20 / 27 / 29;
- **names cut at 29** (21 in the closings) — where the cut hides the size or the strength, a suggested shorter name.
Once Amir renames in Marg, the next closing confirms it and the line closes by itself.

**2d · From then on:** any new unsure rename or clash is flagged to the owner and Amir the morning after Marg first prints it, with the
suggested fix — on his console and Amir's screen (Amir's in Hinglish, actionable only).

**2e · Data needed:** none new. The three daily exports (closing, purchase, sale) carry everything; the item list export adds nothing
(it cuts at 29 too).

**Proven by:** a new spine built beside the live one on a copy from the same exports — every item's figure compared, only joined items may
differ, total stock identical. **Nightly-check counts that must read 0:** ghost rows · double rows · ledger ghosts · unrowed · **NEW:** a
displayed name that is not Marg's current name · an unanswered 20-letter clash older than its flag.

---

## STEP 3 · ONE CLEAN STOCK RECORD ON THAT ITEM LIST

`stock_record.py` rewritten clean on step 2's items: one row per current Marg item, its figure, its shelf, its waiting deliveries. A gone
item at nothing leaves Stock check; a gone item with stock on the shelf stays, marked. **Stock check, the item ledger, the search box, the
Hub and the order list read only this record.** The item ledger rewritten clean on it (current name only; old names as part of the item's
history).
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
(KNEE IMMOBILISER spelled with S belongs with its family).

*S604_CONSOLIDATION_PLAN · 03-Dec-2026 · supersedes the four-step outline of D1232 (S603).*
