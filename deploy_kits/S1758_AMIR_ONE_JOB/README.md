# S1758_AMIR_ONE_JOB — Amir's page: one job, one button; every stock voucher worked out live (Sanjeevni S830, 31-Dec-2026)

His words of 31-Dec (D1776, D1777): a simple worker gets one clear instruction, no extra lines; no wrong voucher may reach him; the last step is export -> the system checks -> it asks again only if needed; reception's marks of the month's list reach him as jobs.

**What Amir sees** on `/finance/amir`: one job at a time, in this order — punch · bills to enter (each with its paper) · questions about a scan · corrections, one bill at a time · reception's marks of the month · returns, one-time jobs, rates, expired · STOCK RECEIVE · STOCK ISSUE (at most six lines each) · the month's payments · the reports, with their dates. Then a waiting screen with a tick for each report, and "आज का काम पूरा ✓". A bill or a correction still wrong in the new report comes back by itself. His old step links open this page.
**The vouchers** (`amir_vouchers.py`, the one place): nothing is frozen. A pair = a batch below nothing beside one with stock, only when the item's batches add up to Marg's own closing. A write-off = the owner's tap, only while the count still holds (`amir.count_days` 7, or nothing moved since), never more than he approved, never while a bill waits. Anything else is HELD, with its reason, on the owner's page `/finance/amir/day`. After his tap a line waits for Marg; Marg's closing says which voucher went in, and only what is missing is asked again.
**The faults closed**: F-2553 (a Batch Stock printed in shop hours: the later sales of that day are taken off now) · F-2554 (a bare ISSUE without its RECEIVE) · F-2555 (a write-off frozen at the tap).
**The owner** opens `/finance/amir` from his own login and walks through the jobs; nothing he taps there is saved.

**Files** (/root/finance): NEW `amir_page.py` (table amir_job_tap), `amir_vouchers.py` (table amir_voucher_tap); amir_day.py (facts, the owner's page and the old taps' rows unchanged; the home and one new door hand over), expiry_watch.py (F-2553; its own vouchers retired while this is on), amir_visit.py (the visit report names the same jobs).
**Data step**: the open rows of stock_batch_fix are closed as superseded; a write-off closed on a tap that Marg never showed waits again (DFO MR).
**Switch** `/root/finance/_off/AMIR_ONE_OFF`: the seven steps exactly as before.

**Proof** `walk_s1758.py` 37/37 on a copy: first the day's own facts, read only (every voucher line against Marg's batches), then one made-up visit tap by tap, the next morning's answers in four ways (both in, none in, only one in), and a month end. Control on the live files 3/37. Walked on 31-Dec, 1-Jan and 4-Jan. Against Marg's own minus list of 27-Dec the new method gives the same figures.
**Install** `publish S1758`. **Undo** `bash /root/deploy/repo/deploy_kits/S1758_AMIR_ONE_JOB/undo_s1758.sh`.

check: none — `/finance/amir` and `/finance/amir/day` are already in the crawl; the visit report and the doctor read the same rows as before.
