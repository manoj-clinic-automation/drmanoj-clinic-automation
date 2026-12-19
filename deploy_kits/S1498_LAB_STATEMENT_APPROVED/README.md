# S1498_LAB_STATEMENT_APPROVED (NK Pathology, session 740, 19-Dec-2026; his words 21:05 and 21:10)

Once Dr Bhawna or he approves a discount, the day statement, the day's total and her money pages show that discount and the money reception took, and name Labmate's figures until the lab corrects them. An approval counts on its own day only: a day that is over stays as it was closed. A bill with nothing approved is as before.

- `lab_journey_web.py` f75a5841: `day_money` asks `_marked`.
- `lab_disc.py` 1e469eb3: `on_day`, `allowed(upto)`.

Off with the same switch as S1491 (setting lab.disc.since = off). Walk `walk_s1498.py` 5 checks (old files 1/5). Install: `bash install_S1498_LAB_STATEMENT_APPROVED.sh`. Undo: `bash undo_s1498.sh`. Every name and number in this kit is made up.
