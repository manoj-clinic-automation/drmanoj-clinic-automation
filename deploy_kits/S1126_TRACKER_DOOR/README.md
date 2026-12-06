# S1126_TRACKER_DOOR — the scooty's km from the tracker mail (V3)

Scan App, session 629, 06-Dec-2026. V3 of `S624_VEHICLES_RENEWALS_PLAN`.

**What changes:** a door https://followup.dr-manoj.in/scanapp/rm/vehicles/api/tracker (POST, no login — the renewals door's own token
is its gate, `renewals_one._tok_ok`, header `X-Finance-Renewals`). The tracker company mails a daily report to his Gmail; the script
`Tracker_Feed.gs` in his Janitor Apps Script reads each mail's `Summary.csv` and posts `{dev: last four of the device, day, km}` per
vehicle. The vehicle whose tracker ending (or, while none is noted, whose own plate ending) matches, and whose km come from the tracker,
gets one live reading for the day; the same km again changes nothing; a different km replaces it (the old kept voided). Another device
(the bike's tracker while its km are the meter's) is counted "not tracked", never saved. A day before 01-12-2026, a future day, or km
outside 0–1,500 is refused per row. The last call is kept in the setting `rm.tracker_last`. The scooty's page already shows "no tracker
mail that day" (a quiet amber word) for a day with no row after the first one; its line about the door loses "(its door is the next step)".

**File:** `/root/assetapp/rm.py` 4157922c (S1124) → TO in `TO_PINS.md5`. Two counted edits (`make_s1126.py`): the scooty line's words;
the block (`block_s1126.py`). No new table, no data step, no new secret.

**Proof:** walk 12/12 on the real app (made-up 2031 rows, made-up plate endings, a made-up token), control 9 red on the live file,
mutants 2 killed (the km-source check, the token check); S1124 17 · S1120 20 · S1059 55 · S1068 20 · S1077 18 unchanged; rehearsal on a
made-up root; the live shape at [3/6] posts one made-up row for today through the door on a COPY of the live database.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1126kit && \cp -rp /root/deploy/repo/deploy_kits/S1126_TRACKER_DOOR /tmp/s1126kit && bash /tmp/s1126kit/install_S1126_TRACKER_DOOR.sh`

**Undo:** `bash /tmp/s1126kit/undo_s1126.sh` — rm.py back from `rm.py.bak_S1126_4157922c`; tracker km already posted stay.

**His Google account:** `Tracker_Feed.gs` in the Janitor project (`drmanojkragarwal@gmail.com`), placed by Claude in his browser; a daily
trigger at 13:00 IST (the report mail comes ~11:30). It reads the last 10 days each run, so a missed run fills itself.
