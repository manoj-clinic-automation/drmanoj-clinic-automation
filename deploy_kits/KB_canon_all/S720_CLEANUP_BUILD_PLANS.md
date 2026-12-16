# S720 — CLEAN-UP BUILD PLANS (the parent) — written on Fable for Opus sessions to build from

**16-Dec-2026 · session 720 · reading only; nothing here is installed.** Companion to `S720_TECHNICAL_REVIEW.md`. Every line below was read from the 16-Dec bundle's bytes (03:22 IST) or measured from the owner's login 08:00–08:30 IST. **A builder re-reads the newest bundle first; a file named here is read WHOLE before it is changed.**

**The order (his words 08:17 and 08:22):** 1 Call Console speed · 2 the common home frame (two installs) · 3 Shivani's home, then Alisha's · 4 the folds (Command console · notices · patient record page · X-ray pages · the small ones) · 5 unused files to an archive folder · 6 the timed jobs · the DTH heartbeat leg when convenient.
**Models:** Opus builds every kit below from this paper. Fable is wanted again only for: the Scan App's review; the plan to take the Call Console's list from the server instead of the Google Sheet; a plan review before a phase that departs from this paper.
**Other projects (his word 08:22):** Sanjeevni's own consolidation is under way in its chat (plan V2 and a consolidation architecture plan); NK's was done this morning. Only one project installs clean-up changes at a time — read `board/_numbers` and say so there before the first install.

---

## A · KIT 1 — CALL CONSOLE SPEED

**Measured (three loads each, time to the first byte):** `/portal/console` 897–965 ms · `?day=2026-12-09` 887–970 ms · `?span=7` 923–955 ms (662 KB) · `?span=30` 1.7 s (3.3 MB) · `/portal/console/old` 2.1 s. `/portal/console/staff` 70 ms.
**What that says:** about 0.9 s is spent on the server before anything is sent, the same for one day or seven. It is a fixed step, not the size of the list. The staff console, which reads the same `console.db`, does not pay it.
**Where:** `portal/calls_console.py` — route `s698_calls_page` (line 3306) → `page_data(conn, span, day, …)` (line 2151). The file is not layered (0 re-definitions); 11 `substr(col,1,n)=` filters; besides `console.db`, `page_data` is handed the inbox db, `finance.db`, a master file and a punch file.
**Method:** (1) on a copy, with a made-up `console.db` of live shape (60 days, ~70 calls a day), run `page_data` under `cProfile` for today / an old day / 7 days; (2) name the fixed step (first suspects: a whole-table read filtered in Python; a per-request read that does not depend on the span; an attach of `finance.db`); (3) remove it without changing one character of the page.
**Proof:** the page's HTML for five fixed spans saved before and compared after — equal; then from his login, three loads each, before and after. Target: under 0.3 s for a day. The 30-day page's 3.3 MB is a second, separate step (draw on demand) and needs his eye on a mock-up first — not in this kit.
**Not in this kit:** the list's source (the Google Sheet, section E).

## B · THE COMMON HOME FRAME — two installs

### What exists today (read whole: the 13 bar functions, the three homes' heads, `home_foot.py`)

| where | who | what it draws | switch |
|---|---|---|---|
| `finance/bhawna_home.py` `_bar_hook` | bhawna, paths under its BAR_PREFIXES | fixed green bar "⌂ Portal home", id `s1321bar`, + 62 px spacer | `_off/S1321` |
| `finance/bhawna_home.py` `_ckbar_hook` | bhawna | answers "no bar" at `/finance/checks/api/bar` | `_off/S1321` |
| `finance/staff_home.py` `_bar_hook` | sukhveer, ranjit on `/finance/lab`, `/finance/slips/pending`, `/finance/aaj`, `/finance/mine/` | green "Home" bar, id `s1332bar` | `_off/S1332` |
| `finance/staff_home.py` `_bar_own` | shavez, every `/finance/` page but his home and one framed page | `shavez_home.bar_html`: dark sticky "← Portal" + page title + "Upar", id from `shavez_home.BAR_ID` | `_off/S1353` |
| `finance/staff_home.py` `_bar_only` + `_fresh_hook` + `_readable` | darpan on three pages, two of them sent as files | dark "← Portal", id `s1369bar`; the file is read, ETag dropped, `no-store` | `_off/S1369_BAR` |
| `portal/portal.py` `_s1353_bar` + hook | shavez on `/portal/…` | the same dark bar, written out again | `_off/S1353` |
| `portal/portal.py` `home` re-bound ×4 | S1321 bhawna → `/finance/mine`; S1332 sukhveer, ranjit; S1353 shavez; S1397 the "← My home / Naya home" line on `?tiles=1` | | the three off files |
| `staff_register.py` `_s1355_bar` + hook | shavez | the same dark bar, a third copy | `_off/S1353` |
| `staff_register.py` `_s1369_bar_hook` | sukhveer, ranjit, bhawna | green "⌂ Home", id `s1332bar` | `_off/S1332` |
| `finance/home_foot.py` `foot()` | every new home | "All my tiles" + two-tap Log out | — |

Beside these, each home repeats: the `/finance/mine` hand-off (bhawna_home → staff_home → shavez_home), the owner's `?as=<login>` preview and its preview line, `_s1397_foot` (three copies), the phone-alert script (`/portal/push/lab.js`), and its own "renew every N seconds, pause when hidden" loop.
`portal.py` `_s1026_portal_bar` is NOT a home bar (it adds the Check karein script to the portal home): leave it.

### The design

**One file, `/root/portal/home_frame.py`** (the portal owns who has which home). The finance app and the staff register load it by path, guarded: file missing or faulty → that app draws no bar and says so on stderr; the page itself is never broken. Standard library only; no data; no patient field.

1. **One table, `HOMES`** — per login: the home address, the off file, the language of the foot, the label of the old-tiles line ("My home" / "Naya home"), the bar look (`green_fixed` · `green_home` · `dark_title` · `dark_plain`), per app the path prefixes and the skip list, the file pages, `ckbar` (False for bhawna), the alert script, whether the owner may preview. Adding Shivani or Alisha becomes one row plus her page module.
2. **`home_for(login, args)`** → the address or None. `portal.py`'s four `home` re-bindings become ONE wrapper calling it, plus `old_tiles_line(login)` for `?tiles=1`.
3. **`bar_html(look, page_html, login)`** — each look written once. The three dark-bar copies are one function.
4. **`after(resp, who, app_name)`** — the one hook body: GET · 200 · `text/html` · not a stream · not switched off · login in the table · path matches · the page has no bar yet → insert after `<body>`. File pages: `_readable`'s behaviour kept exactly (drop ETag and Last-Modified, `no-store`), and `before(…)` keeps `_fresh_hook`'s dropping of the conditional headers.
5. **`foot(lang, preview, old)`** — `home_foot.foot` moved here; `home_foot.py` stays one release as a two-line pass-through.
6. **The page side:** `dispatch(login, preview)` for `/finance/mine` and `/finance/mine/api` from the table (a page module offers `page(login, preview)` and `api(login, today)`), `preview_who(request)` (manoj's `?as=`; a login without a home says so — S1397's rule), and a small script `frame.js` with `every(fn, secs)` (pause when hidden, run on return). The homes keep their own drawing.

### Install 1 — the finance app
`home_frame.py` placed; `bhawna_home.py`, `staff_home.py`, `shavez_home.py` call it; their own bar code removed. **Install 2 — the portal and the staff register** call it; the four `home` re-bindings and the two bar hooks in `staff_register.py` go; `_home_blocks`' three layers folded in the same kit only if its walk stays small, otherwise a kit of its own.

### What must stay byte for byte (the hazards read today)
- The five "already has a bar" tests differ: `staff_home` looks for its id, `s1321bar` and the words "portal home"; `bhawna_home` for its id and "portal home"; the others for their own id only. Keep each as it is in the first installs.
- The Vaapsi Desk's `.steps{top:56px}` and the print rule that hides the bar.
- The label: "My home" for bhawna, "Naya home" for the others.
- In the staff register Dr Bhawna gets the GREEN "Home" bar (id `s1332bar`), in the finance app the fixed "Portal home" bar. That is today's look; do not unify it silently — one look for all is his to choose from a mock-up, later.
- Hook order: Flask runs `after_request` functions last-registered first. One hook per app removes the question, but a login must never match two rows.
- Who is asked: the finance app's `_login()`, the portal's `_sso_user(request)` when `_sso_ready()`, the register's `current_user(request)`. The frame takes the app's own `who` function; it never reads a cookie itself.
- F-2180 (the lab card fills only at the 60-second renewal): read the page's first call of its lab loader in install 1; if the fix is there, it is the ONE intended change of behaviour — said in the kit.

### Proof (both installs)
On a made-up root: for each login (bhawna, sukhveer, ranjit, shavez, darpan, manoj, one reception login, no login) × each app × a fixed list of pages (a home, a barred page, a skipped page, a file page, `?tiles=1`, a 404, a POST, a JSON) — the response bytes and headers saved from the OLD files and compared with the NEW: equal everywhere (but F-2180's line, if it is fixed there). Controls that must go red: a login moved to the wrong look; an off file ignored; a bar drawn twice. Then `STAFF_HOME_CHECKLIST_v1.md` line by line, and a round trip from each staff login he signs in (in, across, back, out — F-2223).

## C · THE FOLDS — one recipe, then each file

**Tool:** `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S720\tools\chain_map.py <file.py> --full` (read only). Its output for three files is saved beside it: `CHAIN_MAP_owner_console.txt`, `CHAIN_MAP_records.txt`, `CHAIN_MAP_portal.txt`. In the map, "REPLACES" means only that the new definition does not call the saved one — look for other users of the saved name before calling it dead.

**The recipe**
1. Run the map on the newest bundle's file; read the file whole.
2. **Step 0, before any edit — which object is really used.** A layer changes what a NAME means; anything that took the function OBJECT earlier still holds the old one: a route (`@bp.route`, `add_url_rule`), a list or dict built at import (`ORDER`), a default argument, a closure, another module's `from x import f`. On a copy, import the module and print, for every layered name, whether each holder has the final object. Where a holder has an OLDER object, the fold keeps exactly that behaviour — and the difference is written down as a finding, not "fixed" in the fold.
3. Write each function ONCE: the first body with each layer's addition in the order the layers ran, each addition under a one-line mark `# was S1076:`. A layer that wrapped in `try/except` and fell back to the earlier result keeps that fall-back around its own part only.
4. Import-time effects (the joints in the map) are written once, at the end, in the final order.
5. Nothing else changes: no rename, no tidying, no new feature.
6. **Proof:** old file and new file, same made-up database of live shape, same frozen clock, same logins → every function's result and every page's bytes equal. A mutant for each folded layer (drop its addition) must go red. Then the kit's ordinary walk, rehearsal and undo.

### `finance/owner_console.py` (2,969 lines; 16 names, 35 extra bindings)
- `ORDER` is built at line 1724 and re-built nine times (S1076, S1079, S1245, S1264, S1269, S1272, S1277, S1278, S1361). Each re-build puts in the function objects bound AT THAT LINE. Two re-builds (S1272 line 2625 from `_o1272`, S1277 line 2838 from `_o1277`) start from side lists, not from `ORDER` itself. **Step 0 here: for each key of the final `ORDER`, is its function the module's final `sec_*`?** `sec_needs` (5 layers: first, S1076, S1245, S1269, S1272), `sec_work` (first, S1272, S1361), `sec_sanj` (first, S1076, S1272), `sec_papers` (first, S1079, S1269), `sec_money`, `sec_waiting`, `sec_cards` (2 each), `sec_due` (the S1278 definition does not call the first).
- `init` has three layers (first 112 lines; S1264; S1273): the mount, called once by the finance app — fold last, and prove the route table equal (`app.url_map` before and after).
- `S1277_LATER / _PAGE / _SRC / _KIND` are set three times each (lines 2719–2724, 2848–2851, 2937–2940): one final value each.
- This file re-points `darpan_kal._db` and `darpan_kal._require` (Sanjeevni's module; four places): a PLANNED line on the board before the kit, and Sanjeevni told.
- **Proof specific:** the saved reading (`console_reading.dat`) built by the old and the new file from the same copy — the JSON equal; `/finance/console/api/state` and `/api/month` equal.

### `finance/records.py` (4,878 lines; 14 names, 29 extra bindings)
- Three six-layer chains, all in the Check karein lists: `check_items` (first, S1023, S1025, S1035, S1042, S1049), `_floor_items` (first S495, S1023, S1025, S1028, S1032, S1035), `_old_item_html` (first S757, S1025, S1031, S1032, S1042, S1049). `xray_actions` three (first, S1025, S1032).
- Saved names used elsewhere: `_s1042_photos_all` (the first `s1042_photos`) is called at line 4573 — both definitions are live. `s1042_detail` is called from `check_screens.py` by name at call time (the final one).
- `S1042_DOOR` / `S1049_DOOR` are a try/flag pattern, not layers — leave.
- `xray_day_messages.py` sets `records._schema_done`; `check_screens.py` calls into `records` — walk both with the folded file.
- **Proof specific:** `check_items(con)` and the floor list, old against new, on a made-up day holding at least one item of every kind each layer touches (the S1023 settle, an S1025 stuck item, an S1042 X-ray-missing card, an S1049 strong-proof case); the patient page for three made-up patients.

### `portal/portal.py` home
Covered by frame install 2. `_home_blocks` (line 952; S1110 line 6965; S1116 line 6990): three layers, each wrapping the one before.

### The small ones
`owner_notice.py` (`collect` 5, `_payload` 5, `_tick` 4 — one kit) · `xray_film.py` with `xray_place.py` (it re-binds three of its own routes: Step 0 matters) · `check_screens.py`, `slip_log.py`, `day_check.py`, `month_jobs.py`, `hub_panels.py` (two kits).

## D · THE FIVE-MINUTE STALL — for the timed-jobs kit

**Measured, a light request every 2 seconds, 08:08–08:25:** between marks the finance app answers in 57–128 ms (279 samples, none over 300). **3 to 4 seconds after each five-minute mark one request took 1,510 ms (08:10), 949 ms (08:15), 2,133 ms (08:20).** The portal app was not touched at any mark.
**What that says:** not the processor (the portal would feel it too) — something holds the finance app alone: most likely one of the every-five-minute jobs writing `finance.db` while a page waits. The nightly copy's journal mode reads `delete` (in that mode a writer shuts readers out for the length of its write); the live file's mode is to be read on the box before anything is concluded.
**Method:** (1) the twelve `*/5 *` lines and the others that land on a five-minute mark — find the one whose log lines sit 3–4 s after the mark and run 1–2 s; (2) shorten its write or move its work outside the transaction; (3) only then the general spreading (86 lines on minute 0; no line has a time limit). Changing the database's journal mode is a decision for a plan review, not for this kit (the backups and the restore drills read the file).
**Proof:** the same sampler over a full hour before and after.

## E · NOT PLANNED HERE (needs Fable)
The Call Console's list still comes from the Google Sheet through a 1.5-minute build into `console.db`, which 15 other files read. Taking it from the server's own call record is a change of source, not a clean-up: its own plan, after kit 1.

## F · RULES FOR EVERY CLEAN-UP KIT
One file (or one tight group) a kit · built on the newest bundle's bytes · the screens proven equal before he is asked for anything · two installs a day at most · `.bak` kept, one-line undo · no new feature in a clean-up kit · his installs stay one publish and one line · what he should notice: nothing.

*S720_CLEANUP_BUILD_PLANS · the parent · 16-Dec-2026 · Fable 5.2.*
