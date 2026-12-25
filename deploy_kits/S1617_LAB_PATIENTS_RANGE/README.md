# S1617_LAB_PATIENTS_RANGE (NK Pathology, session 771, 25-Dec-2026)

His 'yes' 14:48 to S770's small kit and F-2426.
- `/root/finance/lab_day_report.py` 11c71f7b -> TO: the day report's reception row reads "N patients not entered" (was "bills"), and the empty table
  "Every patient was entered at reception."; the report (https://followup.dr-manoj.in/finance/lab/check/report) and its Send open to Shavez too
  (finance setting `lab.report.logins`, default `shavez`; his login and Dr Bhawna's as before).
- `/root/finance/lab_critical.py` d1dd6c1f -> TO: F-2426 -- `far()` could not flag a value whose line printed no normal range (fasting sugar 1121).
  `usual_range()` gives the range the lab itself prints most for that test (its own code first; else every test of the same kind on the panic list;
  platelets, counts and calcium -- more than one scale -- never pooled); such a line now carries "check the entry in Labmate". Labmate only read.
- `book_since_s1617.py`: the Lab counter book 8401 - 8500 (added by S1614 on 25-Dec) counts from 24-Dec, so 8401 - 8404 are counted; once.
Undo: `bash /root/deploy/repo/deploy_kits/S1617_LAB_PATIENTS_RANGE/undo_s1617.sh` (the book keeps 24-Dec).
Proof: walk_s1617 86/86 on the box (walk_s1614's 81 kept + N46-N50), control (the old files) 4 red, mut_s1617 5/5 red; unit run 16/16 offline,
control red; installer rehearsed on a made-up root.
