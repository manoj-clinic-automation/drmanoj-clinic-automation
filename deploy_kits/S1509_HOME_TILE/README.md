# S1509_HOME_TILE -- the Command console tile on the owner's portal home (the parent, S743, 20-Dec-2026)

His 'final' 11:32 on the mock-ups `https://claude.ai/artifact/QEcJBpk9LrawxivhJ6Dfp3` (board Home tile). A new look on his word; the console page itself follows as its own kit.

| file | was | is |
|---|---|---|
| `/root/portal/portal.py` | ac084e1a | 48015ec8 -- the tile's CSS, HTML and script; mounts home_feed.py |
| `/root/portal/home_feed.py` | -- | NEW 44df31d8 -- `GET /portal/console/api/feed` (his login): callbacks pending, WhatsApp waiting, Today / Grace / Overdue / Lapsed as reached / called / of |
| `/root/finance/console_tile.py` | -- | NEW 3cbe09c9 -- `GET /finance/console/api/live` (the console's gate): who has punched in, patients, bills, the lab's yesterday |
| `/root/finance/owner_console.py` | 1c5be371 | 6c9b2570 -- mounts console_tile.py, nothing else |

- Every figure is an existing page's own: call_list_page.waiting, calls_console.wa_awaiting, calls_staff.s1405_figures, owner_console.read_attendance, S1272_VISITS, NK's lab_journey_web.statement_data
  (lab.db opened read-only; no NK file touched). What cannot be read is a dash, never 0.
- Near-white tile, logos and icons for names, no rupee sign, no 'Punches today' / 'Staff today' / count. The tile has the whole row; Tasks & messages is a slim line under it.
- 'N for you' = the console's Needs you + the Scan App's flags, as before; NK's part joins with the console page's kit, in both together. 'N late' = staff jobs flagged (was: staff duties late).
- Calls, punches and counts are read again every two minutes while the page is looked at; kept 60 s on the server (the lab 5 min).
- No table, no crontab line, nothing written. Undo: the installer with `--undo`.

Proof: pages driven in a browser 18/18 (laptop, Fold open, closed, evening, 360 px; another login; dead doors); readers 16/16 and 15/15 beside the pages' own words on made-up people; 15/15 mutants red;
rehearsal dry / red4 / red5 / door 404 / log / install / again / undo / undo again / drift. Papers: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S743\s1509\`.
