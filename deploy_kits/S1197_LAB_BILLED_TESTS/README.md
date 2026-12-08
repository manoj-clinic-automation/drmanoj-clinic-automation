# S1197_LAB_BILLED_TESTS — each visit lists the tests BILLED, by name

NK Pathology, session 660, 08-Dec-2026 (his "Go" 18:28). Seen at S1196's [5/6]: Labmate's result lines (resultvalue1)
are PARAMETERS (Hb, TLC, bilirubin ...) carrying the billed test in `BookingTestCode`; the reader kept only the
parameter code, so the page listed parameters and group heads (G00) mixed with names.

- `/root/labdata/lab_reader.py` f9a8af93 → 1bd2239d: `bill_tests.booked` = BookingTestCode on every read (column added
  by `connect`; the reader's own INSERT now names its five columns — caught by this kit's walk: the old INSERT fails
  on a sixth column); `rebook()` fills it ONCE from the copies held (newest live per source + every archive copy in
  keep/; resultvalue1 only; no bill touched); report line "result lines with their billed test".
- `/root/finance/lab_discharge.py` 70715951 → 6940c99e: a visit's tests = its billed tests by name (TEST.booked_code → desc);
  a bill with no billed code keeps S1196's reading.
- Undo (`undo_s1197.sh`): the page back; the reader back AND `bill_tests` rebuilt to five columns with `booked_rule`
  removed — both inside the reader's own lock (`undo_db_s1197.py`), so the S1193 reader never meets six columns.

Walks: page 19/19 (result lines as parameters with their billed test); reader 8/8 on made-up Labmate copies (capture,
the one-time fill on an old database from live + keep/, once only, no bill changed, a copy gone named, an old copy
with no BookingTestCode, the report, the undo then the S1193 reader — `was/lab_reader.py`, f9a8af93 — reading a new
copy). Control 12/12. [5/6]: a reader pass (the fill), then the live page: ≥ 4 in 5 Labmate visits list their billed
tests, ≥ 9 in 10 billed codes named, no font name.
