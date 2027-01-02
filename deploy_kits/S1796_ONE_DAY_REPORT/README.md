# S1796_ONE_DAY_REPORT — the stock of record reads a purchase report of one day (Sanjeevni S830, 02-Jan-2027; F-2575)

On the 1st of a month Marg titles its purchase reports "AS ON 01-01-2027" instead of "FROM .. TO ..". The spine's readers knew only the second form: no period was read, and the builder stopped on an error at every run since the first such export of 1-Jan (18:36). The state file was written only at a passed or a failed gate, so nothing turned red; the last good spine (1-Jan 18:42) stayed in place.

- `marg_read.py`: one `title_period` for the three purchase titles, both forms.
- `spine_build.py`: a purchase report whose title names no period is set aside by name; a build that stops on an error writes the state file as failed, so the health page turns red at once.
- `spine_evidence.py`: a reading its own report refused is read again, once, by each new reader version.
- `selftest_spine.py`: 9 checks more.

Selftest 80/80; the files before it stop at check 72. Built on the live archive of 614 exports: gate green. Undo: `undo_s1796.sh`.
