# S1723_LAB_COSTS_IN_FORCE -- the costs the purchase bills prove, put in force (NK Pathology, session 818, 29-Dec-2026)

His word, 29-Dec 20:37: the packages and tests as built are fine; the cost per test is to be updated from the 2022 sheets and the bills found.
The 2022 sheets' costs were already the starting figures (S1721). This kit adds the bills'.

- lab.db: 29 rows `lab_answer` `m_cost`, via `S1723`, for 15 tests: the cost, the bill it is from (note), the cost it replaces (old). Only where the tests in a pack are certain (on the
  pack, a card, a tube, a VIDAS box of 60). FT4 + TSH follows the TSH. HbA1c's EM200 figure stays. A cost he typed himself is never touched.
- NOT put in force, only shown on the Costs page: what comes in bottles (creatinine, SGPT, urea, uric acid, ALP, cholesterol, CRP, RA factor, amylase, lipase), as the ml a test uses is not known.
- Apr-Nov 2026 frozen again on these costs, so that the year stands on one set.
- `/root/finance/lab_master.py` 589650eb -> TO -- a cost shows the bill it is from instead of "Typed on ...".
- `/root/finance/lab_test_costs.py` 9b1aaa8b -> TO -- "2DX1ML" on a bill (a zero read as D) is 20 x 1 ml.
- Backup `lab.db.bak_S1723_<stamp>` first.

Proof: `walk_s1723.py` 84/84, control (the live files) red. Undo: `bash undo_s1723.sh`. No crontab change. No staff duty is added or moved.

check: crawl -- the page's doors are signed-in pages.
