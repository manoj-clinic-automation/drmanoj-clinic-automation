# S1504_LAB_JOURNEY_FOLD (NK Pathology, session 744, 20-Dec-2026; his words 05:39 and 05:57) -- the clean-up, tidy-up 2 of 5

The lab's data spine (`/root/finance/lab_journey.py`: bills, samples, matches, the balance ledger, the two-minute tick) with its layers
written once: `con`, `tat_rules` (four layers), `day_bills`, `_origin`, `_item`, `day_check`, `_given`, `_bal_row` -- each later part under
its `# was S####` mark, in the order the layers ran. The first `bal_take`, never called since S1342 replaced it, is out; S1336's `backlog` is named `_backlog_s1336` once (walk_s1351 checks the cached one against it),
and `hand_over` keeps its S1334 layer: `lab_centre.py` calls `_hand_over_s1281` by that name. Nothing a page shows changes; no table,
cron line, grant or setting. Plan: `S744_CLEANUP_BUILD_PLANS.md`, kit c3.

- `lab_journey.py` dd738d2d -> ed9f2d73 (2,910 -> 2,804 lines; names bound more than once 12 -> 1).
- `walk_s1504.py`: every folded function, old file beside new, each on its own copy of lab.db, the clock frozen alike -- 76 cases
  (con, tat_rules, 21 days of day_bills / items / day_check under both leads, _origin on 577 made-up rows, _given and bal_of on every
  bill of 60 days, ledger, backlog, payments taken on the copy, the tick's rows). Ten mutants, each red on made-up days (S744);
  on the box mutant m1 is its control.
- `fold_look.py` (S1503): every lab page as every login, old beside new; 12 saved copies of the layers gone, as planned; one named as itself.

Install (the box): in Termius `publish S1504`. Undo: `bash undo_s1504.sh`. Every name and number in this kit is made up.
