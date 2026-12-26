# S1644_SLIP_BOOK_KEY — the parent, S781, 26-Dec-2026 (D3b · F-2365 · AF-50 · the plan `S774_D3B_SLIP_BOOK_KEY_PLAN.md`)

**The fault.** The printer re-started the OPD book at 18401 on 15-Dec; the old numbering ran 19378 → 20400 (Sep–15-Dec). A live slip was keyed by (series, number) whatever its book, so the day the new numbering reaches 19378 (about Feb–Mar 2027) Shavez's save is refused with an old September slip's day, `next_no` answers the old run's numbers, and without that check the database's own index refuses it.

**The fix — a slip is keyed by (series, book, number).**

| file | from | to |
|---|---|---|
| `/root/finance/slip_log.py` | b1b50354 | see TO_PINS — `slip_book_log` (one row per book ever), `slip.book_id`, `slip_book.book_id` (the pointer), the unique index `slip_live_no_book (series, book_id, slip_no)` replacing `slip_live_no`; the backfill once inside `ensure()` under `BEGIN IMMEDIATE` (the book in use from its first slip; one row for "the numbering before"); `book_for()`; `next_no`, `_live`, `log_slip` (+ its gap rows), `_s917_later_check`, `renumber_slip` keyed; `set_book` opens a new book row (`new_book()`; the same range again only moves its start). A failure to make the key is rolled back whole and said in the log; the slips still save. |
| `/root/finance/slip_lookup.py` | 6b83f0b3 (S1638) | see TO_PINS — the day's books read from `book_id`; a number checked only against its own book; S1430's and S1638's rules stay for a copy without books. |

No screen changes: the set-book form is the same three numbers; the day statement reads as before (all 81 days of the 26-Dec copy byte for byte).

**The install** copies `finance.db` whole first (`finance.db.bak_S1644`, integrity read back), places both files, runs the migration once on his line, then restarts clinic-finance. **Undo** puts both files back; the new columns stay (the old code reads them as before and makes its old key again at its first start) — refused once a number lives in two books.

**Walk** `walk_s1644.py` on a copy of finance.db: 26/26 — the CONTROL (the live file refuses 19378 with "19-Sep ki"; the live index raises `IntegrityError`; `next_no` None), the migration (4 books, every row with its book, the keyed index, 81 days' statements equal), idempotent, 19378 saved in a new book with its 176 gap rows inside it, the same number twice refused with today's day, an old-run number rewritten for its own old day goes into the old book and opens no gap, renumber inside the book, the X-ray book untouched; two mutants red. The live files as new: red. Rehearsal (`rehearse_s1644.sh`): dry · install · again · undo · undo refused after a recycled number · red at 4 · red at 5 · drift · a Traceback · from /tmp; and the undo-then-reinstall case (rows the old code wrote meanwhile join the book in use).

**check:** none new in this kit — the doctor's `slips-book` check (every live slip has a book; the current book's next number inside its range; one open book a series) is the next doctor kit. **TO THE SCAN APP:** `stationery.py`'s *In use now* should read `slip_book.book_id` and `MAX(slip_no) WHERE series=? AND book_id=?` (F-2370).

Install: `publish S1644`, or after the double-click of `PUBLISH_ALL.bat`:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1644_SLIP_BOOK_KEY/install_S1644_SLIP_BOOK_KEY.sh`
