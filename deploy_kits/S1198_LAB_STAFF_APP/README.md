# S1198_LAB_STAFF_APP — K3, the lab staff app (NK Pathology, session 661, 08-Dec-2026)

His OK 20:24 on mock-up v3.1 (https://claude.ai/artifact/YCjGkuJFwXMnkjqmbk9Wdx); for Ranjeet and Sukhveer (20:25).

- `/finance/lab/subah` — the staff's morning list in Devanagari: **DTH PAID — रसीद नंबर** (bills from 01-Nov-2026; those
  before the start day as one batch); **आयुष्मान / TPA** — IPD no. for a bill Labmate lacks it on, UHID + admission date,
  an IPD open 7 days, "discharge register entry same?" (two a day); **कंपनी सही है?** (informs the owner only);
  **नया डिस्चार्ज** — two steps, the stamp number on the same screen (series by the filing day's financial year, restarts
  1 April, a cancelled number never reused; staff cancel within 24 h).
- `/finance/lab/fix` — his page: company notes (Change / Seen), correct a record (UHID, admission date, register), open
  items, the stamp series (the starting number settable once, before the first discharge), billed after discharge,
  Labmate-changed-after-an-answer (Keep / Take), the audit trail.
- Files: `/root/finance/lab_door.py` a6e67c73 → TO (one appended block, as S1194's); NEW `lab_staff.py`, `lab_logo.png`.
  `finance_app.py` untouched. lab.db gains `lab_answer` and `lab_discharge` (its own; Labmate's and lab_k2's tables only read).
- **Installed with the staff switch OFF** (`lab.staff.on` 0): the owner sees everything; the staff only after lab.db is
  in the nightly backup and the portal tile is placed (the parent's files, PLANNED `planned_S661_k3`).
- Walk 31/31 on a made-up lab.db through the real mount, clock frozen; control 8/8. [5/6] on a copy of the live lab.db.
- Undo: `undo_s1198.sh` (lab_door back; the two files moved aside; the tables and settings left, unread).
