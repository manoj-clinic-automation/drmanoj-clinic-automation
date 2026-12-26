# START HERE — SESSION 780 — the Scan App chat (RESERVED at the S778 close, 26-Dec-2026, morning)

*Written by the Scan App chat's S778 close (Opus 5.5, full EOS: three kits). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_5.md` (§4c: the doctor's open findings for this project first); the close `CLOSE_ROUTINE_v1_1.md`; every kit `BUILD_NORM_v1.md`.*

**Model: OPUS 5.5.**

## 0 · The open

1. **780 is RESERVED** — take it on `board/_numbers` as the first act (a key-only merge; read the counters in the same read, F-2120). A kit take reads `claims` for the number too (F-2417); another chat may have moved D/F/kit since (S779, the parent, was open at this close).
2. Connections · the day page (only when it is not today's) · the canon gate · the last publish landed.
3. **The doctor (D1659):** read the Doctor card's data from his login (`https://followup.dr-manoj.in/finance/console/api/doctor`, rows with project `scan`). Never build doctor work. Report a fault as `messages/scanapp_S<session>_to_parent_fault`.
4. **Pins:** CONFIRMED by the 26-Dec bundle (03:25 IST) — `/root/assetapp/stationery.py` 7cc31178 · `stk_numbers.py` 197bdc0a · `stk_history.py` 946268e2 · `stk_give.py` e600fe5b. Nothing of this project is pending.
5. Read `https://followup.dr-manoj.in/finance/api/whoami` before every live check (the pane is shared; it was his login all of S778).
6. **His project preferences** (`/projects/…/preferences.md` in memory): scan-app pages in simple English only — staff screens included (F-2443); mock-ups short and plain; every switch on the one Switches card; pages reached by Go to links, no home tiles.

## 1 · The state (S778, 25/26-Dec)

- **Live:** S1633 — tap an item's name on `https://followup.dr-manoj.in/scanapp/stationery` (and Stationery diya for who may sort) → its whole history (`stk_history.py`, GET `/stationery/history/<id>`, read only). S1634 + S1635 — the NK receipt book given book by book (`stk_give.py`; table `stk_book_issue`; switch `stationery.give_books` **OFF** — his tap when the old NK book runs out); giving starts at 10301 (setting `stationery.give_from.<item>`, written once at the scan app's start); 9201 – 10300 counted as used.
- `stk_numbers.py` mounts `stk_history.py` then `stk_give.py` (one guarded line each, at the end of `mount`); `stationery.py` mounts `stk_numbers.py` LAST. `stk_give` re-binds `stationery.s1357_issue_rows` after `stk_numbers` does.
- The mock-up canvas: https://claude.ai/artifact/LD8NphGgkXp6KxqeV9ywJW (v2 FINAL + the receipt-book board).

## 2 · What to do (in this order; anything he reports comes first)

1. When he switches giving ON: read from his login that the button offers 10301 – 10400 on Stationery diya and the first book given appears in the history.
2. Carried from S763: Sceptre; the drums' pack pick lists and the K-wire / implant stock against his sheets (the parent's note).
3. Then the S724 plan: `f2237` (27-Dec) · the tidy-ups `c2`–`c2h` (28–31 Dec) from `S724_CLEANUP_BUILD_PLANS.md` (`stationery.py` is c2: fold S1625's block in with it). **`stk_numbers.py` has 6 patches since its build — read it whole and consolidate before the next kit on it** (the drift line).

## 3 · Before any kit

- **Read the live rows of what the kit touches from his login before the walk is written** (F-2442, F-2438): the walk carries every live shape, old data included.
- Walks run with PIL hidden (`PYTHONPATH=$HOME/nopil`); the walks of S778 (`walk_s1633.py`, `walk_s1634.py`, `walk_s1635.py` — each later one carries the earlier) stay green on a new kit; a walk's new section is wrapped so the control reports red, never crashes (the installer needs its FAILS line).
- The device VM: flask is pip-installed under `~/.local` (it can reset); jsdom under `~/s778/nm` (removed at the close: reinstall with `npm install --prefix ~/<scratch>/nm jsdom@24`).
- Build only from bytes this chat placed or read from the bundle. Never `git` in the device shell; `.gitignore` by pathspec.

## 4 · The close

EOS / EOS-light → `CLOSE_ROUTINE_v1_1` from the clone, modelled on `03_WORKING_PAPERS\S778\close_parts\mk_close_s778.py`; one board batch; the publish named as one file.
