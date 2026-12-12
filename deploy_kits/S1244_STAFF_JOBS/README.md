# S1244_STAFF_JOBS — Sukhveer's jobs (Scan App S683, 12-Dec-2026)

His OK 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK (boards Jobs, Count, Flow — FINAL), his "Start" 22:08 IST 12-Dec.

**What it adds** — NEW `/root/assetapp/staff_jobs.py`, mounted by ONE guarded block in `/root/assetapp/scanapp_home.py` (b709ef05 → 50b48cf9):
- **Sukhveer's page** `/scanapp/staff-jobs/mine` (Devanagari, the phone): रोज़ · हर हफ़्ते (Monday diesel %) · हर महीने 1–5 (the stationery count, battery care for the generator and the two inverters — water, terminals, ठीक or समस्या with a line). A card turns green when done.
- **His count screen** `/scanapp/staff-jobs/ginti`: the "counted monthly" items and the Lab shelf; saves into the same counts the Stationery page reads (`stationery_count`, `stk_shelf_count`).
- **Your page** `/scanapp/staff-jobs` (also Go to › 4 · Sukhveer's jobs): due now · late · next, Monday diesel by week, battery care by month, battery problems with "Seen", + Add a job, and the switch.
- Battery care with water ticked marks the Batteries page's "Inverter water" upkeep done; a "problem" shows on your Batteries page until you mark it seen.
- Doors: `/scanapp/staff-jobs/api/line` (his morning line; your Needs-you line) and `/scanapp/staff-jobs/api/tile` (your portal tile) — used by the parent's kit S1245.

**Switch**: installed OFF (`sj.on` absent). "Switch on for Sukhveer" on your page; the day you switch on is the start line — nothing from before it is ever late.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1244kit && \cp -rp /root/deploy/repo/deploy_kits/S1244_STAFF_JOBS /tmp/s1244kit && bash /tmp/s1244kit/install_S1244_STAFF_JOBS.sh
```

**Undo:** `bash /tmp/s1244kit/undo_s1244.sh` — scanapp_home.py back from `.bak_S1244_b709ef05`, staff_jobs.py taken out (kept as `.off_S1244_<time>`), restart. Its tables stay, unread; counts he saved stay (they are real counts).

**Proof:** walk 38/38 twice on the real app with made-up rows (a far-future Monday), control on the live files 34 red; the earlier walks S1229 · S1216 · S1215 · S1214 · S1235 say the same with and without the new files; the live shape on a copy of the database; rehearsed on a made-up root.
