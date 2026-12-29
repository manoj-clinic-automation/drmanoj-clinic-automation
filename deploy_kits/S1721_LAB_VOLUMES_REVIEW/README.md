# S1721_LAB_VOLUMES_REVIEW -- the test volumes page after his review (NK Pathology, session 818, 29-Dec-2026)

His words, 29-Dec 19:48: do the changes proposed; the EM200 is only a proposed machine, the semi-automatic one is in use and its costs are in the Excel; TLC, DLC
count as CBC only; no cost for urine albumin and sugar; the thyroid profile = T4 + TSH; urine culture is sent out; keep the semi-automatic figures where they exist.

- `/root/finance/lab_volumes.py` 89d36100 -> TO
  - a parameter = a line with a result; headings of every level and lines left empty are not counted (66,304 -> 43,687 lines Apr-Dec);
  - TLC, DLC, platelets and the small sets count as a CBC, one a bill; a Screen's lines count under their own tests;
  - a lipid profile is charged once (new column `n_cost` in `lab_vol_month`);
  - semi-automatic costs are the page; the EM200 stands on its switch and its tab as a proposal, with every blood sugar in it and HbA1c, CRP, RA factor at the lab's own volume;
  - GGT and ionic calcium have no semi-automatic figure in his sheets: blank until typed on Costs.
- `/root/finance/lab_test_list.py` ab3bbb0a -> TO -- starting costs only: calcium 30, triglycerides 30, HDL 30 (LDL calculated, 0) from the test-by-test rate list of
  `HEALTH PLANS PLANNING 2022 MKA CALCULATIONS.xlsx`; thyroid profile 123.5, free thyroid profile 151 (T4 + TSH); blood group and Rh 11; PSA 200 (an old sheet, to confirm);
  EM200 only: iron 11.3, TIBC 13.3, microalbumin 100.24. A cost he types on the Costs page still wins. The package costs read the same list.
- lab.db: the column, and Apr-Nov frozen again with a note. Backup `lab.db.bak_S1721_<stamp>` first.

Proof: `walk_s1721.py` 54/54, control (the live files) red. Undo: `bash undo_s1721.sh`. No crontab change. No staff duty is added or moved.

check: crawl -- the page's doors are signed-in pages.
