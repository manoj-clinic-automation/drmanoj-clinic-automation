# S724 — TECHNICAL REVIEW OF THE SCAN APP (c1 of the clean-up plan) — reading only

**The Scan App chat · session 724 · 20-Dec-2026, 04:5x–06:0x IST · Fable 5.1.** Nothing on the server was changed: no kit, no install, no setting.
**Read from:** the 20-Dec nightly code bundle (03:26 IST, 658 files; every one of this project's 31 pins confirmed by hash, the three DECLARED-PENDING among them) · the live pages, opened from the owner's login (`whoami` read first: manoj) at 05:3x IST and timed. `assets.db` was not opened (it travels only in the 02:30 Drive bundle with its uploads; D656).
**The shape and the tools are the parent's S720 review (D1470): `chain_map.py`, `layers.py`, `chains.py`, `dups.py`, `routes.py`, run on this project's 35 files. Their outputs are beside this paper in `tools/`.**

---

## PAGE ONE — for the owner

**The short answer.** The scan app is sound and fast: every page you use answers in under 0.4 seconds, most in about 0.1. It is not fragile. What it has is the same mark the parent's review found, only deeper: five months of quick daily changes laid on top of each other instead of written into the file. Four of its files are now among the most layered in the estate. That is safe day to day; what it costs is that each new change takes longer and is easier to get wrong (F-2237 — the AMC form missing the paper it was built for — was exactly this kind of miss). The clean-up removes the layers without changing a single screen.

**What I found**

1. **Layers.** 168 pieces of this project's code are re-written on top of themselves, 421 times in all (the parent: 103 / 157). Taking out the test file, it is 154 pieces and 232 re-writes; the deepest chain is 11 deep. Five files hold almost all of it: **R&M** (`rm.py`: the start-up written 11 times over), **Stationery** (`stationery.py`: 36 names, the start-up 9 times, the stock page 4 times), **Procedure room** (`procroom.py`: the start-up 6 times), **the app itself** (`asset_register.py`: the paper-reading step written 7 times over, twice), and **the reader** (`claude_reader.py`). The Licences page re-points one of its own doors four times.
2. **The same thing written several times.** Eight small helpers are copied byte-for-byte across files (20 extra copies, 146 lines): the setting reader in 9 files, the number reader in 3, the month-shift in 5. Not a fault, a tidy-up.
3. **Unused files.** 7 old files (1,891 lines) sit in the live folder and nothing uses them: an old copy of the whole app from before the single sign-on (`asset_register_BACKUP_S158_pre_sso.py`, 1,261 lines), three one-time patchers from September, two probes and a test-deleter.
4. **Speed.** I opened and timed 107 of your scan-app addresses (66 pages and data calls twice each, then 41 links from your pages). Nearly all answer in 0.05–0.18 s. The slowest are the Stationery page (0.34–0.37 s, 106 KB), the scan-app home (0.22–0.33 s), and the bills list (0.16–0.24 s, 158 KB). Nothing is slow.
5. **Timed jobs.** The scan app has 6 lines in the server's timetable (the nightly backup 02:30, the renewals run 02:45, the reader's watch every 5 minutes, two hourly WhatsApp runs 9–20, the X-ray film order every 30 minutes). None sits on the hour mark; none has a time limit (the same as the parent's). Nothing to change here before the parent's timed-jobs kit.
6. **Data.** 112 tables are made by this project's code, with only 19 indexes. Today's sizes hide it (no page is slow); it is the first thing to look at if a page ever slows.

**What I propose, in this order (after the parent's clean-up, one project at a time)**

| # | What | Installs |
|---|---|---|
| 1 | Stationery: fold its 36 layered names into one copy each (the start-up, the stock page, the 'many' page) | 1 |
| 2 | R&M: fold (the start-up 11 deep, the tables, the vehicle context) | 1 |
| 3 | Procedure room: fold (the start-up 6 deep, the morning page and its save) | 1 |
| 4 | Licences: one door, one mount (the four re-pointings of the item page) | 1 |
| 5 | The reader (`claude_reader.py`): fold `clean` and the pharmacy prompt — Sanjeevni's S1439 touched it, so a PLANNED line and Sanjeevni told | 1 |
| 6 | The app itself (`asset_register.py`): the paper-reading step (`_s550_claude`, `_bg_extract`, 7 layers each) written once | 1 |
| 7 | The small ones: `renewals_one.py`, `sorting_desk.py`, `scan_checks_s441.py` | 1 |
| 8 | Move the 7 unused files out of the live folder into an archive folder (nothing deleted) | 1 |

**Eight installs, two a day at most — four working days.** Before each install the pages it draws are saved and compared with the new ones, character for character; each has a one-line undo. **The open faults ride on these kits, not inside them:** F-2237 (the AMC name) on the kit that next touches `asset_machine.py`; F-2106 (the genset's ₹0 line, "1 months"); F-1956 (an R&M job's Paid? and the desk); F-2011 (a placeholder name saved as an item). A fault repair is its own small kit, before or after the fold of its file, never mixed into it.

**What you will notice:** nothing. That is the test of a clean-up.

**What I advise leaving alone.** `sorting_desk.py` (5,089 lines, only 6 layered names), `clinic_papers.py` (0), `supplier_statement.py` (0), `batteries.py` (0), `asset_machine.py` (2): big but not layered — splitting them is risk without gain. The eight copied helpers: leave, or fold into one shared file only when a kit touches the file anyway.

---

## DETAIL

### 1 · Size (this project's files in the 20-Dec bundle)

35 Python files, 53,122 lines (`smoke_test.py` 1,097 and the old BACKUP copy 1,261 among them). The large ones: `asset_register.py` 7,355 · `procroom.py` 6,433 · `rm.py` 6,155 · `stationery.py` 5,981 · `sorting_desk.py` 5,089 · `licences.py` 2,593 · `renewals_one.py` 1,981 · `clinic_papers.py` 1,704 · `supplier_statement.py` 1,573 · `claude_reader.py` 1,551 · `batteries.py` 1,510 · `scan_checks_s441.py` 1,411 · `asset_machine.py` 1,290 · `xray_costs.py` 1,234. Plus `finance/xray_order.py` 704 (this project's, in the finance folder) and `shared/sarvam_ocr.py` 183.
**Routes:** 247 registered under `/scanapp` (asset_register 53 · procroom 37 · stationery 32 · rm 31 · sorting_desk 19 · licences 18 · renewals_one 16 · clinic_papers 11 · asset_machine 10 · supplier_statement 8 · batteries 7 · xray_costs 4 · scanapp_home 1), 138 of them GET-capable. Registration is `app.add_url_rule(path, endpoint, view)` inside each module's `init(ar)` (194 of 247); `@app.route` 78 in the app itself.
**Mount order** (`asset_register.py`): sarvam_ocr · scan_checks_s441 · claude_reader at the top; then clinic_papers (4774) · sorting_desk (4784) · asset_machine (4844) · stationery (5256) · batteries (5281) · procroom (5475) · renewals_one (6017) · rm (6388). One process (`assetapp.service`, gunicorn, system `python3`).

### 2 · Layers — who re-defines what

The house idiom is `_x_before_sNNNN = x` / `_init_s1126 = init` followed by a new `def x(...)` that calls the saved one. Every layer is live: a call passes through all of them in the order the kits were appended.

| file | names bound more than once | extra bindings | deepest chain |
|---|---|---|---|
| `rm.py` | 36 | 57 | `init` 11 (S1059 ×2, S1120, S1124, S1126, pre1213, pre1220, pre1223, pre1221, pre1225, pre1227) · `ensure` 5 · `_vctx` 4 · `TABLES`, `_ctx`, `menu_items`, `qgroup`, `quick_items` 3 each |
| `stationery.py` | 35 | 55 | `init` 9 (S568, S1214, S1216, S1260, S1356, S1357, S1364, S1371) · `VERSION` 5 · `ensure` 5 · `stock_page` 4 · `many_page` 4 · `s1214_model` 4 · 13 names at 2 |
| `procroom.py` | 20 | 31 | `init` 6 (S1236 REPLACES, S1238, S1362, S1406, S1410) · `MORNING_TPL` 4 (re-built from itself) · `month_view`, `PAGE_TPL`, `morning_page`, `morning_save`, `S1362_CHECK_TPL` 3 each · `save_morning` 2 (81 + 107 lines) |
| `asset_register.py` | 11 | 24 | `_s550_claude` 7 (S550, S750, S754, S841, S973, S1106, S1109) · `_bg_extract` 7 (first, S618, S754, S841, S973, S1106, S1109) · `ASSET_BILL_SCHEMA`, `_dup_by_triple`, `_dup_after_ocr` 3 |
| `claude_reader.py` | 12 | 17 | `clean` 4 (S835, S973, S1017) · `PHARMACY_PROMPT` 4 (re-built from itself; a `_s841_rebind` joint at 1231) · `clean_summary` 3 |
| `licences.py` | 8 | 12 | `_s1265_mount` 5 (S1265, S1273, S1279, S1285, S1292) · `parse_receipt` 3 · the route `s1229_item` re-pointed 4 times through `view_functions` (1204, 1500, 1895, 2324), each saving the one before in `OLD[...]` |
| `renewals_one.py` | 9 | 11 | `DDL`, `TABLES` 3 · `init` 2 |
| `scan_checks_s441.py` | 8 | 9 | `answer` 3 |
| `sorting_desk.py` | 6 | 7 | `paper_json` 3 |
| `smoke_test.py` | 14 | 189 | the test file re-assigning its own counters — not a layer; left out of the counts above |

Not layered at all: `clinic_papers.py`, `supplier_statement.py`, `batteries.py`, `switches.py`, `due_door.py`, `reader_watch.py`, `portal_bar.py`, `licence_wa.py`, `claude_reread.py`, `claude_free_pass.py`, `sarvam_ocr.py`, `xray_order.py`. `asset_machine.py` 2.

**How a layer reaches a page here (Step 0 of the fold recipe, read today):** the routes are registered inside `init(ar)`, which runs at mount — after the whole module has loaded — so `add_url_rule(..., stock_page)` takes the FINAL `stock_page`. The layers reach the page by the name, not by re-registration. The exceptions are the `view_functions[...] = ` re-pointings (stationery 12, licences 11, procroom 8, rm 6): each wraps whatever the route held at that moment, so their ORDER inside the `init` chain is the thing a fold must keep. `rm.py`'s S1150 loop (line 3024) re-points six reception doors to `_s1150_door(fn)` after the whole chain has mounted.

**Truly dead definitions:** none (0 lines). Every saved `_x_before_*` name is still called by its layer.

### 3 · The same thing written more than once

- Byte-same functions in 2+ files: 8 clusters, 20 extra copies, 146 lines — `_setting` (batteries, procroom, rm, sorting_desk, stationery; and a second shape in licences, staff_jobs, supplier_statement, switches), `_ym_shift` ×5, `_grp` ×4, `_num` ×3, `_audit` ×3, `rs` ×2, `ensure_path` ×2.
- By name across this project's files: `init` 16, `ensure` 14, `_who` 13, `_setting` 10, `ensure_path` 10, `_num` 9, `_audit` 8, `_role` 8, `ensure_at_mount` 8 — the per-module shape, expected.
- Page frames: each module draws its own head and "← " link; there is no common bar (the parent's `home_frame` is for the homes, not for these pages).

### 4 · Unused

7 `.py` files, 1,891 lines, named by nothing in the bundle (no import, no cron line, no unit, no script): `asset_register_BACKUP_S158_pre_sso.py` 1,261 · `patch_assetapp_prefix_s222.py` 163 · `delete_test_assets.py` 135 · `diag_sarvam.py` 122 · `patch_pharma_lane_s219.py` 109 · `patch_lane_sizeprior_s219.py` 59 · `inspect_assets.py` 42. `smoke_test.py` (1,097) is named and stays.

### 5 · Speed, measured from his login (05:3x IST, the browser pane hidden — fetch timings, two loads each)

107 addresses. Median about 100 ms. Over 0.2 s:

| page | time to first byte / whole | size |
|---|---|---|
| `/scanapp/stationery` | 337–362 / 347–369 ms | 106 KB |
| `/scanapp/stationery/diya` | 324–339 / 333–348 ms | 106 KB |
| `/scanapp/` (home) | 220–330 ms | 75 KB |
| `/scanapp/rm` | 122–325 ms | 79 KB |
| `/scanapp/bills` | 162–236 / 163–245 ms | 158 KB |
| `/scanapp/renewals/one/paperfile/13` | 48 / 287 ms | 1.7 MB (a paper's image) |

Everything else 50–190 ms: the desk 100–127 (100 KB), the procedure room 170–178, its stock 155–172, the renewals list 105–130 (81 KB), the licences 100–118, the machine/battery pages 130–134, the X-ray page 149–157.
Static signs in the SQL: 414 `SELECT *` (stationery 56, asset_register 54, rm 53, licences 49, procroom 45, supplier_statement 43); 42 `LIKE 'day%'` filters (licences 23); 27 `substr(col,1,n)=` (asset_register 13). None shows on a page today.

### 6 · Timed jobs (this project's 6 crontab lines; no systemd timer)

`02:30` `assetapp_backup.py` (venv python) · `02:45` `renewals_one.py --state` · `*/5 +82 s` `reader_watch.py tick` (288 runs a day) · `:23 9–20` `renewals_one.py --wa` (flock) · `:28 9–20` `licence_wa.py --run` (flock) · `*/30 8–20 +75 s` `xray_order.py` (the finance folder). None on minute 0; none with a time limit. 

### 7 · Open faults of this project (the Fault Register v2.550, §7.463 and after)

| fault | what | where it goes |
|---|---|---|
| F-2237 | the AMC form matches a machine's name by whole words; 'MiniVIDAS' as one word is missed; the reader reads no contract period | a small kit on `asset_machine.py` (its own, before or after that file's fold); walk papers with the joined name |
| F-2106 | (a) the machine page's totals line counts Service-log rows only (genset ₹0); (b) the Renewals list writes "1 months" | with the kits that touch `asset_machine.py` and `renewals_one.py` |
| F-1956 | an R&M job's Paid? does not write the desk's `paper_payment`; a renewed item never closes in R&M | the next R&M kit (its own, beside the `rm.py` fold) |
| F-2011 | the reader's "unreadable" placeholder saved as an item (one case in 249); the S1109 guard catches numbers only | with the `asset_register.py` reading-step fold (a one-line widening, said in the kit) |
| F-2143 | his | — |
| known, not a fault | `/scanapp/intake` is 409 px wide on a 390 px phone; a machine's AMC reminder has no phone message or mail; B-0448's serial read two ways | his priority |

### 8 · For the other projects (found on the way; nothing of theirs touched)

- **Sanjeevni:** `claude_reader.py` and `claude_free_pass.py` carry S1439's bytes (confirmed); the fold of `clean` / `PHARMACY_PROMPT` (kit 5) changes a file Sanjeevni patched — PLANNED line first, Sanjeevni told at the close.
- **The parent:** nothing new. The scan app's cron lines need no spreading.

### 9 · The installs, in order (the build plans: `S724_CLEANUP_BUILD_PLANS.md`, beside this paper)

1. `stationery.py` fold · 2. `rm.py` fold · 3. `procroom.py` fold · 4. `licences.py` (one mount, one door) · 5. `claude_reader.py` (PLANNED line) · 6. `asset_register.py` reading step · 7. the small three · 8. the 7 unused files to an archive folder. **Eight installs, two a day at most.** Only one project installs clean-up changes at a time — the board says which.

**Proof for every fold:** the pages the file draws are saved for a fixed set of logins and dates before the change and compared character for character after it, on a copy first, then live; the old file stays as `.bak_`; one line undoes it (`\cp` the `.bak_` back, `systemctl restart assetapp`).

### 10 · What this review did not measure

`assets.db` itself (table sizes, missing indexes — static signs only); pages that need a POST or a paper in hand (the scanner, the intake's save, the morning save); the reader's own time (the Anthropic call, measured by `reader_watch`); `scanner_widget.js` (unchanged since S335, b936f0f3; not a clean-up item).

*S724_TECHNICAL_REVIEW · the Scan App · 20-Dec-2026 · Fable 5.1 · measuring scripts and chain maps in `tools/` beside this paper; figures re-derivable from the 20-Dec bundle.*
