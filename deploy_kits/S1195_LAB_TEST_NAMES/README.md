# S1195_LAB_TEST_NAMES — the discharge page's visits show test names, not Labmate codes

NK Pathology, session 660, 08-Dec-2026. Seen at S1194's [5/6]: "270 codes, 0 of them named from test_master".
Labmate's test table has no `code` column, so `lab_reader.py` keys `test_master` rows by a hash; S1194 looked the codes
up by that key. Now `lab_discharge.test_names` finds the column whose values meet the visits' own codes (by the data,
not by a name) and takes the name from desc / name / the like.

- `/root/finance/lab_discharge.py` 468d10d1 → 7431a9fb (test_names only + two helpers). One restart of clinic-finance.
- `to/lab_door.py` and `to/lab_k2.py` are S1194's TO, carried for the walk only; the installer checks the live ones equal them.

Walk 19/19 with `test_master` in Labmate's shape (hash key, codes in another column, a decoy column); S1194's file on the
same walk goes red at W8 (the fault reproduced). Control 7/7. [5/6]: the live read as S1194 + at least half the visits'
test codes named. Undo: `undo_s1195.sh` (back to S1194: codes in place of names).
