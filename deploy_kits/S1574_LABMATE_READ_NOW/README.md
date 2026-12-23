# S1574_LABMATE_READ_NOW (NK Pathology, session 761, 23-Dec-2026)

His 21:07: "add a button on this page to refresh list from server". The For Labmate page (`/finance/lab/tools/labmate`) gets **Read Labmate again** at the top
(his and Dr Bhawna's logins, as the page): it starts NEW `/root/labdata/lab_masters_now.py`, which reads Labmate's masters through `lab_masters.load()` (S1201,
not changed) from the newest lab PC copy that HOLDS lab.mdb, writes `/root/labdata/masters/now.json`, and the page reloads when it is done (about a minute). One
read at a time (lab_masters.py's own lock); a tap within a minute of a read starts nothing; MASTERS_OFF is obeyed.
Why the new reader: since S1420 the lab PC also sends small change files (DELTA.json) under the same `labpc_*.zip` name; when one was the newest file,
`lab_masters.py load` found no lab.mdb and read nothing that round (23-Dec: the list stood at 12:16 till his own run at 16:23). The cron line
`# S1201_LAB_MASTERS` now runs the new reader every 2 hours (was every 6).

Files: `/root/finance/lab_labmate.py` a6038f08 -> TO_PINS; NEW `/root/labdata/lab_masters_now.py`; one crontab line changed. Install: `publish S1574`.
Undo: `bash undo_s1574.sh`. Every name and number here is made up (made/: S1478's two frozen lists, no patient).
