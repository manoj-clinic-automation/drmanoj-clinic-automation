# S1193_LAB_ADMISSIONS — K2 data: admissions, DTH statements, and each admission's visits

NK Pathology, session 659, 08-Dec-2026 (his "Mockup is good, proceed" 17:12 on the discharge-register mock-up).
NEW `/root/labdata/lab_k2.py`; `/root/labdata/lab_reader.py` b834d055 → TO; cron `# S1193_LAB_K2` (7/22/37/52).

- **The workbook** (`AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx`, sent by the lab PC as an archive zip with `WORKBOOK.txt`) is
  loaded ONCE into `admissions` (one row per admission: every `Ayushman/TPA <FY>` sheet, rows whose S.No is a number)
  and `dth_payments`. A later workbook is not loaded over it — the server is the working copy (A-D259).
- **The DTH statements** (zip with `STATEMENTS.txt`) → `stmt_lines` (CREDIT, OTHERS, PAID). By his word 17:07 they are
  the visits' source only for 25-04-2025 .. 25-03-2026, where Labmate has no copy.
- **The join** `admission_bill`: Labmate bills on IPD + FY (`ipd`); else Labmate DTH bills with the same name inside
  admission −2 .. discharge +3 days (`name`, to check, A-D258); statement lines in the gap (`statement`). One bill or
  line, one admission. Rebuilt whenever bills, admissions or lines change.
- The reader passes the two kinds of zip as `other` and keeps them in `keep/`.

Walk 13/13 on made-up workbooks/statements/bills (stdlib xlsx); control 5/5 red. Rehearsed on a made-up root.
Install: his publish, then the one line at the head of the installer. Undo: `undo_s1193.sh`. Pins BLIND.
