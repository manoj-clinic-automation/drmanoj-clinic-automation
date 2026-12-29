# S1712_CLINIC_REVENUE_PAGE — the clinic's revenue page, from 1-Apr-2026 (the parent, S812, 29-Dec-2026)

His words, 29-Dec 12:18: *"Finance dashboard sort of setup of clinic as on nk pathology from 1st april 2026, as all docterz data is available - automations"*; 12:33: no Patients tab, no costs (a separate Expenses page later); 15:20: *"Sunday should be marked separately, and my non-working days other than Sundays, and non-working shifts, morning or evening"*; 15:24 **"build"** on mock-up `https://claude.ai/artifact/5HewTiyMALwEjwBWGbWweh`. Plan: `claude/S809_CLINIC_REVENUE_REVIEW.md` (D1738).

**The page** (NEW `/root/finance/clinic_revenue.py`, his login only — the console's gate, checker of `packs`):
- `https://followup.dr-manoj.in/finance/clinic/revenue` — **My revenue**: net revenue, consultations, X-ray, procedures (with counts); money in by head and payment mode (cash · online · card · split); against the month before; physiotherapy kept apart (Bhati's, not the clinic's income). Month arrows, Print.
- `/year` — **The year**: FY 2026-27 a line a month: days, days off, patients, the three heads, revenue, per day, against the month before.
- `/work` — **The month's work**, day by day: Sundays (grey), his days off (blue, from `clinic_off_day`), a shift off (a working day with patients in one shift only), a working day with no Docterz report (red), a day Docterz's report carried a note on (amber).
- `/settings` — what the figures are, what runs by itself (read-only). `/api?m=YYYY-MM` — the month as data.

**One number everywhere:** from 15-Jun every day is `finance.db` `clinic_day_revenue` + `clinic_day_line` — the table the console's month view and the accountant's pack read. 1-Apr → 14-Jun and 17-Jun (the server never got 17-Jun) are NEW `/root/finance/clinic_rev_old.json`: **day totals only**, made once in the device VM from his Docterz export on manojz (X-ray = Laboratory + Radiology, net of discount; revenue = Bill Amount) — no patient, number or ID. A day both hold: the server's wins (16-Jun: the export shows ₹1,300 more X-ray). Read-only: nothing writes a table.

**The mount:** `/root/finance/clinic_money.py` ac8e8a7d → TO_PINS: one guarded block at the end of `init()` mounts `clinic_revenue` (a fault prints and every other page keeps serving).

**What already runs by itself (no new job):** the nightly Docterz read (`docterz_ingest`), a working day not in → the 08:00 mail and the 08:15 phone alert (`/root/portal/docterz_missing_alert.py`), days off from his word (`clinic_off_day`).

Install (phone): `publish S1712` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1712_CLINIC_REVENUE_PAGE/install_S1712_CLINIC_REVENUE_PAGE.sh`
About a minute; restarts clinic-finance once. Undo: `bash /root/deploy/repo/deploy_kits/S1712_CLINIC_REVENUE_PAGE/undo_s1712.sh`.

**Proof (offline, the 29-Dec copy, in the device VM):** `walk_s1712.py` 12/12 on the new files (the four pages for every month April–December, 27 pages; July onwards equal `clinic_day_revenue`'s own sums head by head; every month's modes add up; April ₹3,88,250 and June's export + server days; December's four Sundays, 10-Dec his day off, 7-Dec evening off; a working day taken out of the copy shows red; another login refused 403). Control (the live files): 12 red. Rehearsal of the installer on a made-up root: DRY, forced red at [4/5] and [5/5] put back, install, ALREADY INSTALLED, undo, drift stops at [2/5].

**check: none** — the page's doors are read by the 05:45 login walk as before.
