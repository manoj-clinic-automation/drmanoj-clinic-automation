# S1764_NK_DTH_DATES (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026 11:25**, on a doubtful line of the September Ayushman statement: "it could be [the same name] from the previous year also. Have you confirmed these things?"

**What was wrong (S1763)**
- The discharge list from August 2026 has no IPD and no admission date, so one stay can stand twice: in Labmate's admitted list and among the discharges. 16 of the 75 automatic matches
  took the admitted copy, and the discharge copy would have stayed in what DTH owes. Found before any statement was confirmed.
- Two matches had a first lab bill 5 and 6 days after the statement's admission. A case admitted later could be offered. The page did not show how far apart the days are.

**What it does now**
- One stay, once: a discharge is joined to its admission by the IPD the backlog page has found, else by name, month and rupees. The discharge is what gets paid. Two that cannot be told apart are asked.
- Matched by itself only when the day agrees: admission within 2 days, or the first lab bill from 1 day before to 3 days after. No date with us: the same name, rupees and month, and it says so.
- Never offered: a case admitted after the statement's day. All earlier cases since 2023 are searched; those of the same name are listed with date, rupees, and paid or not.
- Our day stands beside the statement's, with the days between.

| file | from | to |
|---|---|---|
| finance/lab_dthread.py | 2d9fb8ba | see TO_PINS.md5 |

No table, no duty, no other page is touched. Undo: `undo_s1764.sh`.
