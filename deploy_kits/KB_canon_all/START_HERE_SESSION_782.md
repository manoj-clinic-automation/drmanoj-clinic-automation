# START HERE — SESSION 782 — the Scan App chat (RESERVED at the S780 close, 26-Dec-2026, morning)

*Written by the Scan App chat's S780 close (Fable 5.1, EOS-light: the stationery review). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_5.md` (§4c: the doctor's open findings for this project first); the close `CLOSE_ROUTINE_v1_1.md`; every kit `BUILD_NORM_v1.md`.*

**Model: OPUS 5.5.**

## 0 · The open

1. **782 is RESERVED** — take it on `board/_numbers` as the first act (a key-only merge; read the counters in the same read, F-2120). A kit take reads `claims` for the number too (F-2417); another chat may have moved D/F/kit since (S781, the parent, was open at this close).
2. Connections · the day page (only when it is not today's) · the canon gate · the last publish landed.
3. **The doctor (D1659):** read the Doctor card's data from his login (`https://followup.dr-manoj.in/finance/console/api/doctor`, rows with project `scan`). At the S780 close its `scan` rows were S3 405s from S768/S778's own GET checks of the save doors — not faults. Never build doctor work. Report a fault as `messages/scanapp_S<session>_to_parent_fault`.
4. **Pins:** CONFIRMED by the 26-Dec bundle (03:25 IST) — `/root/assetapp/stationery.py` 7cc31178 · `stk_numbers.py` 197bdc0a · `stk_history.py` 946268e2 · `stk_give.py` e600fe5b. Nothing of this project is pending. Read the 27-Dec bundle's pins at the open; build on its bytes.
5. Read `https://followup.dr-manoj.in/finance/api/whoami` before every live check (the pane is shared; it was his login all of S780).
6. **His project preferences** (`/projects/…/preferences.md` in memory): scan-app pages in simple English only — staff screens included (F-2443, F-2453); every switch on the one Switches card; pages reached by Go to links.

## 1 · The work — READ `S780_STATIONERY_REVIEW.md` FIRST (canon; also the project's `claude/` doc)

Part 1 is what he was told; part 2 the 37 findings with file:line; part 3 the kits. His words of 07:07 are in it: the short print ranges stand as entered; the Ayushman pad "both — should be in challans"; the statement not now; the clinic receipt book not used (retire).

1. **Kit 1 — the stock counts right** (`stationery.py`, a desk guard in `sorting_desk.py`): F-2446 (NK-side lines of lab-place items counted; ONE `_counted_sql`), F-2448 (a line's ts from the paper's day + the data step re-stamping existing lines; the Ayushman pad's 26-Oct line un-voided), F-2450 (`issue()` refuses counted/numbered; the set editor regular only), A4 (packets of N in the Variety flow), A2 (a listed supplier's bill on the desk not counted / not re-entered), C7 + A9 (orders: the order's own moment; numbered 'came' via the tie; the suggestion from the last challan line), C6 (set issue unique + button guard), C8 (`item_used` widened), C13 (a same-day count replaces). Fold S724's `c2` (S1625's block) in while the file is open.
2. **Kit 2 — the numbers right** (`stk_numbers.py` read whole and consolidated first — 6 patches; `stk_give.py`, `stk_history.py`, the S1214 reader re-bound): F-2447 (in use from finance.db `slip_book`: the current book in use, above = stock, other below = spare), F-2452 (slip state), F-2451 (the tie survives a re-save; ties voided with the line/paper), A10 (print void voids ties + book issues), B3 + B6 (state 'used' / 'spare' honoured; save keeps the spare rule), B4 (give's 'old' from the tie), A6 (pending by sort time), B7 (qty in pieces), B11 (physio spare from physio_session), B5 (the lab's books reach rem / is_low → the order, the tile, the console), B13, B14, B15, B12. Data step: retire "Receipt book — Clinic".
3. **Kit 3 — sets and words** (`stationery.py`): F-2449 (a set move carries its month), F-2453 (`_W` returns EN; OFF_LINE, GINTI_TPL, `issue()`'s errors, the numbers card; DTH in the place words), C9, C10, C11, C12, C15, A7, A8, C17.
4. Then the carried items: the first NK receipt book given (when he switches ON), Sceptre, the drum pack lists, the K-wire stock; `f2237`; `c2b`–`c2h`.

## 2 · Before any kit

- **Read the live rows of what the kit touches from his login before the walk is written** (F-2442, F-2438) — for kit 2 also finance.db's `slip_book` rows (opd 18401–18800 since 15-Dec; xp 1801–2200 since 24-Dec) and a voided slip above MAX, in a made-up finance.db of the live shape.
- Walks run with PIL hidden (`PYTHONPATH=$HOME/nopil`); S778's walks (`walk_s1633.py`, `walk_s1634.py`, `walk_s1635.py`) stay green on a new kit; a walk's new section is wrapped so the control reports red, never crashes.
- The device VM: flask pip-installed under `~/.local` (it can reset); jsdom with `npm install --prefix ~/<scratch>/nm jsdom@24`.
- Build only from bytes this chat placed or read from the bundle. Never `git` in the device shell; `.gitignore` by pathspec. Every kit names `check: <name>` or `check: none — <why>` at the close (v1.1 §2b).

## 3 · The close

EOS / EOS-light → `CLOSE_ROUTINE_v1_1` from the clone, modelled on `03_WORKING_PAPERS\S778\close_parts\mk_close_s778.py` (full EOS) or `S780\close_parts\mk_close_s780.py` (light); one board batch; the publish named as one file.
