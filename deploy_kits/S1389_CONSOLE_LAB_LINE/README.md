# S1389_CONSOLE_LAB_LINE — the parent, S716, 15-Dec-2026

His words 18:49 and 18:55: the NK lab joins his Command console as the sixth and last source — **one line only, today's Labmate changes still waiting for an OK**; earlier days stay on the lab's own page (about three months back); Saran Hospital not on the console.

| what | from | to |
|---|---|---|
| `/root/finance/owner_console.py` | 172605d7 (S1361) | 6b2334de — one block (S1389) and the chip's hint empty when nothing is missing: reads NK Pathology's `/root/finance/lab_due.py` (S1387), "Due soon" 6 of 6, the top bar "Sources: 6 of 6 connected". The lab's list not readable = one amber line; the other five stand. |

Needs NK's `S1387_LAB_DUE_LINE` first (the installer says so and changes nothing if it is not there). No restart.
Walk `walk_s1389` 10/10 (the live file 2/10). S1278's walk: 9/10 by design (its line 05 said "5 of 6").
Undo: `bash /root/deploy/repo/deploy_kits/S1389_CONSOLE_LAB_LINE/install_S1389_CONSOLE_LAB_LINE.sh --undo`

