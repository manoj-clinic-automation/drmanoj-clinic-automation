# S1372_RM_CONSOLE_UPKEEP — kit S1372 · Scan App session 713 · 15-Dec-2026

**What it is.** The owner's words 07:36 IST 15-Dec (the parent's `parent_S710_scanapp_rm_line`): his console's R&M line named the Genset's service of 28-05-2027 while the scooty's upkeep is due 09-Jan; "Renewals should also come here".

**Cause.** `rm.console_line` read only the repeating R&M jobs; the scooty's date is a Service log's 'next due' (S1213), which the portal tile (S1226) and the R&M page (S1228) already read.

**The change.** `/root/assetapp/rm.py` 2387c634 → TO: ONE appended block (`block_s1372.py`), rebuilt on the box (`make_s1372.py`). `console_line` re-bound: the earliest of both sources ('upkeep overdue' when past) + the nearest open item of the Renewals list (R&M's own upkeep items left out). Read only; no data step; any fault = the line as it was. The parent's console reads it as before; no file of the parent's is touched.

**Proof.** `walk_s1372.py`, the file loaded by path as the console loads it, on a read-only made-up database: kit 8/8, control 5 red. Rehearsal: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift.

**Install:** S1371's one line runs this after S1371 (its README). **Undo:** `bash /tmp/s1372kit/undo_s1372.sh`.
