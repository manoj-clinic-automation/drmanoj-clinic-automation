# REPORT S1768_NK_DTH_LOOKUP (NK Pathology, session 829, 31-Dec-2026)

**For the owner**
- DTH payments has one more page, "To look up on paper": the few Ayushman and TPA stays that our discharge register does not have, and the statement lines still to answer, each with what DTH's own monthly sheet says. It can be printed.
- The 31 Labmate stays are 30 patients and 42 bills. By DTH's monthly sheets, 25 of them are in our register already; only 6 are not.
- Nobody was marked paid and no total was changed.

**For the chat**
- `/root/finance/lab_dthread.py` 00c892fe -> 1f805396, read back on the box. No other file, no table.
- Walk 50/50 on copies of the live databases; control (the live files) 9 red. Installed 14:29 IST by the kit's own installer; healthz 200; the page answers 302 without a login; log clean; lock released.
- Backups: `lab_dthread.py.bak_S1768_00c892fe`, `finance.db.bak_S1768_20261231_142437`, `lab.db.bak_S1768_20261231_142437`. Restarted: clinic-finance.
- The list on the live data: 29 stays, Rs 56,260 (2024-25 10 / 18,600; 2025-26 15 / 32,660; 2026-27 4 / 5,000). Seen on DTH's sheet only 21, in Labmate only 4, in both 4. Ten show a near line of the register as a help. Stays of Rs 200 or less are left out; so are three lines (Rs 3,900) of the first discharge Excel that were marked paid there.
- Of the 31: 22 are in the register by name, day and usually the whole stay's rupees; 3 more are taken as the same stay by weaker evidence (the same IPD, or a like name and days with a statement's payment) and are not on the list; 6 are on it.
- The 31 open statement lines (Rs 59,130): 17 have the same rupees on DTH's sheet, 7 a like stay with other rupees, 7 nothing.
- August to November 2026, when the discharge Excel was not filled: no stay above Rs 200 on DTH's sheets is without a register line. One stay of Rs 250 is in Labmate only.
- DTH's sheet for January 2026 as loaded stops at 16 January. The other months from April 2024 to November 2026 run to the month's end. December 2026 is not loaded.
- No duty is added; DUTY_MAP unchanged. No row was joined: the clear stays were in the register already.
- An earlier statement of this session, that the unpaid totals might be about Rs 45,600 too low, is withdrawn.
