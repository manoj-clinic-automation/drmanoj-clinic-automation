# START HERE — SESSION 778 — the Scan App chat (RESERVED at the S768 close, 25-Dec-2026, night)

*Written by the Scan App chat's S768 close (Opus 5.5, full EOS: six kits). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_4.md`; the close `CLOSE_ROUTINE_v1_1.md`; every kit `BUILD_NORM_v1.md`.*

**Model: OPUS 5.5.**

## 0 · The open

1. **778 is RESERVED** — take it on `board/_numbers` as the first act (a key-only merge; read the counters in the same read, F-2120). A kit take reads `claims` for the number too (F-2417).
2. Connections · the day page (only when it is not today's) · the canon gate · the last publish landed.
3. **The doctor (his ruling D1659):** read `messages/parent_to_all_doctor_one_place` and the parent's `DOCTOR_ONE_PLACE_PLAN.md` (in canon once the parent places it; later the Doctor card on his console). Never build doctor work — no checks, watchers, self-repair or review kits. Report a fault as `messages/scanapp_S<session>_to_parent_fault` and carry on. At the close: one board line to the parent naming what the doctor should watch.
4. **Pins:** DECLARED-PENDING to the 26-Dec bundle — `/root/assetapp/stationery.py` 7cc31178 · `/root/assetapp/stk_numbers.py` ab137b9e (new). `ot_count.py` dfe1c309 is in the 25-Dec bundle.
5. Read `https://followup.dr-manoj.in/finance/api/whoami` before every live check (the pane is shared).

## 1 · The state (S768, 25-Dec)

- **Live:** S1596 (the count line's split by expiry, `ots_lot`) · S1625 · S1626 · S1628 (stationery 'Numbers to enter': a numbered line on a sorted paper — Clinic or NK lane — asks its ranges; `stk_numfor`, `stk_numfor_part`) · S1629 (the books that last came) · S1630 (the Booking slip's books left from NK's `lab.db`, mode=ro: a 100-book is out once a number is used, cancelled or the book registered in `lab_book`).
- **`stk_numbers.py`** is this chat's; it re-binds `stationery.s1357_issue_rows` and wraps the views `s568_stock`, `s568_issue`, `s674_sort`. `stationery.py` mounts it LAST (S1625's block before `__main__`).
- **NK's `lab.db` is read-only for us** (`planned_S768_labdb_ro`): numbers only, no patient field.

## 2 · What to do (in this order; anything he reports comes first)

1. **The stationery item history (his 20:54-20:55).** Tap any item's row on `https://followup.dr-manoj.in/scanapp/stationery` → one panel, its whole movement in date order: challan lines received (with the paper), new prints (ranges), issues (where, by whom), counts, the stock after each; numbered items also the books out / last used. **A mock-up first** (his promise); his FINAL is the specification. Read `stationery.py`'s `received_rows`, `stock_book`, `s1214_model`, `s1371_page` and the S674 account rows; build it in `stk_numbers.py` or a new file mounted the same way (decide; say it in one line).
2. **The NK receipt book (F-2439)** — his word: issue from the Stationery page (then the count goes down per book issued), or NK's staff note each receipt number (the NK chat's work; then read it like S1630). Ask once if he has not answered.
3. **F-2405** — his own two portal OT tiles: off or keep (asked at S768's open, no answer). A small kit on the parent's `portal.py` with a PLANNED line first.
4. Carried from S763: Sceptre; the drums' pack pick lists and the K-wire / implant stock against his sheets (the parent's note).
5. Then the S724 plan: `f2237` (27-Dec) · the tidy-ups `c2`–`c2h` (28–31 Dec) from `S724_CLEANUP_BUILD_PLANS.md` (`stationery.py` is c2: fold S1625's block in with it).

## 3 · Before any kit

- Walks run with PIL hidden (`PYTHONPATH=$HOME/nopil`); the walks of S768 (`walk_s1596.py`, `walk_s1625.py` … `walk_s1630.py`) stay green on a new kit; a walk carries every live shape its rows can take (F-2438).
- Build only from bytes this chat placed or read from the bundle. Never `git` in the device shell; `.gitignore` by pathspec.
- The device VM can reset between days: rebuild the stand-in app folder from the newest bundle plus the DECLARED-PENDING files from their kits.

## 4 · The close

EOS / EOS-light → `CLOSE_ROUTINE_v1_1` from the clone, modelled on `03_WORKING_PAPERS\S768\close_parts\mk_close_s768.py`; one board batch; the publish named as one file.
