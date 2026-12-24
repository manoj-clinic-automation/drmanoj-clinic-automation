# S1602_LAB_TEST_RUN (NK Pathology, session 766, 24-Dec-2026)

His 19:52: "Now proceed with the kit 2." Kit 2 of the report check (D1640): the TEST patient run. Mock-up https://claude.ai/artifact/MxuvvTbUGGsbu8wFVgfR8z .

NEW `/root/finance/lab_test_run.py`:
- `/finance/lab/tools/labmate/report/testrun` (him, Dr Bhawna): for each agreed package, its staff sheet and the check of the newest bill named TEST that
  books it, from the result lines Labmate's copy brings to lab.db: A missing / extra test, B the same test twice, C a value in another test's row, a value
  other than the sheet's, nothing entered, no unit or a unit written wrongly (mgm, pgm, Iu), no normal range, a range back to front, E the order the lines
  were made in. Bill numbers shown as the last four only.
- `/testrun/sheet?p=<package>` (Hindi, the lab staff too): what to type for each test, every value different, one high and one low in each section; the
  worked-out lines (globulin, A/G, VLDL, indirect bilirubin, ...) given the value that agrees with the others. Ranges, decimals, units and the usual word
  are counted from Labmate's own lines (never the TEST bills'); a profile Labmate's list does not open (the haemogram) and a report part (urine) are opened
  from the lines Labmate makes for them. Made the first time it is opened, then KEPT in `lab_test_sheet` (the check compares with the sheet typed from).
- `/testrun/do` POST {act: renew, p}: a new sheet (owner or desk login).
`/root/finance/lab_report_check.py` f6f4a3d0 -> TO: a way from Report fixes to the run. `/root/finance/lab_door.py` 70e81616 -> TO: MOUNTS line S1602 after S1595 (40).

Not in this kit: what only the print shows (page breaks, fonts, marks and order as printed) -- the PDF road, after the lab PC survey j_printroad_S766.
Labmate is never written. Install: `publish S1602`. Undo: `bash /root/deploy/repo/deploy_kits/S1602_LAB_TEST_RUN/undo_s1602.sh`.
Proof: walk_s1602 54/54 (S1601's 47 kept + N12-N18), control (the old files) 7 red, mut_s1602 36/36 red; installer rehearsed dry / red at 4 / red at 5 /
install / again / undo / drift on a made-up root.
