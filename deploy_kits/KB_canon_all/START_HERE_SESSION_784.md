# START HERE — SESSION 784 — the Scan App chat (RESERVED at the S782 close, 26-Dec-2026, morning)

*Written by the Scan App chat's S782 close (Opus 5.5, full EOS: kit 1 of the stationery review installed). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_5.md`; the close `CLOSE_ROUTINE_v1_1.md`; every kit `BUILD_NORM_v1.md`.*

**Model: OPUS 5.5.**

## 0 · The open

1. **784 is RESERVED** — take it on `board/_numbers` as the first act (key-only merge; read the counters in the same read). A kit take re-reads the document if a pinned write is refused (other chats write often).
2. Connections · the day page (only when not today's, or after a publish) · the canon gate · the last publish landed.
3. **The doctor (D1659):** `https://followup.dr-manoj.in/finance/console/api/doctor`, rows of project `scan`. Never build doctor work.
4. **Pins:** `stationery.py` daae6711 · NEW `stk_counts.py` 55180949 DECLARED-PENDING to the **27-Dec bundle** — confirm them at the open; `stk_numbers.py` 197bdc0a · `stk_history.py` 946268e2 · `stk_give.py` e600fe5b · `staff_jobs.py` 62747d09. Build on the newest bundle's bytes.
5. `https://followup.dr-manoj.in/finance/api/whoami` before every live check.
6. His project preferences: scan-app pages in simple English only, staff screens included; every switch on the one Switches card.

## 1 · The work — `S780_STATIONERY_REVIEW.md` part 3 (canon)

1. **Kit 2 — the numbers right.** `stk_numbers.py` read WHOLE and consolidated first (6 patches). **F-2447 / the parent's F-2370 (messages/parent_S781_to_scanapp_slip_book):** the parent's S1644 (live 26-Dec 07:45) keys every slip by its book — `slip.book_id`, table `slip_book_log(id, series, first_no, last_no, start_no, began_day, ended_day, …)`, `slip_book.book_id` = the book in use; unique (series, book_id, slip_no). So 'in use' = `MAX(slip_no) WHERE series=? AND book_id=(SELECT book_id FROM slip_book WHERE series=?)` (state ok/missing — F-2452); a print's used count = slips whose `book_id` is a `slip_book_log` book overlapping the print's range. The reader is `stationery.s1214_slips` / `s1260_books` / `s1260_used_in` — re-bind them from `stk_counts.py` or a new module mounted after it (stationery.py's `c2` fold is S724's slot, not here). Then F-2451 (the tie survives a re-save), A10, B3+B6, B4, A6, B7, B11, B5, B13, B14, B15, B12; data step: retire "Receipt book — Clinic". Reply to the parent on the board when built.
2. **Kit 3 — sets and words** (F-2449, F-2453, C9–C12, C15, A7, A8, C17).
3. Then: the first NK receipt book given when he switches ON; Sceptre, the drum pack lists, the K-wire stock; `f2237`; `c2b`–`c2h` (S724).

## 2 · Before any kit

- Read the live rows from his login first (F-2442, F-2438): for kit 2 the finance.db `slip_book` / `slip_book_log` rows and the slips' `book_id` through the parent's pages read-only; walk on a made-up finance.db of S1644's shape (two books in one series, a recycled range, a voided slip above MAX).
- S1642's walk (`deploy_kits/S1642_STATIONERY_COUNTS_RIGHT/walk_s1642.py`) and S778's walks stay green on a new kit. Walks run with flask under `~/.local` in the device VM (`pip install --user flask`).
- Never `git` in the device shell; `.gitignore` by pathspec; `check: <name>` or `check: none — <why>` for every kit.

## 3 · The close

EOS / EOS-light → `CLOSE_ROUTINE_v1_1`, modelled on `03_WORKING_PAPERS\S782\close_parts\mk_close_s782.py`.
