# S1194_LAB_DISCHARGE_PAGE — the owner's Ayushman & TPA discharge register (K2b)

NK Pathology, session 660, 08-Dec-2026 — his "Mockup is good, proceed" 17:12 on mock-up 9sDniSV5KBFLSwdNs7QqeJ.

- **NEW `/root/finance/lab_discharge.py`** — `/finance/lab/discharge` (his login only; every other login 403): filters
  financial year / any period, scheme, not yet paid, find; four tiles; tabs Register (each admission one line, its lab
  visits folded under it — date, tests, amount, match; **no bill numbers**), Not yet paid (patient-wise), Matching report
  (both · name-only to check · no visit · Labmate only, each with its list). `/finance/lab/discharge.xlsx` = the same view:
  one sheet per year + scheme, visits grouped under each admission (Excel outline), a Pending sheet per year. Written by
  the file itself (stdlib; no openpyxl). Reads `/root/labdata/lab.db` **read-only** (mode=ro); writes nothing.
- **`/root/finance/lab_door.py` 1410793e → TO** — the live file byte for byte + one appended block that puts the two routes
  on its blueprint at import time, before `finance_app.py`'s `lab_door.init` registers it. **`finance_app.py` unchanged.**
  Any fault in the new file: the lab PC's doors stand as before and the page is absent.
- **`/root/labdata/lab_k2.py` ed198133 → TO** — its report counts admissions per year/scheme once each (`COUNT(DISTINCT a.id)`).
- One restart of clinic-finance. No table, no crontab line, no setting.

Walk 19/19 on a made-up lab.db + finance db (the real Flask mount); control 6/6 mutants red (owner gate off, bill
number shown, paid test wrong, the old report count, the Labmate-only filter off, a writable connection).
[5/6]: the installed page and Excel drawn from the live lab.db, every figure against the database's own count (counts
only). Install: his publish, then the one line at the head of the installer. Undo: `undo_s1194.sh`.
