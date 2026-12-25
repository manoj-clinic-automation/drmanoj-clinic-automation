# D3b — THE SLIP'S KEY GAINS ITS BOOK — the plan (the parent, S774, Fable 5.1, 25-Dec-2026)

*F-2365 / AF-50 (the parent's, OPEN): a plan, not a build. Built on **Opus before February 2027** (D1597) as one kit on the newest bundle's bytes: `/root/finance/slip_log.py` **b1b50354** · `/root/finance/slip_lookup.py` **acd7b14d** (both CONFIRMED by the 25-Dec bundle). The Scan App's `/root/assetapp/stationery.py` **ff8f3bdd** (F-2370) is told, not touched. Read with F-2365's and F-2270's lines in the Fault Register; S1430 (`_runs`, CARRY_MAX), S654 (D789, the previous book's numbers stay valid), S917 (the later-day check), S912 (radd on an old day).*

## 1 · The fault, measured on the 25-Dec database copy (no patient data)

- The OPD book was **re-started by the printer** on 15-Dec-2026: the old numbering ran **19378 → 20400** (Sep–15-Dec, 1,014 live rows); the new pad is **18401–18800** (`slip_book`: first 18401, last 18800, start 18401, set by Shavez 15-Dec 13:27; `prev` 20001–20400). On 24-Dec the book stood at **18509**, ~13 slips a working day.
- The X-ray & Proc book is **1801–2200** (set 24-Dec 19:22; the old run 1129 → 1800). No collision in sight there unless the printer re-starts it too.
- The key of a live slip is **`slip_live_no ON slip(series, slip_no) WHERE state<>'void'`** — one number, one row, **whatever the book**. So when the new numbering reaches **19378** the save of that parchi hits a row of the old run:
  - `write_slip` → `_live(con, series, 19378)` finds the Sep row → *"Parchi 19378 pehle se likhi hai — 23 Sep ki, ID …"* (a refusal with a wrong reason; Shavez cannot save the day's parchi) — and if that check were loosened, the **INSERT raises `IntegrityError`** on the index (the 500 F-2365 names).
  - `next_no` reads `MAX(slip_no) BETWEEN first_no AND last_no` of the current book — on a pad **19201–19600** it answers 19600 (the old run's) → `next` = None (*"the book has run out"*) on its first day.
  - `slip_lookup.book_check`'s `seen` reads `slip_no BETWEEN start AND last` **across all books** → the old run's rows are read as today's, every number "written" or "cancelled" by a row three months old; S1430's `_runs` still splits the day's books by a number jump (> CARRY_MAX = 50), a heuristic that has no book to ask.
  - The Scan App's `stationery.py` *In use now* reads `MAX(slip_no) WHERE series=?` (→ 20400 forever) and counts a print's range by `slip_no BETWEEN a AND b` across all books (F-2370).
- **When:** 18800 is reached about **20-Jan-2027**; if the pads after it are 18801–19200 and 19201–19600, number **19378 falls in late February / early March 2027**. A pad printed with any other range moves the date; the fault is the key, not the date.

## 2 · The decision (one line, D1664's design call)

**A slip is keyed by (series, book, number).** Every slip row gets `book_id` — the row of the book it was written in; the unique index becomes `(series, book_id, slip_no) WHERE state<>'void'`; every reader that looks a number up asks "in which book"; the day's books are read from `book_id`, never guessed from a jump. The owner's screens do not change; the set-book form he and Shavez already use is the only door that makes a book.

## 3 · The schema — additive, idempotent, in `ensure()` (slip_log.py ~line 155)

```sql
CREATE TABLE IF NOT EXISTS slip_book_log (          -- one row per book (pad) ever used; the history
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  series    TEXT NOT NULL CHECK (series IN ('opd','xp')),
  first_no  INTEGER NOT NULL,
  last_no   INTEGER NOT NULL,
  start_no  INTEGER,
  began_day TEXT NOT NULL DEFAULT '',                 -- the day its first slip was written (or set_at's day)
  ended_day TEXT NOT NULL DEFAULT '',                 -- '' while it is the current book
  set_by    TEXT NOT NULL DEFAULT '',
  set_at    TEXT NOT NULL DEFAULT '',
  note      TEXT NOT NULL DEFAULT ''                  -- 'backfill S####: the numbering before 15-Dec-2026' on the old run's row
);
ALTER TABLE slip      ADD COLUMN book_id INTEGER NOT NULL DEFAULT 0;   -- 0 only before the backfill, never after
ALTER TABLE slip_book ADD COLUMN book_id INTEGER;                       -- the current book's slip_book_log row (the pointer)
CREATE INDEX IF NOT EXISTS slip_book_id ON slip(book_id, slip_no);
```

**The backfill (once, inside the same `ensure()` transaction, only while any `slip.book_id = 0`):** for each series — (a) one `slip_book_log` row for the **current** book from `slip_book` (first/last/start/set_by/set_at; `began_day` = the smallest `day` of its live rows, else `set_at`'s day); every live or void row whose number is inside its range **and** whose `day >= began_day` gets that `book_id`; (b) **one** row `'the numbering before <began_day>'` with `first_no = MIN`, `last_no = MAX` of every remaining row of the series, `ended_day` = the largest `day` among them (15-Dec for OPD: the old run's last four slips were written that morning; 24-Dec for X-ray & Proc); those rows get its `book_id`. (One row for the old run, not a pad-by-pad guess: the pads before 15-Dec are not known to the system and need not be — their numbers were unique among themselves, which is all the key needs.) Then `UPDATE slip_book SET book_id = <current row>`. Prove `SELECT COUNT(*) FROM slip WHERE book_id=0` = 0 before the next step.

**The index swap (same transaction, after the backfill):** `SELECT series, book_id, slip_no, COUNT(*) FROM slip WHERE state<>'void' GROUP BY 1,2,3 HAVING COUNT(*)>1` must be empty (it is — the old index guaranteed a superset); then `DROP INDEX IF EXISTS slip_live_no; CREATE UNIQUE INDEX IF NOT EXISTS slip_live_no_book ON slip(series, book_id, slip_no) WHERE state <> 'void';` and the `SCHEMA` string loses the old index line and gains the new. On a box without the slip table (every `try/except` in the file) nothing changes: `ensure()` already builds the schema first.

**Rollback:** the old index can be re-created only while no number is recycled; the kit's installer writes `slip_log.py.bak_S####` and the walk's database copy; after the first recycled number lives, the way back is the kit's own `--undo` refusing with the count of duplicates — said on its face.

## 4 · The code — every place a number is looked up, and what it becomes

`slip_log.py` (b1b50354):

| where | now | becomes |
|---|---|---|
| `book(con, series)` | the `slip_book` pointer row | unchanged; gains `book_id` in the row |
| **new** `book_for(con, series, no, day)` | — | the `slip_book_log` row a number belongs to: the current book when `first_no ≤ no ≤ last_no`; else the newest earlier row (`ended_day <> ''`) whose range holds it (S654's "the old book's numbers stay valid" — `_in_prev_book` becomes this); None when no book holds it |
| `next_no(con, series)` (l. 437) | `MAX(slip_no) BETWEEN first_no AND last_no` | `… AND book_id = b.book_id` |
| `_live(con, series, no)` (l. 455) | by (series, no) | `_live(con, series, no, book_id)` — by (series, book_id, no); every caller passes the book `book_for` gave |
| `write_slip` (l. 553) range check | `first ≤ no ≤ last or _in_prev_book` | `book_for(...)` is not None, else the same Hindi refusal (*"yeh number kisi book ka nahi"*) |
| `write_slip` INSERT (l. 610) and the gap's `'missing'` INSERT (l. 628) | no book | `book_id` = `book_for`'s row; a gap number is only one **inside the same book** (`exp` from `next_no` is already the book's) |
| `_s917_later_check` (l. 641) | `BETWEEN lo AND hi` of the current / prev range | `AND book_id = ?` of `book_for`'s row — the same rule, keyed |
| the renumber (l. 516, S654 `UPDATE slip SET slip_no=?`) | checks `_live` by number | `_live` by (series, book_id, number); the new number must be in the **same book** as the row, else refused in Hindi |
| `set_book()` (l. 1206) | `UPDATE slip_book …; prev_* = old range` | **inserts** a `slip_book_log` row (began_day = today, start_no as typed), sets the old current row's `ended_day` = yesterday (or today when no slip was written today in it), `UPDATE slip_book SET …, book_id = new.id`; `prev_first_no / prev_last_no` still written (older readers), audit as now. A range that **overlaps a book still open today** is refused: *"Yeh numbers abhi wali book mein hain."* A range equal to the current book is a no-op (as now). |
| `slip_log.py`'s docstring (l. 28) | "slip_book one row per series" | + "slip_book_log one row per book ever; `slip.book_id` is the book; a number is unique **within its book** (S####, F-2365)" |

`slip_lookup.py` (acd7b14d):

| where | now | becomes |
|---|---|---|
| `slips_for_day` (l. 45) | selects `series, clinic_id, slip_no, state, id` | also `book_id`; `pairs` carries `(slip_no, id, book_id)` |
| `_runs(pairs)` (l. 32) | books of the day by a jump > CARRY_MAX | **by `book_id`** (one list per book, in the order of each book's first row id); the CARRY_MAX rule stays only as the fallback when every `book_id` is 0 (a copy not yet migrated) |
| `book_check` (l. 96) | `seen` by `slip_no BETWEEN start AND last`; the day-before lookback by number | both `AND book_id = ?`; the day-before `MAX(slip_no)` in the same book; the label `" new"` stays for the second book of a day; **the ones a number is "skipped" within is its own book only** |
| `slip_order` (l. 83) | rank by `_runs` | unchanged (reads `_runs`) |

Nothing else writes a slip's number: every other writer (`slip_adjust`, `slip_correct`, `records`, `day_check`, `evening_check`) updates by `id` and is untouched. Every day reader (`records`, `day_check`, `evening_check`, `revenue_report`, `not_in_docterz`, `desk_money`, `clinic_register`, the portal's `docterz_missing_alert`, `call_rules`) reads by day and is untouched.

**The Scan App's `stationery.py` (ff8f3bdd, F-2370 — theirs):** told at this plan and again at the kit's close: *In use now* should read the pointer's `slip_book.book_id` and `MAX(slip_no) WHERE series=? AND book_id=?`; a print's used count `COUNT(DISTINCT slip_no) WHERE series=? AND book_id IN (the books whose range lies in the print's range) AND slip_no BETWEEN a AND b`. Until they build it the page shows the old run's 20400 as "in use" — wrong but harmless (a stock figure, not a save).

## 5 · The walk (the kit is proven only by a live-shape walk, S208 / S209) — on a copy of `finance.db` in the device VM, never in the cloud (D656)

1. **The migration on the real copy:** `ensure()` runs; `book_id=0` count 0; `slip_book_log` has 4 rows (opd: the old run 19378–20400 ended 15-Dec, the current 18401–18800 began 15-Dec; xp: the old run 1129–1800 ended 24-Dec, the current 1801–2200 began 24-Dec with no slip yet); the index list is `slip_day, slip_book_id, slip_live_no_book`; **every day statement of the last 14 days (`book_check`, `slip_order`) reads byte-equal to the pre-migration output** — the control that the key changed nothing that is right today. (15-Dec's statement shows its two books in S1430's order, by `book_id` now.)
2. **Idempotent:** `ensure()` again → no row, no column, no index changes.
3. **The recycled number (the point):** `set_book('opd', 19201, 19600, 19201)` by a maker → a new log row; `write_slip('opd', 19378, today, id …)` → **saved**, `book_id` = the new row; `next_no` → 19379; `book_check(today)` names skipped numbers **only** between 19201 and 19378 of the new book (none of the old run's rows appear, none of them read as "written"); the old 19378 row still reads under its own book in September's statement.
4. **Refusals keep their reasons:** the same number twice in the new book → *"pehle se likhi hai"* with the right day; a number of the old run written for an old day (S654) → saved under the old run's book when its day is before 15-Dec, refused when the day is in the new book's span; `_s917_later_check` fires inside the new book only; an overlapping `set_book` refused.
5. **CONTROL (goes red for the reason it names, F-2430):** the live `slip_log.py` b1b50354 on the same copy, `set_book` to 19201–19600 then `write_slip 19378` → the Hindi refusal *"pehle se likhi — Sep"*; with `_live` bypassed → `sqlite3.IntegrityError: UNIQUE constraint failed: slip.series, slip.slip_no`. Both printed by the walk.
6. **Mutants:** `book_for` returning the current book for every number → the control's refusal returns (red); `_runs` without `book_id` → 15-Dec's statement loses a book (red).
7. `py_compile` both files; the installer's read-back of both pins; the kit's `SUMS`; no 10-digit number in the kit; the walk's database copy deleted from the VM before the close (`$HOME/s###` removed).

## 6 · What he sees, and his part

- **Nothing changes on any screen.** The set-book form is the same three numbers; the day statement reads as it does today; the first day a recycled number is written, Shavez saves it as any other.
- **His part:** `publish S####` after the Opus kit (the installer runs the migration on his line, as every kit); nothing before, nothing after. The S3 finding `slips / book-key` (the protocol's §3) is **fixed** by the kit and named at its close (CLOSE_ROUTINE_v1_1 §2b: `check: slips-book`, a new read-only check for D8 — "every live slip has a book; the current book's next number is inside its range; no two books open at once").

## 7 · Order of the build (Opus, one kit, one session, ~3 h)

1. Take the kit number from the board (F-2175); scratch `$HOME/s###`; the two files from the newest bundle, hashes read, not predicted (F-472).
2. `slip_log.py`: §3 schema + backfill + index swap in `ensure()`; `book_for`; the seven call sites of §4; `set_book`.
3. `slip_lookup.py`: `book_id` through `slips_for_day` → `_runs` → `book_check`.
4. The walk of §5 on the device-VM copy; the control; the mutants.
5. Kit placed (SUMS, `.gitignore`, no number), the Fault Register line for F-2365 and F-2270 written at the close, the Scan App told (`messages/parent_S###_to_scanapp_slip_book`, with the two column names), `check: slips-book` named.

*S774 · the parent · Fable 5.1 · 25-Dec-2026 · a plan under D1664 (design work is Fable's); the build is Opus's before February 2027. Numbers in this paper are the database copy's counts and ranges only — no patient data.*
