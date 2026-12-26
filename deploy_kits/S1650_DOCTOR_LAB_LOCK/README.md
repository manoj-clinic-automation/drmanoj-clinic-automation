# S1650_DOCTOR_LAB_LOCK — the parent, S787, 26-Dec-2026

**What it does (D9_NK_REVIEW fixes 4 and 9, step 0; F-2460 / D1690).** Two of the parent's files; no NK file is touched.

- `/root/finance/doctor_core.py` bb850734 → TO_PINS
  - **check `lab-lock`** (every 15 minutes, read only): how long lab.db's write lock was held today by the Labmate copy reads (`copies.seconds`; lab_reader.py parses each copy inside `BEGIN IMMEDIATE`). Any read over 15 s gives S2 (staff taps wait 20 s, the mobile 4 s). S1620's `BUSY lab.db` answers in clinic-finance's journal today give S3. A `lab.db-wal` over 64 MB gives S3. This is D9's step 0, measured all day, on the card.
  - **check `lab-centre`** (NK S771's watch, S1619): a centre's slip still "on its way" with no Lab No. after 2 days gives S2 (row ids and days only).
  - **The lab PC's morning (D1690, F-2460):** the lab PC is off at night by design, so its health row is no finding until 10:30 IST while its last heartbeat is from before today. After 10:30 it is judged as before. The rows door now also gives the heartbeat's own time.
- `/root/state_backup/code_bundle.py` 0c7902c7 → TO_PINS: the nightly bundle also carries `/root/labdata/*.py` and `*.sh` (top level only; never lab.db, its -wal, json/txt, or incoming/ keep/ state/ masters/ work/). This is F-2345, so that tomorrow's pin pass can read lab_reader.py whole before D9 kit 1 is built on its live bytes.

**Not in this kit:** a repeated "pahle se raaste mein" refusal for one slip (NK S771 item 1b). The refusal log keeps no slip number by design, because nothing after `?` and no request text is read, so it cannot count repeats for one slip.

**check: lab-lock, lab-centre** (two new rows in DOCTOR_CHECKS_v6), plus health (the lab PC's morning).

**The installer** walks `walk_s1650.py` (28 checks on made-up data; the live files go red), keeps S1647/S1645/S1637/S1636/S1632/S1627/S1623's walks no worse, prints D9 step 0 from the live lab.db (read only: 7-day copy reads, longest, over 20 s, 25-Dec 13:30–13:50, -wal size), runs both checks once on the live lab.db, and runs the new bundle's gather dry. It then places both files with backups `.bak_S1650_*`, restarts clinic-finance, and runs the doctor once. Undo: `bash /root/deploy/repo/deploy_kits/S1650_DOCTOR_LAB_LOCK/install_S1650_DOCTOR_LAB_LOCK.sh --undo`.
