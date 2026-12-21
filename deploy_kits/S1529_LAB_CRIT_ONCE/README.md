# S1529_LAB_CRIT_ONCE (NK Pathology, session 750, 21-Dec-2026; his 14:17)

"Critical alert is coming twice in the patient card." Labmate gives a result line a NEW number when a report is saved again;
the critical-value list (lab_critical.py) took the new number for a new critical value and kept the old one open, so the
same value showed twice on the patient card, Dr Bhawna's list and the staff homes.

Now a held value whose number is gone is carried to the bill's one new line of the same test: its row, its approval and the
phones already told go with it (no second alert). A row left behind for a gone number, while that test's one line has its own
row, is closed as "re-numbered". When it is not sure (two lines of one test re-numbered together), it stays as before.

One file: `/root/finance/lab_critical.py` b6ce552d -> TO_PINS. No table, cron line, setting or grant.
Proof: walk_s1529 (made-up data, the old file as the control: red where the kit changes something, the same elsewhere),
the nine earlier walks that read the critical list, crit_look (the list on a copy of the live lab.db, old beside new: counts only).
Install: `publish S1529`. Undo: `bash undo_s1529.sh`. Every name and number in this kit is made up.
