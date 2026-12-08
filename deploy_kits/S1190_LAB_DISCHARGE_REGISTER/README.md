# S1190_LAB_DISCHARGE_REGISTER — part 1: the lab reader (K1 of S658_NK_BUILD_PLAN_FINAL v1.2)

NK Pathology, session 659, 08-Dec-2026. Owner of every file: the NK Pathology project (`/root/labdata/`).

**What it does.** NEW `/root/labdata/lab_reader.py` reads every Labmate copy the lab PC sends
(`/root/labdata/incoming/labpc_YYYYMMDD_HHMM.zip`, kept by `lab_door.py`) into ONE database `/root/labdata/lab.db`
(A-D257, A-D258): `bills` (source + refno), `bill_tests` (no result value kept), `test_master` and `receipts` (raw
rows), `doctors`, `companies`, `admissions_labmate` (IPD from Oth_refno + financial year from 1 April),
`oth_shapes`, `bill_changes`, `copies`, `files_read`, `lm_schema`. Every 15 minutes (`# S1190_LAB_READER`).
NEW `/root/labdata/lab_health.py` gives one health line (wiring it into /finance/health is the parent's line).

**Rules built in.** A copy is read only when the door's index lists it with the same sha256 and size, and not
before it has settled 10 minutes. The newest live copy is read; an older live copy is skipped. An ARCHIVE copy (name
date > 60 days before it is first seen — the one-time send of the old files, job `j_oldsend_S659`) is always read and
kept in `/root/labdata/keep/` (the door prunes `incoming/` after 30 days). A bill's values come from the file with the
latest as-of; an older file only fills bills not known, its differences logged with applied = 0. A newer live copy
with fewer bills than the last one read is refused (`shrunk`). A pass may use at most 70 % of free memory (≤ 3 GB),
nice 10. Not built here (centres, the discharge Excel, the download): K2 and later.

**Install.** His publish, then one line (detached; the log in `/root/deploy/S1190_install.log`) — see the head of
`install_S1190_LAB_DISCHARGE_REGISTER.sh`. [3/6] walk 18/18 on made-up copies + control (4 mutants red). [5/6] the
first pass on the newest live copy only, then the counts (bills per year, IPDs per FY, shapes) — never a name.
Rehearsed on a made-up root: DRY · red at [4/6] and [5/6] put back · install · ALREADY.

**Undo.** `bash /root/deploy/repo/deploy_kits/S1190_LAB_DISCHARGE_REGISTER/undo_s1190.sh` — the crontab line out;
the two files and `lab.db` moved aside (`.undone_<time>`), never deleted. Switch off: `touch /root/labdata/_off/READER_OFF`.

**Pins.** NEW `/root/labdata/lab_reader.py`, `/root/labdata/lab_health.py` (TO_PINS.md5) — `/root/labdata` is not in
the nightly code bundle (BLIND). Read only: `/root/finance/lab_door.py` 1410793e.
