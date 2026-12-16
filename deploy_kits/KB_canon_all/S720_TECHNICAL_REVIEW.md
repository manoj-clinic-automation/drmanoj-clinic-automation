# S720 — TECHNICAL REVIEW OF THE PARENT PROJECT (D1470) — reading only

**The parent · session 720 · 16-Dec-2026 · Fable 5.2.** Nothing on the server was changed: no kit, no install, no setting.
**Read from:** the 16-Dec nightly code bundle (03:22 IST, 614 files, every one of this project's 15 pending pins confirmed by hash) · the 16-Dec database copy (opened in the device VM only, table names and counts only — D656) · the live pages, opened from the owner's login 08:00–08:20 IST and timed.

---

## PAGE ONE — for the owner

**The short answer.** This project's system is sound and fast. It is not fragile. What it has is the mark of four months of quick daily changes: new work laid on top of old work instead of being written into it. That is safe day to day, but each new change takes longer and is easier to get wrong — yesterday's missing "way back" and "Log out" were exactly this. The clean-up removes the layers without changing a single screen.

**What I found**

1. **Layers.** 103 pieces of this project's code have been re-written on top of themselves, 157 times in all, the deepest six deep. Most of it sits in five files: your Command console, the notices, the patient record page, the X-ray pages and the portal home.
2. **The same thing written several times.** The "way back" bar exists as 13 separate pieces in five files. The page frame (heading, back link, style) is written afresh in 16 page files. This is why one home had Log out and another did not.
3. **Unused files.** 40 old files (about 8,900 lines) sit in the live folders and nothing uses them: three old copies of the portal, nine one-time fix scripts from September, test probes.
4. **Speed.** I opened and timed 140 of your pages and their data calls. Nearly all answer in under a quarter of a second. One is slow: the **Call Console**, 1 second for today and up to 2.3 seconds for an older day.
5. **Timed jobs.** The server runs 163 timed jobs, about 15,900 runs a day. Half of them (86) are set to start at the same instant, on the hour. At each five-minute mark measured (08:10, 08:15, 08:20) one request to the finance pages took 1 to 2 seconds instead of 0.06; between the marks, never.
6. **One old route.** The Call Console still gets its list by reading the Google Sheet, although every call is already on the server the moment it ends. Last night's fix covers the call-back lines; the main list still comes the long way.

**What I propose, in this order**

| # | What | Installs |
|---|---|---|
| 1 | Call Console: make it open fast (his words 08:17 and 08:22, 16-Dec: moved up, first) | 1 |
| 2 | One common frame for every home: way back, Log out, old tiles, alert bar — written once | 2 |
| 3 | Shivani's home, then Alisha's — not delayed | as planned |
| 4 | Fold the layers, one file at a time: portal home · Command console · notices · patient record page · X-ray pages · four smaller files | 7 |
| 5 | Move the 40 unused files out of the live folders into an archive folder (nothing deleted) | 1 |
| 6 | Timed jobs: spread them off the same instant, give each a time limit | 1 |

**About 12 small installs, two a day at most — six to seven working days, fitted around the homes.** Before each install the pages it touches are saved and compared with the new ones, character for character; each has a one-line undo.

**What you will notice:** nothing, except the Call Console opening faster. That is the test of a clean-up.

**What I advise leaving alone.** The largest files (the finance app, the staff register, the staff ledger) are big but not layered — no re-writes inside them. Splitting them would be risk without gain.

**The other projects**, measured the same way, for your decision on their reviews: Sanjeevni is the most layered (247 pieces, 366 re-writes, the deepest 12 deep), then the Scan App (88 / 147, deepest 11), then NK (38 / 69, deepest 9, after this morning's work on two files). *His word 08:22: Sanjeevni's own work is under way (its plan V2 and a consolidation architecture plan); NK's was done this morning. The Scan App remains.*

---

## DETAIL

### 1 · Size (this project's files in the bundle)

286 Python files, about 218,600 lines (tools and tests included). The large ones: `finance_app.py` 13,750 · `staff_register.py` 7,966 · `portal.py` 7,542 · `staff_ledger.py` 6,162 · `records.py` 4,878 · `packs.py` 4,631 · `surgery_cases.py` 3,865 · `calls_console.py` 3,603 · `slip_log.py` 3,333 · `owner_console.py` 2,969 · `day_check.py` 2,908 · `xray_film.py` 2,725.
509 routes (308 answer a GET). `finance_app.py` mounts 39 modules. `finance.db`: 518 tables, 14 views, 210 indexes, 74 MB.

### 2 · Layers — who re-defines what

The house idiom is `_x_before_sNNNN = x` followed by a new `def x(...)` that calls the old one. Every layer is live: a call passes through all of them, in the order the kits were appended.

| file | functions layered | deepest chain |
|---|---|---|
| `finance/records.py` | 14 names, 29 re-bindings | `check_items`, `_floor_items`, `_old_item_html` — 6 each; `xray_actions` 3 |
| `finance/owner_console.py` | 16 names, 35 re-bindings | `ORDER` re-built 10 times; `sec_needs` 5; `init`, `sec_work`, `sec_sanj`, `sec_papers` 3 each |
| `finance/owner_notice.py` | 3 names, 11 re-bindings | `collect` 5, `_payload` 5, `_tick` 4 |
| `portal/portal.py` | 18 names, 22 re-bindings | the `home` route re-bound 4 times (S1321, S1332, S1353, S1397) + `_home_blocks` 3 |
| `finance/xray_film.py` | 14 names, 19 re-bindings | 3; re-binds three of its own routes |
| `finance/check_screens.py` 9 · `slip_log.py` 6 · `month_jobs.py` 5 · `day_check.py` 4 · `hub_panels.py` 3 | | 2–3 |

Not layered at all (0 re-definitions): `finance_app.py`, `staff_register.py`, `staff_ledger.py`, `calls_console.py`. Re-pointing of one module's function from another module is rare in this project (51 cases, almost all test or path overrides); the layering is inside files, plus Flask route re-binding (`home` ×4, `aaj_kaam.aaj_page`, `physio_book` ×2, `xray_film` ×3, `salary_lock`).

**Truly dead definitions are few:** 4 functions, 114 lines (`packs.py` `pack_rows`, `send_pack` — earlier copies; `physio_book.py` `_clinic_tab`, `_home_tab`).

### 3 · The same thing written more than once

- **The way back / home bar:** 13 functions in five files — `portal.py` 3 (`_s1026_portal_bar`, `_s1353_bar`, `_s1353_bar_hook`), `staff_home.py` 4, `shavez_home.py` 1, `bhawna_home.py` 2, `staff_register.py` 3 — plus `home_foot.py`. Seven `after_request` hooks sit in those files.
- **The page frame `_shell`:** defined in 16 of this project's page modules, each with its own heading, back link and style; across the project seven files carry a "← Portal" link, two a "← Home", the rest none.
- **Small helpers copied:** 69 functions identical in two or more files (93 extra copies, 910 lines): `load_conf` and `make_session` in 6 backup tools, `_audit_safe` in 5, `_load_env` in 4. By name, `_setting`/`setting` is written in 21 files, `_dmy` in 14, `_now` in 12, `_connect` in 11.

### 4 · Unused

- **40 `.py` files, 8,875 lines, named by nothing** in the bundle (no import, no cron line, no service, no script): `portal_BACKUP_S139 / S158 / S159` (three old portals, 1,373 lines) · nine `patch_portal_*_s222–s225` and `install_launch_tiles_s223` (one-time patchers, already applied) · `wa/swap_key_s701.py`, `followup_tracker/replay2_s897.py`, `seed_take.py` (one-time jobs) · `waba_*` probes, `peek_*`, `trace_s698` · `finance_import_medical.py`, `finance_identity.py`, `ledger_statement.py`, `ledger_reconcile.py`, `prune_backups.py`, `clinic_upi_report.py`, `anomaly_baseline.py`. Some are hand tools; they belong in a tools folder, not beside live code.
- `wa/staff_ledger.py` (2,526 lines, v2.0 of S155) is an old copy beside the live `/root/staff_ledger.py`; three modules say `import staff_ledger` — which copy each one gets depends on the folder it runs from. To be settled first in step 10.
- `aaj_seed.py`: the `darpan.desk_*` rows (retired by S1380) — carried.
- Database: 93 empty tables; 14 tables no code names (the S184/S186 removal records and two shelf-gap tables — Sanjeevni's); 31 of 419 setting keys not named in code (migration marks). Server `.bak` files: 1,070 (0.59 GB) after the weekly tidy.

### 5 · Copies read late (F-2222's question: where is it written first?)

- **Calls.** A call is written on the server as it ends (`calls.db`, the call hook). The Call Console's list is built from the **Google Sheet** by `portal_console.py` (one build about 1.5 minutes; every 10 minutes, plus `console_kick.py` every minute 07–22) into `console.db`. **17 files name `console.db`** (two of them build it). S1394 laid the fresh calls over it for the call pages; the list, the counts and the other readers still take the copy.
- **The Command console** reads a saved reading (`console_reading.dat`, re-built every 4 minutes and on demand; the page shows its age). Sound as built.
- `report_cache_s1266.db` (warmed every 2 minutes 08–21) is read by Sanjeevni's stock pages only.

### 6 · Speed, measured from his login

140 addresses timed (55 pages, 32 data calls twice each, 53 more links from his portal, consoles and day pages). Median 60–116 ms. Over 0.8 s:

| page | time | whose |
|---|---|---|
| `/portal/console` (today) | 0.84–0.97 s | the parent |
| `/portal/console?day=…` (older days) | 0.9–1.0 s on three repeat loads (2.3 s once) | the parent |
| `/portal/console?span=30` | 1.7 s, a 3.3 MB page | the parent |
| `/portal/console/old` | 2.1 s, 2.1 MB | the parent (old page) |
| `/finance/amir` | 1.6 s | Sanjeevni |
| `/finance/porders` | 0.85 s, 299 KB | Sanjeevni |
| `/finance/lab/api/bhawna_home` | 0.58 s (was 10–17 s before S1399) | NK |

Static signs of whole-table reads in this project's SQL: 63 `LIKE 'prefix%'` filters (packs 15, records 11), 107 `substr(col,1,n) =` (portal 15, calls_console 11, packs 10) — NK's hint of this morning applies; with today's table sizes none of them shows on a page except the Call Console. Tables over 2,000 rows with no index: `audit_log` 5,805 (the parent's); the rest are Sanjeevni's (`stock_snapshot` 32,151 · `mi_run` 12,959 · `s577_shelf_gap` 9,966 · `s454_shelf_gap` · `purchase_audit` · `intent_signal` · `sale_bill_attrib` · `sale_item_review`).

### 7 · Timed jobs (crontab, 163 lines; 6 systemd timers beside)

- By owner (sorted by name, approximate): the parent about 100 · Sanjeevni about 30 · the hosting panel 16 · NK 9 · the Scan App 5.
- About 15,900 runs a day. **86 lines fire at minute 0** (the parent about 50, the panel 15, Sanjeevni about 14, NK 6); at the top of each working hour 60 or more processes start in the same second. 47 lines hold a lock; **none has a time limit.**
- Every minute: `console_kick.py` (07–22), `monthly_exports.py tick` (07–22), `evening_check.py` and `docterz_pickup.py` (19–22). Every 2 minutes: `inbox_retry.py`, `report_warm_s1266.py`, and NK's five lab jobs day and night (3,600 runs a day). Every 5 minutes: 12 lines on the same minute.
- **Measured:** a light request every 2 seconds from 08:08. Calm: 57–59 ms, never over 134 ms. 3 to 4 seconds after each five-minute mark one finance request stalled: 1,510 ms (08:10), 949 ms (08:15), 2,133 ms (08:20); the portal app was untouched at every mark, so it is not the processor — something holds the finance app alone, most likely an every-five-minute job writing `finance.db` (the nightly copy's journal mode reads `delete`). The sampler runs to 09:01 for the hour mark; the plan is in `S720_CLEANUP_BUILD_PLANS.md` section D.

### 8 · Open faults of this project

| fault | what | where it goes |
|---|---|---|
| F-2185 | the DTH laptop's heartbeat is watched by no health leg | one small install (a leg) |
| F-2180 | the lab card on Sukhveer's / Ranjit's home fills only at the 60-second refresh | with the common home frame |
| F-2152 | income tax: the data step's undo is not marker-based | at the next touch of `income_tax.py` |
| F-2135 | `gen_live_pins.py` cuts a pin's note and can lose the word DECLARED-PENDING | a tool on manojz — mine, no install |
| F-1848 | two manifest rows marked CURRENT name no file | paperwork at a close — mine |

### 9 · For the other projects' backlogs (found on the way; nothing of theirs touched)

- **Sanjeevni:** `/finance/amir` 1.6 s, `/finance/porders` 0.85 s · the most layered files of the estate (`scan_register.py`, `amir_day.py`, `order_rules.py`, `purchase_app.py`: 38–62 re-definitions each; one chain 12 deep) · the unindexed tables above · 14 tables no code names.
- **NK:** five jobs every 2 minutes through the night.
- **The Scan App:** `licences.py` re-binds one route four times; `asset_register_BACKUP_S158_pre_sso.py` in the live folder.

### 10 · The installs, in order

1. Call Console speed (moved up on his words, 08:17 and 08:22 16-Dec; `calls_console.py` is not layered, so it waits for nothing).
2. `home_frame` — one module for the bar, Log out, old tiles, alert bar, preview; the finance homes move onto it.
3. The portal and the staff register move onto it; the portal's four `home` re-bindings and three `_home_blocks` layers become one function.
4. `owner_console.py` folded (one `ORDER`, each `sec_*` written once).
5. `owner_notice.py` folded.
6. `records.py` folded.
7. `xray_film.py` (+ `xray_place.py`) folded.
8–9. `check_screens.py`, `slip_log.py`, `day_check.py`, `month_jobs.py`, `hub_panels.py` — two installs.
10. The 40 unused files moved to an archive folder on the server; the `staff_ledger` copy settled.
11. The parent's cron lines spread and time-limited — after a full day's measurement.
12. F-2185's health leg.

**The build plans for these installs (the frame's design, the fold recipe, each file's hazards): `S720_CLEANUP_BUILD_PLANS.md`, beside this paper.**

**Proof for every fold:** the pages the file draws are saved for a fixed set of logins and dates before the change and compared character for character after it, on a copy first, then live; the old file stays as `.bak`; one line undoes it. Only one project installs clean-up changes at a time (the board).

### 11 · What this review did not measure

Pages that need a patient, a date or a staff login were not timed (the patient record page, staff homes from their own logins). The cron stall is measured at few marks so far. Unused routes and unused page buttons were not traced. `staff_register.db`, `console.db`, `inbox.db` and `assets.db` were not opened.

*S720_TECHNICAL_REVIEW · the parent · 16-Dec-2026 · measuring scripts in the session's scratch, removed at the close; figures re-derivable from the 16-Dec bundle.*
