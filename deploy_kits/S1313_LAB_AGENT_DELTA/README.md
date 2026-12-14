# S1313_LAB_AGENT_DELTA — the lab PC sends a small update about every 2 minutes (NK Pathology, session 701, 14-Dec-2026)

**Why.** His 06:52: a Labmate entry should be on the lab pages within a minute or two. The full copy of Lab.mdb (83 MB, read in 40–66 s) goes at most every 5 minutes.

**What changed, on the lab PC (LABPC) only.** The agent went from S655.4 c536ee02 to **S655.5** 993b43e1, made by `make_agent_s1313.py` (anchored edits). It is joined by `lab_delta.py` d302ed4e and `libs\access_libs.zip` a6034769 (access_parser + construct + tabulate).
- Once Lab.mdb has changed and stayed still for 20 s, `lab_delta.py` runs at low priority on its own copy of the file. It writes a zip holding DELTA.json: the bills dated in the last 2 days (or printed or reported in them), their receipts and tests, and the log lines after the last one sent.
- The agent then sends it by the copies' signed road. Never two within 110 s, never in the minute a full copy took. The full copies go on as before.
- The server half is S1312, installed 07:34.

**How it went.** The signed job `j_agent_S1313` was put in Drive `ToLab\jobs` at 07:35. The heartbeat at 07:36 said S655.5. The job is not kept here: `make_jobs_s1313.py` remakes it from `labpc/` + `was/`, and lab_sign.py signs it on manojz.

**Proof.**
- `walk_s1313.py` 9/9; the mutants nosettle, nogap, nominute, keepall, nolog and notests are each red.
- The S1250 walk 21/22 (the version line only).
- The real-data test job `j_deltatest_S701` (07:19): 24 bills · 196 tests · 96 log lines · 8 KB · 69 s.

**Undo:** sign `j_undo_S1313.py` (puts S655.4 back) and put it in `ToLab\jobs`.
