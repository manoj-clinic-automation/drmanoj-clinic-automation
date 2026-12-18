# S1468_REPORT_BY_TAP (the parent, S735, 18-Dec-2026)

His words 15:13: "8 with no slips - I don't want such data for me ... reduce the workload on staff"; "for the 12 reports that came with no clinic
ID, system can populate some names at least, or can suggest those there to be filled by a simple tap by any person". Yes at 15:40.

| file | from | what |
|---|---|---|
| /root/finance/slip_log.py | 18c123a2 | the "no blood slip" list gone; two sure cases placed by themselves; one box "Whose report is it?" with one tap for reception, the lab and the doctor; Undo; the late list for the mailbox |
| /root/finance/check_screens.py | b7a2a0e4 | Check's "filed by themselves" says why |

- The name rule on the clinic's own past reports (the ID known): 57 the same patient, 160 not sure (asked), 0 another patient.
- No table, no setting, no cron: one mark in pend_mark (nxu:<mail id>) so a report taken back is never placed by itself again.
- Second half, after this kit: one function in the clinic mailbox script (VPS_Lab_Files.gs) that fetches an answered report older than 4 days.
- Walk 36/36; the old files red; 14 mutants red. Undo: the same line with --undo.
