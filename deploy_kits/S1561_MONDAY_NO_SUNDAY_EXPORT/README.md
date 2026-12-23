# S1561_MONDAY_NO_SUNDAY_EXPORT -- no false Monday warning on the staff call list (the parent, S758, 23-Dec-2026)

His word 07:47: Sundays are mostly closed; Docterz is kept switched off for Sunday; a Sunday patient is entered by staff on Monday.
So no consultation export is due on a Sunday. The staff call list carries yesterday's unresolved missed calls and, when the Docterz
visits are not in up to yesterday, warns "Docterz visits are not up to date - a caller from yesterday may already have come".
Every Monday that warning was false: it asked for Sunday's export. From now on a Monday asks for Saturday's.

| file | was | what |
|---|---|---|
| `/root/portal/calls_staff.py` | f9c504fa | one line: the day the export must reach is Saturday when yesterday was a Sunday (4a015463) |

- F-2371 (Sunday 20-Dec's export "did not come") is no fault: nothing was due. `docterz_missing_alert.py` already says nothing about a Sunday.
- Proof: walk_s1561.py 8 green (the old line's Monday warning is the control, red); the installer rehearsed (dry, red at 4 and 5, install, again, undo, re-install).
