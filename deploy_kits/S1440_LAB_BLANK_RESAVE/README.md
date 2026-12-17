# S1440_LAB_BLANK_RESAVE
NK Pathology, session 730, 17-Dec-2026, his report 17:10: today's lab no. 6 has its tests in Labmate, our pages said "Test not entered".
Cause (read-only job on the lab PC, 17:28): the bill was made 16:56, its five tests added 16:57:16 (charge 3,100), and saved once more at
16:57:42 without touching the tests. Labmate then leaves the test list blank in its log, and S1433 read only the latest line. In 90 days 124 of
1,194 bills saved more than once end with such a blank list, the charge the same in all 124. It shows only until the first result is saved.
- lab_journey.log_tests: the last line that names the tests, when the charge has not changed since; else nothing is guessed.
- lab_activity.Log.rows: a blank list with the same charge = the same tests, so a plain re-save is no longer told as "tests removed".
Pins: lab_journey.py a3520952, lab_activity.py 18ca62e1 -> TO_PINS.md5. Undo: undo_s1440.sh.
