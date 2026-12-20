# S1510_LAB_ONE_SUM_BESIDE (NK Pathology, session 746, 20-Dec-2026; his 'Proceed' 11:39) -- D1568, step 2 of 3

**The one sum beside the old, till 31-Dec.** Nothing on any page changes.
- `lab_disc.py` 1e469eb3 -> 53b937ce: `beside()` works out, for one bill, what Labmate has (received, discount, still due) next to the one sum
  (paid, discount approved, discount pending, balance) and why they differ; `GET /finance/lab/b/api/one_sum?from=&to=` (him and Dr Bhawna only;
  JSON; lab numbers and amounts, never a name) lists every bill since 1-Dec whose amount would change, day by day, with the day's totals both
  ways and how many are only in Labmate. Writes nothing. This is the list he is given before his yes for step 3 on 1 January.
- `lab_staff_push.py` c376e64d -> 4d6b6bb4: reception's SAME-DAY reminder -- from 7 pm, once a day, while any of today's bills has money in
  Labmate that reception has not entered (the line reception's card already shows): "पैसा लिखना बाकी", to the reception logins, opening
  /finance/lab/r. Its switches are the lab pushes' own (`/root/labdata/_off/PUSH_OFF`, `STAFF_PUSH_OFF`).
- `walk_s1510.py`: old beside new on a copy of lab.db -- the money pages as five logins before and after a mark, the pushes at 18:59 and 19:05
  alike; the door's who-may, no name, its pending equal to the Balances list, every payment amount "Correct in Labmate" lists among its rows,
  every row a real difference; the reminder from 7 pm only, once, through the job. 7 mutants red on the made-up root (S746); on the box m1 its control.
- `fold_look.py` (+ FOLD_CAME): every lab page as every login, old beside new, alike.

Install (the box): in Termius `publish S1510`. Undo: `bash undo_s1510.sh`. Every name and number in this kit is made up.
