# S1433_LAB_LOG_TEST_NAMES
NK Pathology, session 730, 17-Dec-2026, his 'yes' 09:24. His report: an FNAC of 15-Dec "was booked but not showing in our system".
Cause (read-only job on the lab PC, 17-Dec 09:12): our pages name a bill from Labmate's result lines. Labmate holds no line for a test whose
result was never saved in it -- FNAC, PAP, biopsy, reported outside Labmate: 17 of 845 bills since 08-Oct. Labmate's own log does hold the test.
- lab_journey.tests_of: a bill with no test line is named from the latest A / M line of the log (lm_activity.booked_test, which the server
  already copies), matched to Labmate's code by name, short name, or either cut at 20 letters; what the list does not hold stands as written.
  The old alert "Test not entered in Labmate" closes by itself; a bill whose log is empty reads as before.
- every needle test is written FNAC ("we write these as fnac, not ultrasound guided"): lab_journey.every_day, lab_activity.short.
Not changed: the rates page and the lists for Labmate keep Labmate's own names; the DTH discharge sheet's test column.
Pins: lab_journey.py 63c9fafb, lab_activity.py 9fcf07f5 -> TO_PINS.md5. Undo: undo_s1433.sh.
