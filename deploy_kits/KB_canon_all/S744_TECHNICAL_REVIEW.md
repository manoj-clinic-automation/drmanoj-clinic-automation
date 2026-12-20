# S744 — TECHNICAL REVIEW OF NK PATHOLOGY (c1 of its clean-up) — reading only

**20-Dec-2026 · session 744 (the NK Pathology chat, Fable 5.1) · nothing here is installed; no live file was changed.** Every figure below was read from the 20-Dec bundle's bytes (`code_nightly.tar.gz`, 01:35 IST, the same bytes every NK pin of the S740 close matched) or measured from the owner's own login at 05:4x IST through the browser pane. Companion: `S744_CLEANUP_BUILD_PLANS.md` (what each kit does, how it is proved, in what order). The tools and their outputs: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S744\tools\` (`chain_map.py` — the parent's S720 tool unchanged — `cm_<file>.txt` for all 42 files, `measure.py`, `routes.py`, `routes_get.txt`).

## PAGE ONE — for the owner

**The lab is 42 files, 30,091 lines, mounted by one door.** Since the modules list of 17-Dec (S731), 26 kits went live on them. Nothing is broken and nothing is slow: the slowest page from your login is the monthly-expenses page at about 1.0 second; everything else under 0.75 s. No file is unused, no page is registered twice, no job runs that nobody reads.

**What the builds left behind is the same thing the other two projects cleaned up — but much less of it.** The Scan App's biggest file had 55 extra copies of its functions; NK's whole lab has 85, and 81 of them sit in four files:

| file | lines | functions written more than once | extra copies | what it is |
|---|---|---|---|---|
| `lab_journey_web.py` | 3,866 | 15 | 34 | every reception page, Dr Bhawna's desk, the day statement, balances, payments |
| `lab_masters_page.py` | 2,700 | 10 | 27 | the masters: rates, report times, packages (its door `api` is written 7 times, `model5` 7 times) |
| `lab_journey.py` | 2,910 | 12 | 14 | the data spine: bills, balances, hand-over, the day check, the two-minute tick |
| `lab_door.py` | 1,043 | 4 | 6 | the door that mounts all 32 modules |
| `lab_bhawna.py` | 786 | 2 | 2 | her home feed |
| the other 37 files | 20,786 | 0 (three harmless one-line re-builds) | — | built once each, as modules, since S731 |

A function "written more than once" is a page or a rule that was changed by a later kit by writing a second copy under the same name that calls the first — the fast, safe way to change a live file. It works, and it is why nothing broke in ten installs a day. The cost comes later: a reader of `lab_journey_web.py` meets nine `attach` functions and five `api` functions, each calling the one before; a mistake in the next change is easier to make and harder to see; and two of the four files already stand at drift 13 and 14 (changes since anyone read them whole).

**The clean-up is five kits, one file each, in this order:** `lab_door.py` (small; proves the method and the comparison tool) → `lab_journey.py` → `lab_journey_web.py` → `lab_masters_page.py` → `lab_bhawna.py`. Each writes every function **once**, in the order its layers ran, changes nothing a screen shows, and is proved by opening **every lab page as every login on a copy of the live database, old file and new file, and comparing the bytes**. No new feature rides in a clean-up kit. The rule of 15-Dec holds: one project installs clean-up changes at a time; the parent's is this morning; NK's follow it, from today, as you asked.

**Two things found on the way are the parent's, not NK's** (a message on the board, nothing touched): the lab's own six programs under `/root/labdata/` (the reader of the lab PC's copies, the hourly K2 pass, the nightly state export, the masters load) are **not in the nightly code bundle** — only their kit folders hold them, and `lab_reader.py` has been "blind" to every pin check since S1487; and the 08:00 health mail watches 54 legs, **none of them the lab's** (the reader every 2 minutes, the journey tick, the three pushes) — Dr Bhawna's pages do say "Labmate offline", your morning mail would not.

**Nothing in this review needs you.** The build plans are written; the first kit starts after your "publish" of the S740 close has landed on the server (it fetches at :07 and :37).

## DETAIL

### 1 · Size (the 20-Dec bundle)
42 files `/root/finance/lab_*.py`, 30,091 lines, 1.80 MB; 128 URL rules, 114 distinct addresses, 87 of them GET pages or feeds. `lab_door.py` mounts 32 modules in a fixed order (`MOUNTS`, 32 rows; `lab_html_fix` last as the one guard) and each module's `attach(bp, fin_db_getter)` adds its rules. Four files carry 113 KB of HTML/CSS/JS inside Python strings (`lab_master.py` 35 KB, `lab_journey_web.py` 32 KB, `lab_bhawna_pages.py` 25 KB, `lab_masters_page.py` 21 KB); the two biggest pages sent to a phone are `/finance/lab/masters?tab=packages` (206 KB) and `/finance/lab/tests` (180 KB) — both open in under 0.7 s on Wi-Fi; on mobile data they are the two that will feel it. Not a clean-up item; noted for the day a page is drawn again.

### 2 · Layers — who re-defines what (`cm_<file>.txt`, every line number is the bundle's)
- **`lab_journey_web.py`** — `attach` ×9 (52; S1282 1511; S1297 2367; S1334 2584; S1336 2663; S1338 2787; S1341 3167; S1342 3756; S1343 3862: each calls the one before, then adds its rules) · `api` ×5 (1350; 2071; 2315; 2555; 3102: the POST door, newest layer answers first, falls through to the older) · `rec_tabs` ×4 · `rec_balance_page` ×4 · `modules` ×4 · `MODULES_VERSION` 1→2→3→4 (and set to 5 by `lab_alerts`, 6 by `lab_centre` from outside at mount) · `backlog_page` ×3 (the third REPLACES) · `samples_page`, `reports_page`, `estimate_page`, `_en_row`, `balances_page`, `balance_line` ×2 (wraps) · `BK_CSS`, `_rec_row` ×2 (replaced). 28 capture lines of the form `_name_s#### = name`.
- **`lab_journey.py`** — `con` ×3 · `tat_rules` ×3 · `day_bills`, `_origin`, `_item`, `hand_over`, `day_check`, `_given`, `_bal_row` ×2 (wraps) · `bal_take` ×2 and `backlog` ×2 (the second REPLACES; and `lab_payfix` replaces `bal_take` again from outside at mount). The file is also a program: `python3 lab_journey.py tick` every 2 minutes (crontab 157).
- **`lab_masters_page.py`** — `api` ×7 (705; S1201 1208; S1293 1409; S1295 1617; S1299 2037; S1300 2208; S1301 2663; and `lab_master` wraps it once more from outside) · `model5` ×7 · `page` ×4 · `draw5` ×4 · `CSS` built from itself ×4, `JS` ×3 · `KINDS` extended once inside and twice from outside (`lab_costs`, `lab_master`) · `model`, `_tat_row`, `_mka_cards` ×2.
- **`lab_door.py`** — `_signed` ×3 · `_thin_names` ×3 · `SNAP_NAME_RE`, `PART_NAME_RE` replaced once each (the DTH laptop's file names added).
- **`lab_bhawna.py`** — `home_data` ×2 · `attach` ×2.
- **Three harmless one-liners, not layers:** `lab_bhawna_pages.HOME` built then `.replace(...)` once; `lab_collect.attach` ×2 (one re-pointing added); `lab_names.LIST` built in two steps with joints between. Left as they are.
- **The web between modules (by design, kept by every fold):** at mount, later modules re-point earlier ones — `view_functions` of eight endpoints (`s1282_samples`, `s1282_reports`, `s1282_books`, `s1282_api`, `s1284_desk`, `s1284_check`, `s1297_estimate`, `s1283_pending`, `s1198_subah`, `s1334_balances`, `s1427_finder`, `s1304_home`) are wrapped by `lab_collect`, `lab_bhawna`, `lab_centre`, `lab_tools`, `lab_enquiry`, `lab_send`, `lab_finder`; module names are re-bound — `J.hand_over`, `J._bal_row`, `J.centre_of_ref` (`lab_centre`), `J.bk_day_items` (`lab_fast`), `J.bal_take` (`lab_payfix`), `W.modules`, `W.MODULES_VERSION` (`lab_alerts`, `lab_centre`), `W._row_rec`, `W._old_row` (`lab_pay`, `lab_slip`), `LB.home_data`, `LB.offtime_rows` (`lab_alerts`), `LB.staff_data` (`lab_staff_fast`), `P.rates_page`, `P.packs_page`, `P.api`, `P.estimate_rates`, `P.KINDS` (`lab_master`, `lab_costs`), `LT.TOOLS`, `O.TOOLS`, `CL.STAFF_PAGES`. **A fold keeps every one of these names, with its signature, at module level** — that is the fold's Step 0 (the build plans, §A).

### 3 · The same thing written more than once, across files
`measure.py`: 151 function names appear in two or more lab files; 22 of them with an identical body in at least two files (`esc`, `_bad`, `_who`, `_words`, `_push`, `_payload`, `today`, `ipd_of`, `has`, `bkey`, `now`, `_lc`, `_fin`, `user`, `setting`, `owners`, `_slip`, `out_of_range`, `_clean`, `_web`, `ensure` ×9 ...): two to ten lines each, the small helpers every module wrote for itself. **Not a clean-up item.** Gathering them into one shared file would touch 30 files for no change on any screen, and the parent's recipe forbids a fold to rename or move anything. Recorded here so the next *new* module imports instead of copying.

### 4 · Unused
No function of the 42 files is unreferenced. The old rates and packages pages of `lab_masters_page.py` (S1429, S1431) looked dead — `lab_master.py` takes their two addresses over at mount — but `lab_master.view` still opens them on `?old=1` / `?v=more`: kept.

### 5 · Speed, measured from his login (05:4x IST, two fetches each, the pane on a JSON page so nothing reloaded)
Slowest first: `/finance/lab/tests/expenses` 1.03 / 1.01 s · `/finance/lab/masters` 0.70 / 0.59 · `/finance/lab/tools/labmate` 0.70 / 0.67 · `/finance/lab/masters?tab=packages` 0.64 / 0.65 · `/finance/lab/desk` 0.56 / 0.54 · `/finance/lab/b/balances` 0.56 / 0.56 (85 KB) · `/finance/lab/pending` 0.54 / 0.55 · `/finance/lab/statement` 0.52 / 0.51 · `/finance/lab/r/reports` 0.48 / 0.43 · `/finance/lab/balances` 0.43 / 0.48 · `/finance/lab/r/books` 0.39 / 0.39 · `/finance/lab/backlog` 0.38 / 0.38 (69 KB) · everything else 0.06–0.24 s (`/finance/lab/r` 0.15, Dr Bhawna's home 0.19, her pages 0.15–0.17, reception's morning list 0.17, `/finance/lab/tests` 0.17 for 180 KB). All 200 but `/finance/lab/b/patient` (needs `?k=`) and `/finance/lab/mine` (not an address). **No speed work is due.** The expenses page's second is its month arithmetic over every bill; it is his page alone.

### 6 · Timed jobs (the lab's crontab lines, 10)
Every 2 minutes: `lab_reader.py run` (the lab PC's copies, 14 s past), `lab_journey.py tick` (34 s past), the three pushes `lab_alerts` (60 s), `lab_activity` (48 s), `lab_staff_push` (70 s), and 07–22 `lab_staff_fast build` (80 s) — six jobs on `lab.db` inside each two minutes, staggered by `sleep`. Four times an hour `lab_k2.py pass`; 01:40 `lab_state_export.py`; every 6 h `lab_masters.py load`; 00:25 `lab_slip.py purge`. Each has its own off-file under `/root/labdata/_off/`. S1408's first install met "database is locked" from exactly this crowd (mended in all three pushes with a busy wait). **Noted, not changed:** the three pushes could be one job; a change for a later day, with his word, not a clean-up.

### 7 · Open faults of NK (Fault Register v2.551)
F-2343 OPEN — the one sum (D1568 steps 2 and 3; its own work, 31-Dec / 1-Jan) · F-2263 OPEN — the DTH laptop's Drive, waits on a person · F-2281, F-2282 — marked "repaired by session 732's build", still written OPEN: **to be closed at this session's close** after one read of her desk from her login · F-2283 — his word "not now". None rides inside a clean-up kit.

### 8 · For the other projects (found on the way; nothing of theirs touched; said on the board)
- **The parent (the backups):** `/root/labdata/*.py` (`lab_reader.py`, `lab_k2.py`, `lab_state_export.py`, `lab_masters.py`, the agent's receiver) are not in `code_nightly.tar.gz` — zero files under `labdata` in the 20-Dec bundle. Their only copies are the kit folders; `lab_reader.py` has been BLIND to the pin check since S1487. One line in the bundle's include list (code only, never `lab.db`) ends it.
- **The parent (the health page):** of 54 freshness legs none watches the lab's reader or its tick. Two `file_mtime` legs — `/root/labdata/journey_tick.log` (max 0.5 h) and the reader's log — would put the lab in the 08:00 mail beside everything else.
- **The Scan App:** nothing new; the two online UPS line (`s732_to_scanapp`) still stands.

### 9 · The installs, in order (`S744_CLEANUP_BUILD_PLANS.md`)
c2 `lab_door.py` + the comparison tool · c3 `lab_journey.py` · c4 `lab_journey_web.py` · c5 `lab_masters_page.py` · c6 `lab_bhawna.py`. One kit at a time, each proved on the box on a copy of the live lab.db before it is placed (as S1408–S1498 were), each with its undo; the 50 earlier walks of the S1498 template run green on every one. After the five, NK's four busiest files are back at drift 0 and the Register says so.

### 10 · What this review did not measure
The DTH laptop's and the lab PC's agents (their code is in kits, not in the bundle; F-2263 is open on the laptop) · `lab.db` itself (its tables, indexes and size — the nightly carries it; S719 added the two indexes that mattered) · the HTML inside the strings (it is the screens he has already approved) · the staff logins' pages timed (his login alone was signed in; `live_look.py` opens them all at each install).

*S744 · the NK Pathology chat · Fable 5.1 · 20-Dec-2026 · reading only.*
