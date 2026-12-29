# S1711_LAB_IPD_SERIES_JUMP
NK Pathology, session 810, 29-Dec-2026. After S1710 (installed 14:50) its list showed 6108 and 6118 (23-Dec) as 'ahead of the series'
at 4442. The owner's read-only line (15:06) gave lab.db's IPD numbers since 20-Nov: the hospital's run 3114 -> 4442 (16-Dec), then
5041 (18-Dec), 6007 (21-Dec), 6108 ... 6436 -- a jump in the numbering. And 4372 is a long-stay admission (15-Dec to 27-Dec), rightly
not flagged.

**Change** (`/root/finance/lab_ipdseq.py` c7601964 -> TO_PINS): a listed 'ahead' number is judged again against today's series top;
once the series has reached it, it is not listed. The top needs one other number within 150 below it (not two within 100: the lab sees
only a few admissions a day). At entry the first number of a jump still warns. Restarts clinic-finance.

Proof: walk_s1711 12/12 on the 29-Dec numbers (the list empty as the data stood; a planted 4200 and 9999 listed), its control (S1710's
file) red; walk_s1710 23/23 on the new file. check: none. Undo: undo_s1711.sh.
