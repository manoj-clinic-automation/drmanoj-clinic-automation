# S1481_NIGHTLY_UNFINISHED — the parent, S738, 19-Dec-2026

**The fault.** On 19-Dec the 03:10 nightly on manojz was cut by a PC restart after its first report (03:21). The log-on task (03:36) read that one report and said "already happened": no SSD mirror, no PC state, no canon sums, no unread lists.

**The repair.** `D:\Downloads\_kbtools\nightly_guard.py` 7de61771 -> 51d02fe6. The night counts as done only when all five reports are today's. Cut short = the whole night runs again, at log-on or 07:30; still going (under an hour, no restart since) = left alone; at most two re-runs a day.

**Placed by the assistant through the file tools, 19-Dec. Nothing to run.** Backup beside it: `nightly_guard.py.bak_S1481_7de61771` (undo = copy it back). No server file.

Proof: `python walk_s1481.py nightly_guard.py <the old file>` — 12 checks; the control (the old file) skips the cut night.
