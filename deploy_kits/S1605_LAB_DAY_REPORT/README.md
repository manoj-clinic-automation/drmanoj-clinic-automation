# S1605_LAB_DAY_REPORT (NK Pathology, session 770, 25-Dec-2026)

His 06:23 - 06:27: a report of yesterday's working as part of his day check, with the additions he agreed. Install B of two (A = S1604).

NEW `/root/finance/lab_day_report.py`:
- **The morning report** of the day before, made ONCE after 06:00 by the journey's 2-minute tick (or by his first look) and kept in lab.db
  `lab_day_report` (400 days): the day's money; reception's entries and each missed one (S1604's words); the rest to look at; the Lab No. series;
  not printed by the end of the day; a bill with no test; PS sheets used with no issue entered; Sandeep's and Surendra's morning-list taps and
  discharges; critical values waiting for Dr Bhawna; Labmate changes waiting his OK; reports at reception not collected (days, balance); his own
  list. A part that cannot be read says so. No patient name in it.
- `/finance/lab/check` (today): the card "Yesterday's working" at the top (amber and red lines); `/finance/lab/check/report?d=` the whole report,
  15 days to pick from (his login only).
- `/finance/lab/r` (reception, today's screen): "कल की छूटी एंट्री · n" -- yesterday's bills with no reception entry, each going by itself once
  entered through "कल की एंट्री" (`?din=kal`, which already existed).
- **20:00**: each of today's missed entries on reception's own message list, once; it closes by itself once entered (`miss|` in alert_done).
`/root/finance/lab_journey.py` dfcddb15 -> TO (the tick; alert_done) . `lab_critical.py` 5a000c19 -> TO (far(): a value over 8x its normal range's
top, or under its foot / 8, carries "check the entry in Labmate" -- the alert is never held back) . `lab_bhawna_pages.py` 0fc17323 -> TO (her card)
. `lab_door.py` 528dfa95 -> TO (MOUNTS S1605 after S1602).
Load: the tick imports the file and reads one row every 2 minutes; the report's work once a day; the installer times it on a copy of lab.db.
Labmate is never written. Install: his publish + one server line. Undo: `bash /root/deploy/repo/deploy_kits/S1605_LAB_DAY_REPORT/undo_s1605.sh`.
Proof: walk_s1605 66/66 (walk_s1604's 60 kept + N25-N30), control (the old files) 6 red, mut_s1605 18/18 red; installer rehearsed on a made-up root.
