# S1647_DOCTOR_LAB_URINE — the parent, S781, 26-Dec-2026 (his "yes", 08:11; NK's `messages/nk_S783_to_parent_watch`)

`/root/finance/doctor_core.py` 237543a6 (S1645) → see TO_PINS: one more read-only check, **lab-urine** ("NK urine done later"), on NK's S1643 (urine of a DTH indoor patient booked one day and done on a later Lab No.). NK's `/root/labdata/lab.db` is opened `mode=ro`; no NK file is changed.

| watch | severity |
|---|---|
| an `open` row older than 7 days (S1643's 5-minute tick should have made it `not_done`) | S2 |
| a `linked` row whose later bill is another IPD's, or dated before the booking | S2 |
| `money = 'twice'` (the urine charged again on the later bill), 14 days | S2 |
| `money = 'check'` older than 3 days | S3 |
| an `open` row (1–7 days) with a later indoor urine bill in its window and no link — by NK's own `candidates()`, read-only | S2 |
| NK's reader cannot be imported (the SQL watches still read) | S3 |

Row ids, Lab Nos. and days only — never an IPD, a name or a phone. Errors on `/finance/lab/urine`, `/finance/lab/urine/api`, `/finance/lab/dth`, `/finance/lab/r?k=dth` were already watched by `errors`, and the tick by `jobs` (key `lab_urine_later.py`).

Walk `walk_s1647.py` 14/14 on a made-up lab.db in NK's own table shape (its CREATE read from NK's file) with a stand-in reader, each watch fired alone; control red. The installer also runs the check once on a COPY of the live lab.db with NK's real reader and prints what it finds (the calibration); S1645 · S1637 · S1636 · S1632 · S1627 · S1623 walks no worse. check: lab-urine.

Install: `publish S1647`, or after the double-click of `PUBLISH_ALL.bat`:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1647_DOCTOR_LAB_URINE/install_S1647_DOCTOR_LAB_URINE.sh`
