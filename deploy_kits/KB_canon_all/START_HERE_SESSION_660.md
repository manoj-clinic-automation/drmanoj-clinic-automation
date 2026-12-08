# START HERE — SESSION 660 — written at the S659 close (the NK Pathology chat), 08-Dec-2026

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** `deploy_kits/KB_canon_all/OPEN_ROUTINE_v1.md` — connections (`D:\Downloads`, `D:\dr-manoj-git`, `F:\ClinicBackup`), **session 660 is RESERVED for the NK Pathology chat** (take it on `board/_numbers` by a pinned write as the first act — probe with a `where` query, never read the board whole, F-2075), the board, the day page.
2. **Read:** the Runbook **§2N** (what is live, where things are, the backlog), `S659_BUILD_BRIEF.md`, the Archive §S659, the plan `S658_NK_BUILD_PLAN_FINAL.md` §0 (rules) and §1 K2. Do not re-open a technical choice the plan has made; his rulings: plan §7, D1329, D1331, A-D260.
3. **The work — K2b = kit S1194 (take it on the board first):** the discharge download page `/finance/lab/discharge` exactly as the APPROVED mock-up https://claude.ai/artifact/9sDniSV5KBFLSwdNs7QqeJ (his "Mockup is good, proceed" 17:12 08-Dec):
   a. Read whole first: `/root/finance/lab_door.py` (1410793e, from the newest bundle) and how `finance_app.py` mounts it (`lab_door.init(app, db)`, ~line 13372); the owner check — `finance_app.current_user()` and `darpan_app._owners` (setting of owner logins). Mount the page's routes through `lab_door.init` (NK's own file) — no `finance_app.py` change; the install restarts the finance service (detached line).
   b. The page reads `/root/labdata/lab.db` read-only (`mode=ro`): `admissions`, `admission_bill`, `bills`, `bill_tests`, `stmt_lines`, `dth_payments`, `admissions_labmate`. English. Filters FY / scheme / period / not yet paid / find; four tiles; the register (admission line → visits: date, tests, amount, match; **no bill numbers**); the not-yet-paid tab; the matching report with the three lists (no visit 341 · Labmate-only 366 · name-only check 102).
   c. **Excel of the view** in the v2 workbook's layout (one sheet per FY + scheme, admissions with grouped visit rows, a Pending sheet) — check which python of the finance service has `openpyxl` before relying on it.
   d. Fix `lab_k2.py report`'s per-FY counts (COUNT DISTINCT a.id) in the same kit.
   e. Walk on a made-up `lab.db` (never the real one in the device VM); the live-shape walk on the server inside the install; read live in his login (built-in browser, `/finance/api/whoami` first).
4. **Then K3** (the lab staff app — mock-ups of its two Hindi screens first; `lab.db` into the nightly state bundle + a restore drill before it goes live — the parent's `state_backup`, a PLANNED line).
5. **Rules:** no patient-bearing file through the Drive connector or the cloud workspace (F-2070); a lab-PC job prints counts and headings only; `lab_sign.py` with `python3 -B`; the parent's files need a PLANNED line on `board/_numbers` first; an installer takes a step's exit code from the step (F-2075).

*Written at the S659 close, 08-Dec-2026 ~17:4x IST.*
