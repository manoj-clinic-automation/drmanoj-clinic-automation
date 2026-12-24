# S1587_LAB_CODES (NK Pathology, session 761, 24-Dec-2026)

His 04:33 and 04:37: "Such data should be the part of the server database ... why not structure the database and address the problem there" -- "Yes, build it
properly". Labmate's test list was already kept whole on the server (lm_master, raw rows, S1201) and is in the nightly copy of lab.db; nothing turned it into
proper tables, so nothing could check it.

NEW `/root/labdata/lab_codes.py` makes five tables of lab.db from those rows, rebuilt after every read of Labmate:
`lm_code` (every code: name, unit, rate, not-in-use, kind), `lm_pack` (what each package holds, in order), `lm_code_use` (NK's bills carrying each code: the
year back from the newest bill, ever, last date; a cancelled bill not counted), `lm_code_dup` (the same test under more than one code: keep / delete, why,
packages to change first), `lm_code_meta`. The rules are at the head of the file.

`/root/labdata/lab_masters_now.py` (S1574) builds them after each read (the 2-hourly cron line and the page's button); a failure there never fails the read.
`/root/finance/lab_labmate.py` (S1574): the For Labmate page, its message and its Excel carry **Same test, more than one code**; his login also sees **Our own
list** (tests of our packages with no Labmate code, or only a code to delete).

Install: `publish S1587`. Undo: `bash undo_s1587.sh` (the tables stay in lab.db, unread). Proof: walk_s1587 31/31 (S1574's 20 checks kept), the old files
red, 19 mutants red, codes_look on a copy of the live lab.db. Every name and number in the walk is made up (made/: S1478's two frozen lists, no patient).
