# S1398_LAB_CONSOLIDATION — NK Pathology, session 719, 16-Dec-2026

Consolidation only (D1465, F-2221): the same pages, marks, alerts and addresses; nothing new on any screen.

| what | from | to |
|---|---|---|
| `/root/finance/lab_activity.py` | 8dec318a (S1395, six versions in a day) | one clean file: one red rule (`why_red`), one reader (`class Log`, each bill read once), one card, one table, one marking door. Out: `detail()`, `_card_old()`, `_money_line()`, `_red_of` / `_red_rows` / `_br_ctx`, `enrich()`, the shared `_PT` cache, the old card's CSS |
| `/root/finance/lab_door.py` | 35489ace (S1377) | the thirteen mount blocks (S1194 … S1377) as ONE ordered list, `MOUNTS`, at the end; everything else byte for byte |
| `/root/labdata/lab.db` | — | one index, `lm_activity_bill (source, refno, id)`, made by the install and kept by the 2-minute alert tick |

**Why the pages were slow:** for every bill, SQLite walked the whole activity log by its primary key instead of the bill-number index. On a made-up log of live size (43,287 lines) the cards took 21 s and the table 20 s; with the index and the one reader, 0.2–0.3 s. `lab_journey.entry_info` / `print_info` ask the log the same way and use the same index. So no cache of finished days is kept.

**The button quotes:** `lab_html_fix.py` stays the one guard, unchanged (563f8aac).

**One wording differs:** a Labmate log line that vanished or changed is now described against the BILL line before it, as the cards are (it used the line before, even a print line).

Walk `walk_s1398` 45/45 — it folds walk_s1363, 1387, 1390 and 1395 (their checks word for word) and adds *same* (every page, filter, alert, route and wrap: new = old, byte for byte) and *fast*; the old files red on F1, F2; mutants m1–m12 red. `live_same.py`: old and new on the live lab.db, read only, must give the same fingerprint before anything is placed. Undo: `undo_s1398.sh` (the index stays; it changes no row).
