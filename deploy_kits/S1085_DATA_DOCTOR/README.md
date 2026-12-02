# S1085_DATA_DOCTOR — Sanjeevni, S603, 02-Dec-2026 (the owner 19:21–19:46 IST)

**His words:** "analyse that despite a single spine why the data is still so bad ... and any other errors are still there" → the plan's
first step, "go" (19:46).

**What it is:** the nightly check — read only. `/root/finance/data_doctor.py` runs at 00:20 IST (after the spine and the stock of record are
built) and asks, through the ONE readers only, whether the estate agrees with itself:
- **G1 GHOST_ROW** (red) — a Stock check row whose name Marg's newest full closing does not print (the ANKLE BINDER TYNOR XL kind).
- **G2 UNROWED** (red) — a name Marg's newest closing prints with no Stock check row.
- **G3 DOUBLE_ROW** (red) — two Stock check rows that are one product (the same words in another order).
- **G4 CLIPPED** (amber) — names of the newest closing that share one 20-letter key (one figure for two products).
- **G5 LEDGER_GHOST** (amber) — a gone name the item ledger still shows with an old figure (the L S BELT "7" kind).
- **O1 FALSE_CARRY** (red) — an open carried-forward line whose order line the purchase flow does not read as short.
It writes only its own tables `doctor_run` / `doctor_finding` and `logs/data_doctor_latest.txt` — the report reaches Claude with the
nightly database copy; the owner is never shown it. A check that cannot run is a finding (CHECK_FAILED), never a crash.

**Proven:** `walk_s1085.py` 12/12 on the 02-Dec copy with a made-up spine of the record's own names and planted faults (each check finds
exactly its planted fault; the copy's real three double rows and three false carries found; a clean closing quiet; no spine = one
CHECK_FAILED; no business table touched — 471 tables, row counts equal). Rehearsal on a made-up root with a fake crontab 9/9.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1085kit && \cp -rp /root/deploy/repo/deploy_kits/S1085_DATA_DOCTOR /tmp/s1085kit && bash /tmp/s1085kit/install_S1085_DATA_DOCTOR.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1085_DATA_DOCTOR/undo_s1085.sh`
