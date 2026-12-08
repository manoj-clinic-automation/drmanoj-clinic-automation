# S1196_LAB_TEST_DESC — test names on the discharge page's visits, from Labmate's description column only

NK Pathology, session 660, 08-Dec-2026. S1195 went RED at its own [5/6] and put itself back: Labmate's TEST table has a
column `name` that holds a FONT (Arial, Verdana), and S1195 read names from it first; its code column (`booked_code`)
meets 131 of the 368 codes on bills.

- `/root/finance/lab_discharge.py` 468d10d1 (S1194) → 70715951: test_names finds the code column by the visits' own codes;
  names ONLY from description columns (desc, test_desc, description, testname, test_name, tname, tstname, desc1); a value
  that is a font name is never taken. A code that no row meets stays shown as the code. One restart of clinic-finance.
- [5/6] gate: no name a font, at least a quarter of the visits' codes named. Then it PRINTS the shape of Labmate's test
  tables (tables with code/test columns, which columns start or end the codes not met, samples) for the step that names
  the rest — test master and headings only, never a patient name.

Walk 19/19 (font decoys in the `name` column, one font not on the guard list); S1195's file on it red at W8; control 8/8.
Undo: `undo_s1196.sh` (back to S1194).
