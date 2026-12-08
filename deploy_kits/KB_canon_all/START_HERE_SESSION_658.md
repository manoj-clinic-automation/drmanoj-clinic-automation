# START HERE — SESSION 658 — written at the S657 close (the NK Pathology chat), 08-Dec-2026

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** `deploy_kits/KB_canon_all/OPEN_ROUTINE_v1.md` — connections, **session 658 is RESERVED for the NK Pathology chat** (take it on `board/_numbers` by a pinned write as the first act — not `session_next`), the board, the day page. Probe counters with a `where` query (`D_next > N`) instead of reading the board whole (F-2072).
2. **Read:** the Runbook's **§2N**, `S657_BUILD_BRIEF.md`, the Archive's §S657 (Labmate's layout as read on the server), `S365_NK_LAB_DATA_PLAN_v2.md` §3–§5.
3. **The work — kit S1190_LAB_DISCHARGE_REGISTER (taken at S657, board v3632), in this order:**
   a. **The old Labmate files (F-2073).** A signed lab-PC job lists `E:\Labmate982\*.mdb` (name, size, date) — list first, extension checked, count capped (F-1044). Then one job sends the files holding 2024 and 2025 to the server once — named `labpc_<a past date>_…zip` so the newest-copy logic never takes them; each is read into the database at once (snapshots are pruned after 30 days by file age).
   b. **The lab database** `/root/labdata/lab.db` (SQLite, NK's own): bills from every copy (keyed source + refno; date, name, age, sex, company, net, Oth_refno, tests from `resultvalue1` + `TEST`), admissions loaded once from his `AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx` (it reaches the server through Drive — he drags it; read by `/root/finance/records_drive.py` with the box's service account; never through the cloud workspace, F-2070), DTH payments. A bill joins an admission on name + IPD inside the admission's dates; name alone → "check" (A-D258). Aug–Dec 2026 admissions take their IPD from Labmate.
   c. **The download** (his login): Excel of a chosen financial year / scheme / pending / period — each admission one collapsible line, its visits (date, tests, amount) under it, **no bill numbers** (D1328); the v2 workbook's layout otherwise. **A mock-up with made-up rows first**, for his OK.
   d. Walk on made-up data offline (the session's safety check refuses reading `lab.mdb` in the device VM — do not work around it); the live-shape walk on the server inside the install; one detached server line from him.
4. **The reader on the server:** `/root/labdata/rvenv/bin/python3` (Python 3.9, `access_parser`); wrap `access_parser.access_parser.AccessTable._parse_memo` to return empty on failure (Labmate's memo fields break it). `patient.date` and `net` are text; Oth_refno shapes in the Archive §S657.
5. **Rules:** no patient-bearing Drive file through the connector (F-2070); `lab_sign.py` with `python3 -B`; the parent's files (finance_app mount, portal tiles, DUTY_MAP) need a PLANNED line on `board/_numbers` first; Release A of the plan v2 continues after S1190.

*His open questions (plan §10) still stand; none blocks S1190.*

*Written at the S657 close, 08-Dec-2026 ~14:xx IST.*
