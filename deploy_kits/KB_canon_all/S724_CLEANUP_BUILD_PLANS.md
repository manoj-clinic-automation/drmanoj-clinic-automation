# S724 — CLEAN-UP BUILD PLANS (the Scan App) — written on Fable for Opus sessions to build from

**20-Dec-2026 · session 724 · reading only; nothing here is installed.** Companion to `S724_TECHNICAL_REVIEW.md`. Every line below was read from the 20-Dec bundle's bytes (03:26 IST) or measured from the owner's login 05:3x IST. **A builder re-reads the newest bundle first; a file named here is read WHOLE before it is changed** (drift at this review: rm 11 patches since a whole read, stationery 10, licences 9, renewals_one 5, procroom 3).

**The order:** 1 stationery · 2 rm · 3 procroom · 4 licences · 5 claude_reader (PLANNED line) · 6 asset_register's reading step · 7 the small three · 8 the archive folder. **After the parent's clean-up** (its c2, 28–31 Dec, D1470) — only one project installs clean-up changes at a time: read `board/_numbers` and say so there before the first install. Two installs a day at most; every kit under `BUILD_NORM_v1`; the publish his double-click.
**The live plan is the card on his Command console (S1404_PLAN_CARD, the parent's; written 20-Dec 05:2x from his login):** c1 done · `f2237` 27-Dec (Opus, its own small kit, before the tidy-ups) · `c2`–`c2h` 28–31 Dec, two a day. A session reads the card at its open (his Hold / Do first / notes win) and writes its own steps at its close through `POST /finance/console/api/plan`, never by hand in the database.
**Models:** Opus builds every kit from this paper. Fable again only for a plan review before a phase that departs from it.
**The open faults ride beside, never inside:** F-2237 and F-2106(a) with `asset_machine.py` (not folded; its own small kit) · F-2106(b) beside kit 7 (`renewals_one.py`) · F-1956 beside kit 2 (`rm.py`) · F-2011 beside kit 6. A fault kit may go first if he reports it; it is not held by the clean-up (say so on the board).

---

## A · THE ONE RECIPE (the parent's, §C of S720, with what this project's files add)

**Tool:** `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S724\tools\chain_map.py <file.py> --full` (read only; the S720 tool unchanged). Its output for nine files is saved beside it (`cm_<file>.txt`). In the map, "REPLACES" means only that the new definition does not call the saved name by the `_x_before_` idiom — `procroom.init` at 4571 says REPLACES yet calls `_s1236_init_old`; the S1137 lines `read_photos = _s1137_read_photos` are re-pointings, not layers. Read the body before calling anything dead.

1. Run the map on the newest bundle's file; read the file whole.
2. **Step 0 — which object is really used.** In this project the routes are registered inside `init(ar)` by `ar.app.add_url_rule(path, endpoint, view)` (194 of 247), and `init` runs at mount after the module has loaded: a route takes the FINAL function of that name. So the layers reach the page by name. **What holds an object at a fixed moment instead:** (a) `ar.app.view_functions[ep] = wrapper(...)` — stationery 12, licences 11, procroom 8, rm 6 places: each wraps what the route held THEN, so the order of these lines inside the `init` chain is what the fold keeps; (b) `rm.py` line 3024: S1150's loop re-points six reception doors to `_s1150_door(fn)` after the whole chain has mounted — it must stay the LAST act of `init`; (c) `ar.owner_required(stock_page)` and `gate(...)` wrappers taken at registration; (d) `jinja_env.globals[...]` set at mount (procroom `s1236_fillnow`); (e) names other modules import at mount (`asset_register.py` reads `_stationery.X`, `_procroom.X`: grep the app for `_<module>\.` before each fold).
   On a copy, import the module through a made-up `ar`, mount it, and print for every layered name which object each route, `view_functions` entry, global and default argument holds. Save that table; it is the "before".
3. Write each function ONCE: the first body with each layer's addition in the order the layers ran, each addition under a one-line mark `# was S1214:`. A layer that wrapped in `try/except` and fell back keeps that fall-back around its own part only.
4. **`init` and `ensure` are the spine of every file here.** `init` folded = one function that does, in the old order: the tables (`ensure`), the routes, the `view_functions` re-pointings, the globals, the S1150 doors last. `ensure` folded = one DDL list in the old order (an `ALTER TABLE ... ADD COLUMN` guarded as today). Prove the route table equal (`ar.app.url_map` and `view_functions` before and after, name by name, object by final name) and the schema equal (`sqlite_master` of a fresh made-up db ensured by old and by new: identical).
5. Import-time effects (the joints in the map) are written once, at the end, in the final order: `VERSION` (one string, the final), `TABLES`, `PLACES`/`PLACE_WORD`, the `_ON` flags, the `__main__` installer steps (`--ensure`, `--history`, `--first`, `--genset`).
6. Nothing else changes: no rename, no tidying, no new feature, no index added.
7. **Proof:** old file and new file, same made-up `assets.db` of live shape, same frozen clock, same logins (manoj, shavez, one reception login, no login) → every function's result and every page's bytes equal for a fixed list of addresses (the file's GET routes from `tools/routes_get.txt`, plus three POSTs of each kind with their redirects and the rows they write). A mutant for each folded layer (drop its addition) must go red. Then the kit's ordinary walk, rehearsal on a made-up root, and the undo line.

## B · EACH FILE

### Kit 1 · `stationery.py` (5,981 lines; 35 names, 55 extra bindings; the slowest page, 0.35 s)
- `init` 9 layers (first 2162; S568 2900; S1214 3608; S1216 3630; S1260 3923; S1356 4287; S1357 4946; S1364 5117; S1371 5950). `ensure` 5 (108; S568 2250; S1214 3113; S1260 3657; S1371 5157). `stock_page` 4, `many_page` 4, `s1214_model` 4 (133 lines first), 13 names at 2.
- `VERSION` set five times (66, 3950, 4312, 4977, 5142) — one final string; the `__main__` print (5974) uses it.
- Templates re-built from themselves: `S1214_STOCK_TPL` (2677 → 2679 → 3195), `S1214_TOP_TPL` (2516 → 3792), `SETS_TPL_S1215` (3228 → 3793), `S1371_CHECK_TPL` (5761 → 5764): write the final text once; keep `S1214_ON = S1214_STOCK_TPL is not None` (3076) true.
- `PLACES` (76 → 3096) and `PLACE_WORD` (78 → 3097), `SETS_S1215`/`SET_WORD_S1215` (3098 → 3650): final value once, the derived dicts after it.
- 12 `view_functions` re-pointings: list them in the order the `init` chain runs them; the folded `init` keeps that order.
- `_back` (1981 → S1357 4815) and `may_sort` (S1357): the owner/Shavez split of the page — the walk runs both logins.
- **Proof specific:** `/stationery`, `/stationery/diya`, `/stationery/many`, `/stationery/sets`, `/stationery/order`, `/stationery/sort`, `/stationery/uses`, `/stationery/api/console`, `/stationery/api/envelopes` for manoj and shavez; a count save and an issue save; the `--ensure` print equal.

### Kit 2 · `rm.py` (6,155 lines; 36 names, 57 extra bindings; the deepest chain of the estate's scan side)
- `init` 11 layers (2021; 2619; 2796; 2905; 3015 S1126 + the S1150 doors; 3761; 4409; 4891; 5386; 5450; 5884). `ensure` 5 (127; 2096; 3438; 3822; 4542). `_vctx` 4, `_ctx` 3, `TABLES` 3 (119 → 2082 → 3434), `menu_items` 3, `qgroup` 3, `quick_items` 3, `c`/`M` 3 (module-level scratch names — check they are not read after import), 25 names at 2 (`MAIN_TPL`, `JOB_TPL`, `VEH_TPL`, `VONE_TPL`, `QUICK_TPL`, `S1151_TPL`, `S1221_TPL`, `FOLDS_TPL` among them: final text once).
- The S1150 door loop (3024) stays the last act of `init` (`S1150_DOORS`, `S1150_OPENED`).
- `__main__` steps `--ensure`, `--first`, `--genset` (6091–6106) call `ensure(c)` and `setup_genset`: kept, same prints.
- F-1956 rides beside this kit (its own small kit: Paid? writes `paper_payment`; the renew-closes question is his to decide — not in the fold).
- **Proof specific:** `/rm`, `/rm/vehicles`, `/rm/log`, `/rm/people`, `/rm/view`, `/rm/fuel`, `/rm/job/new`, `/rm/job/1`, `/rm/api/tile`, `/rm/batch` for manoj, shavez and a reception login (the six S1150 doors answer for reception, refuse for no login); a job save, a fuel line, a reading; `--ensure` print equal.

### Kit 3 · `procroom.py` (6,433 lines; 20 names, 31 extra bindings)
- `init` 6 (4360; S1236 4571 calls `_s1236_init_old`; S1238 4708; S1362 6056; S1406 6250; S1410 6397). `morning_page` 3, `morning_save` 3 (the S1362 layer 36 lines, 5920), `save_morning` 2 (81 + 107 lines — the biggest single fold here; walk the morning save with every field the S1362 layer added), `morning_view` 2, `fin_day` 2 (S1241), `_in_unit` 2, `waiting_papers` 2 (S1406: Yuvika's unnumbered challans), `menu_items` 2, `_day_arg` 2.
- `MORNING_TPL` 4 (2824 → 4409 → 4413 → 5897) and `PAGE_TPL` 3, `S1362_CHECK_TPL` 3, `S1362_STOCK_TPL` 2: final text once.
- The S1137 re-pointings (4327–4331: `read_photos`, `taken_scans`, `month_view`, `remove_photo`, `month_page` = the `_s1137_*` versions): the originals (1388, 1488, 1568, 1808, 3033) are dead only if nothing else names them — grep first; if dead, they go with a `# was` note.
- `jinja_env.globals["s1236_fillnow"]` set at mount — kept.
- F-2235's rule applies to nothing here (no page replaced).
- **Proof specific:** `/procroom`, `/procroom/stock`, `/procroom/defaults`, `/procroom/month`, `/procroom/morning`, `/procroom/morning/api/day`, `/procroom/api/console` for manoj and shavez; a morning save, a count save, a defaults save; the month page with a made-up photo row.

### Kit 4 · `licences.py` (2,593 lines; 8 names, 12 extra bindings; the one route re-pointed four times)
- `_s1265_mount` 5 layers (1186; S1265 1485; S1273 1880; S1279 2309; S1292 2435). The item route `s1229_item` re-pointed at 1204 (S1265), 1500 (S1273), 1895 (S1279), 2324 (S1285), each saving the one before in `OLD["s12NN_item"]` and (read them) calling it for the cases it does not take. Fold = ONE `s1229_item` view that takes the cases in the order S1285 → S1279 → S1273 → S1265 → the S1229 original (the latest layer sees a request first); the `OLD` dict goes.
- `parse_receipt` 3 (2013; S1287 2344 REPLACES — read whether the first is still named; S1296 2516 wraps), `receipt_note`, `keep_receipt`, `s1285_box`/`S1285_BOX`, `NN_PORTAL`/`NN_PORTAL2` 2 each.
- 23 `LIKE 'day%'` filters — leave (no page slow); noted for the day a page slows.
- **Proof specific:** `/licences`, `/licences/add` (GET), the item page for each kind of licence the four layers added (Nagar Nigam portal, the receipt note, the S1285 box), `/scanapp/renewals` (the licences' rows in the one list); the hourly `licence_wa.py --run` dry on the made-up db — unchanged output.

### Kit 5 · `claude_reader.py` (1,551 lines; 12 names, 17 extra bindings) — **PLANNED line first (D646): Sanjeevni's S1439 patched this file (7cb4ede6) and added `claude_free_pass.py`**
- `clean` 4 (274; S835 1194; S973 1286; S1017 1334), `clean_summary` 3 (748; S754; S1091), `clean_pharmacy` 2, `read_pharmacy` 2, `_post` 2, `PROMPT` 2, `SUMMARY_PROMPT` 2, `PHARMACY_PROMPT` 4 (886 → 1117 → 1326 → 1421, with the `_s841_rebind` joint at 1231 and S1439's free-columns text): the final prompt text once, byte-equal — the prompt IS the reader's behaviour; compare the final string old vs new before anything else.
- `S841_READY`, `S973_READY`, `S1017_READY` flags: a try/flag pattern — keep as flags, set once.
- **Proof specific:** no live reading in the walk (the key is his). The walk feeds the folded `clean`/`clean_summary`/`clean_pharmacy` the saved raw readings of 20 made-up papers (every kind: bill, challan, summary, credit note, pharmacy bill with free columns) and compares the cleaned rows old vs new; the prompts compared as strings. `reader_watch.py` and `claude_reread.py` import it — walked too. Sanjeevni told at the close.

### Kit 6 · `asset_register.py` (7,355 lines; 11 names, 24 extra bindings) — the app; fold last of the big ones
- `_s550_claude` 7 (2852; S750 5596; S754 5702; S841 5955; S973 6218; S1106 6882; S1109 7064) and `_bg_extract` 7 (2869; S618 5448; S754; S841; S973; S1106; S1109 7121): the reading step, run in a background thread per scan. One function each, the layers' additions in order (S750 the retry, S754 the auto-home guard, S841 the pharmacy credit note, S973 the second reading, S1106 the estimate kind, S1109 the placeholder guard — read each). F-2011 rides beside (the guard widened: a placeholder is never an item — one line, its own kit or said as the ONE intended change).
- `ASSET_BILL_SCHEMA` set three times (67, 71, 77) with two joints (72, 74): one final dict.
- `_dup_by_triple` 3 (3347; S409 6411 REPLACES), `_dup_after_ocr` 3, `_create_intake_bill` 2, `_mark_maybe` 2, `_pass_s441` 2, `_s601_asked` 2, `_s973_heal` 2, `_SSO_SECRET` 2 (a secret's name — never print its value in any walk output).
- The mount order of the ten modules (4774–6388) is not touched. F-1194's history (`clinic_papers.heal_auto` before the S754 guard) is closed; keep the order that closed it.
- **Proof specific:** the intake of 10 made-up scans through the folded `_bg_extract` with the reader stubbed (its saved answers), the rows and the lane equal old vs new; `/scanapp/`, `/bills`, `/bills/463`-shaped page, `/intake`, `/desk`, `/papers`, `/admin` for manoj, shavez and reception.

### Kit 7 · the small three — `renewals_one.py` (9 names: `DDL` 3, `TABLES` 3, `init` 2, `section_top` 2, `_s1130_row`/`_s1130_come` 2, `KEEP_HOW`, `CSS1142`, `_keep_form` 2) · `sorting_desk.py` (`paper_json` 3, `DDL` 2, `waiting`, `_hint`, `covers`, `save` 2) · `scan_checks_s441.py` (`answer` 3, `VERSION` 2, `settle_differing_s826`, `_refused_pair`, `s1091_apart`, `s1091_settle`, `_db`, `r` 2). One kit, three files, one walk each; F-2106(b) ("1 months") rides beside as its own line. `scan_checks_s441.py` is imported by the app at the top and by the nightly checks — walk both.

### Kit 8 · the archive folder
`mkdir /root/assetapp/_archive_S###/` and `mv` the seven: `asset_register_BACKUP_S158_pre_sso.py`, `patch_assetapp_prefix_s222.py`, `patch_pharma_lane_s219.py`, `patch_lane_sizeprior_s219.py`, `delete_test_assets.py`, `diag_sarvam.py`, `inspect_assets.py`. Nothing deleted; the kit's check proves each is named by nothing in the newest bundle (code, cron, units, scripts) before it moves; `systemctl restart assetapp` and every GET route answers as before. Undo: `mv` back. The pin list: seven rows marked ARCHIVED with the new path.

## C · NOT PLANNED HERE
- The eight byte-same helpers (`_setting`, `_num`, `_grp`, `_ym_shift`, `_audit`, `rs`, `ensure_path`): no kit. When a fold touches a file, its copy may be kept as is; a shared `assetapp/_common.py` is a decision for later, with a plan review.
- Indexes for `assets.db` (112 tables, 19 indexes): nothing is slow; the first thing to look at when a page is.
- `/scanapp/intake` at 390 px (409 px wide), the AMC reminder's phone message, `scanner_widget.js`: his priorities, not clean-up.

## D · RULES FOR EVERY CLEAN-UP KIT
One file (or one tight group) a kit · built on the newest bundle's bytes · the screens proven equal before he is asked for anything · two installs a day at most · `.bak_` kept, one-line undo · no new feature in a clean-up kit · his installs stay one publish and one line · what he should notice: nothing.

*S724_CLEANUP_BUILD_PLANS · the Scan App · 20-Dec-2026 · Fable 5.1.*
