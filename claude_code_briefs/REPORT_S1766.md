# REPORT S1766_NK_DTH_SOURCES (NK Pathology, session 829, 31-Dec-2026)

For the owner:
- The Ayushman and TPA statements are now matched also by what the discharge Excel has marked paid, the discharge day, the lab bill's day, and Labmate's bills.
- Of the 316 lines of the 16 statements, 284 are matched (266 before) and 31 are left to answer (49 before). One line is a refund.
- The page says which source matched a line. Nobody is marked paid before the Confirm button.
- It is live since 13:07, 31-Dec.

For the chat:
- `finance/lab_dthread.py` 05ccd447 -> 00c892fe, read back on the box. No other file, no table, no row.
- Walk on copies: 41 of 41 green; the live file as the control: 6 red. healthz 200. Lock released.
- Backups: `lab_dthread.py.bak_S1766_05ccd447`, `finance.db.bak_S1766_20261231_130426`, `lab.db.bak_S1766_20261231_130426`.
- A test of S1765 was changed: W30 forbade any match more than three days off. It now allows it only where the Excel has the case paid for that very month, or the discharge day is the same. Every other line more than three days off is still asked.
- None of the earlier 266 matches changed; no case is matched twice.

What was already made, and checked today (read only):
- `admissions` (the discharge workbook, loaded 8-Dec-2026, April 2023 to November 2026) is the one base. DTH receivable, DTH payments with its old cases, the backlog and the discharge register all read it.
- Not paid: 2024-25 47 cases, Rs 91,200; 2025-26 60 cases, Rs 1,21,800. The three pages agree, and every month agrees with the workbook of 7-Dec and with the Pending sheets of 8-Dec.
- This year: receivable 271 cases, Rs 4,68,230; the discharge register page says 258, Rs 4,36,430. The receivable also counts the discharges marked on the app since 16-Dec.
- Old cases checked by hand on DTH payments: none yet. Slip corrections: 7 saved, all of this year, all in use.
- Labmate has no bills from May 2025 to February 2026: those months rest on the Excel and DTH's monthly statements.

Not done: no statement is confirmed; nobody is marked paid.
Undo: `bash /root/deploy/repo/deploy_kits/S1766_NK_DTH_SOURCES/undo_s1766.sh`
