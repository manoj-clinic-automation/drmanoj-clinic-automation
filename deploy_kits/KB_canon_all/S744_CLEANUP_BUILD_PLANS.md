# S744 — CLEAN-UP BUILD PLANS (NK Pathology) — written for the sessions that build

**20-Dec-2026 · session 744 · reading only; nothing here is installed.** Companion to `S744_TECHNICAL_REVIEW.md`. Every line below was read from the 20-Dec bundle's bytes (01:35 IST). **A builder re-reads the newest bundle first; a file named here is read whole before it is touched (every one of the four is past drift 5).** The owner's word of 20-Dec 05:39: "Review, and start installs from today if possible."

**The order:** c2 `lab_door.py` + the comparison tool · c3 `lab_journey.py` · c4 `lab_journey_web.py` · c5 `lab_masters_page.py` · c6 `lab_bhawna.py`. One kit at a time; each installed and read live before the next is built. **One project installs clean-up changes at a time** (his 21:09 of 15-Dec): the parent's S1499 is this morning; NK's first goes after it is on the box, said on the board first.

**The live plan is the card on his Command console** (S1404_PLAN_CARD, the parent's; NK's steps written 20-Dec 05:5x from his login: `nk_c1` done · `nk_c2`, `nk_c3` 20-Dec · `nk_c4`, `nk_c5` 21-Dec · `nk_c6` 22-Dec). A session reads the card at its open (his Hold / Do first / note first), marks a step at its install (`cleanup_plan.py --done nk_c# --kit S####`), and rewrites NK's project line at its close.

**Models:** either builds from this paper; the proof (§A 7) is the same whoever builds. Fable again only for a plan review before a kit departs from it.

**The open faults ride beside, never inside:** F-2343 (the one sum, D1568) has its own kits on its own dates; F-2281 and F-2282 are closed by a read, not a kit. A fault he reports goes first as its own small kit; the clean-up waits for it.

---

## A · THE ONE RECIPE (the parent's §C of S720, with what the lab's files add)

**Tool:** `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S744\tools\chain_map.py <file.py> --full` (read only; the S720 tool unchanged). Its output for all 42 files is saved beside it (`cm_<file>.txt`); `routes_get.txt` holds the 87 GET addresses. In the map, "wraps" means the new definition calls the saved copy (`_name_s#### = name`); "REPLACES" means it does not.

1. Run the map on the newest bundle's file; read the file whole.
2. **Step 0 — which object is really used, and by whom.** In the lab every module's rules are added by its `attach(bp, fin_db_getter)`, called by `lab_door._mount_all()` **after the module has fully loaded**, so `bp.add_url_rule(path, "s####_name", view)` takes the FINAL function of that name — the layers reach the page through the name, not through the rule. Then later modules in `MOUNTS` re-point names in earlier ones (the review §2, "the web between modules"): `J.hand_over`, `J._bal_row`, `J.centre_of_ref`, `J.bk_day_items`, `J.bal_take`, `W.modules`, `W.MODULES_VERSION`, `W._row_rec`, `W._old_row`, `LB.home_data`, `LB.offtime_rows`, `LB.staff_data`, `P.rates_page`, `P.packs_page`, `P.api`, `P.estimate_rates`, `P.KINDS`, and the `view_functions` of twelve endpoints. **Before the fold, on a copy, mount the whole door through a made-up `finance_app` and print, for every layered name of the file, which object the rule, the `view_functions` entry, each outside module's attribute and each default argument holds. Save the table; it is the "before".** The folded file must give the same table (the outside wrappers now wrap the folded function, as they wrapped the last layer).
3. Write each function ONCE: the first body with each layer's addition in the order the layers ran, each addition under a one-line mark `# was S####:`. A layer that wrapped in `try/except` and fell back keeps that fall-back around its own part only. **A POST door (`api`) folds in reverse: the newest layer's actions are answered first, then the older — the folded `api` is one `if a == ...` ladder, newest at the top, the oldest body last.**
4. **`attach` is the spine of every lab file.** `attach` folded = one function that does, in the old order: `LS._fin_db` once, the rules in the order the layers added them (first layer's rules first), the `bp.record(...)` of the first layer where there is one, the re-pointings of other modules last. Endpoint names (`s1282_samples` …) never change — six other modules find the pages by them.
5. Import-time effects (the joints in the map) are written once, at the end, in the final order: `MODULES_VERSION` (one number, the file's last: 4 in `lab_journey_web`; the 5 and 6 written from outside stay outside), `SCHEMA_*` lists, the `_ON` flags, the regexes, the `__main__` program (`lab_journey.py tick`).
6. Nothing else changes: no rename, no tidying, no new feature, no index added, no helper moved to another file (the review §3 says why).
7. **Proof — `fold_look.py` (built in c2, used by every kit; `same_look.py` and `live_look.py` of S1498 are its parents):** on the box, a COPY of the live `lab.db` and of the DTH copy, the live `finance.db` read-only, a frozen clock, the pushes to a file; the old file and the new file in turn, the whole door mounted; **every GET address of `routes_get.txt` as every login (manoj, bhawna, the lab's, reception's, no login) → status and bytes equal**, with the dates masked that the clock cannot freeze; every POST door answered with its own list of made-up actions on the copy → the answers and the rows written equal; the Step 0 table equal; `python3 <file> tick` (c3) on the copy → the same rows written. Then the 50 walks of the S1498 template green on the new file, and the mutants (one layer's addition removed → red). The installer runs all of it at [3/6] on the box and undoes itself on any red, as S1408's did.
8. **The kit:** the S1498 template (installer, undo, `live_look.py`, `same_look.py`, `fold_look.py`, the walks, `made/`, `was/`, `to/`), SUMS, TO_PINS, no name or number in it (F-185, F-2323), a `.json` named in `.gitignore` (F-2289). The owner's one line: `publish S####`.

**Logins for the proof:** the made-up root of S740 (`03_WORKING_PAPERS\S740\s740_root98_madeup.tgz` → `$HOME/s744/root98`, its `README.txt`, `runw.sh`, `reh.sh`, `seed_day.py`): manoj, bhawna, sukhveer (the lab), shivani (reception), ranjit (DTH), no login. The earlier walks run with `LAB_DISC_SINCE=off`.

## B · EACH FILE

### Kit c2 · `lab_door.py` (1,043 lines; 4 names, 6 extra bindings) — and `fold_look.py`
- `_signed` ×3: first 229–257 (the signed job's reader); S1312 840–845 wraps it (a snap key sends its own prefix's copies only: `_own_prefix`); S1317 907–911 wraps that (the DTH laptop takes no server jobs: `_is_dth`, `JOB_KINDS_S1317`). Folded: one `_signed` — the first body, then the two refusals in that order, each under its mark; `_own_prefix` and `_is_dth` stay where they are.
- `_thin_names` ×3: first 331–349 (S1205; which old copies to drop); 861–868 wraps it (per prefix `labpc_` / `dthpc_`); 917–921 wraps that. Folded: one function, the per-prefix loop around the first body.
- `SNAP_NAME_RE` 66 → 831, `PART_NAME_RE` 67 → 832: the second of each (the DTH names) written once at 66–67; the first copies go.
- `MOUNTS`, `_mount_all`, `_fin`, the 10 rules of the door itself: untouched.
- **`fold_look.py` is built here** (§A 7) and proved on this file first: old door and new door, the same 87 addresses, the same 5 logins, bytes equal; the agent's door (`/finance/lab/agent/...`, its signed jobs) answered with made-up keys on the copy, both refusals seen.
- **Proof specific:** the Step 0 table of the door (which `attach` each of the 32 modules ran, in order); `_signed` with a DTH label and a server job → REFUSED 403 on both files; a `labpc_` snap sent with a DTH key → REFUSED on both; `_thin_names` on a made-up index of 20 names of each prefix → the same drop list.

### Kit c3 · `lab_journey.py` (2,910 lines; 12 names, 14 extra bindings; also the two-minute program)
- `con` ×3: first 246–255; S1334 2148–2153 wraps it (`SCHEMA_S1334` run); S1399/S1418 2675–2694 wraps that (`test_master_asof` index, `lab_bal` columns `paid_on`/`ref`/`from_who`, `staff_balance` columns `upi`/`paid_on`). Folded: one `con` — open, the first schema, `SCHEMA_S1334`, the index, the two `ALTER` loops, one commit; the same statements in the same order.
- `tat_rules` ×3: first 451–481; S1303 1926–1942 wraps it (`tat_codes` by code → name); S1427 2871–2885 wraps that (the finder's rows: away → SRL, hours by default). Folded: one function, the three passes in that order; the `try/except` of the third around `_finder_rows` only.
- `day_bills` 295 → 2030, `_origin` 1217 → 2045, `_item` 1243 → 2447, `hand_over` 1433 → 2369 (S1334), `day_check` 1794 → 2098, `_given` 2212 → 2470, `_bal_row` 2235 → 2499: each a wrap of one layer — folded into the first body under its mark.
- `bal_take` 2308 → 2715 (S1342 REPLACES, the wider signature `paid_on`, `final`, `from_who`), `backlog` 2569 → 2637 (S1336 REPLACES): the second written once where the first stood; the first copies go. **`lab_payfix` re-binds `J.bal_take` at mount: the folded signature is S1342's, exactly.**
- The 14 capture lines (`_con_s1281 = con` …) go with the layers.
- `__main__` (2906–2910): `tick` — the program crontab line 157 runs every 2 minutes. Untouched; proved by running it.
- **Outside names kept at module level with their signatures:** `hand_over`, `_bal_row`, `centre_of_ref`, `bk_day_items`, `bal_take` (re-pointed by `lab_centre`, `lab_fast`, `lab_payfix`).
- **Proof specific:** `fold_look.py` on the whole door; `python3 lab_journey.py tick` old and new on the same copy with the same frozen clock → the rows written to `lab_bal`, `lab_handed`, the alert tables equal; `con()` on an empty copy → the same `sqlite_master` on both; the S1281–S1498 walks that touch the journey (`walk_s1334`, `_1342`, `_1399`, `_1418`, `_1433`, `_1440`, `_1442`, `_1484`, `_1491`, `_1498`) green.

### Kit c4 · `lab_journey_web.py` (3,866 lines; 15 names, 34 extra bindings; 20 rules — the biggest kit)
- `attach` ×9 (52–65; 1511; 2367; 2584; 2663; 2787; 3167; 3756; 3862). Folded: one `attach` — `LS._fin_db` once; the 20 rules in the order the layers added them (S1282's eight, `bp.record(_wrap_old)`, then S1297 estimate, S1334 balances/rec_balance/balance_line, S1336 backlog, S1338 adhoore, S1341 modules api, S1342 payments + api, S1343 statement + sugar, S1345 reception_card); `return bp`. The `view_functions` re-pointing block at 71–78 (`s1208_aaya`, `s1208_slips`, `s1198_subah`) stays as it is — it is the first layer's own.
- `api` ×5 (1350; 2071 S1282; 2315 S1302; 2555 S1334; 3102 S1336): the POST door — folded in reverse (§A 3): S1336's actions, then S1334's, S1302's, S1282's second layer's, then the first body's ladder. The action names of every layer are listed in the kit's `made/api_actions.txt` and each answered on the copy, old and new.
- `rec_tabs` ×4 (224; 1501 REPLACES; 2147; 2860), `rec_balance_page` ×4 (2263; 2519; 3003; 3725), `modules` ×4 (2737; 3151; 3741; 3831), `backlog_page` ×3 (2438; 2714; 2919 REPLACES): folded from the last REPLACES onward where there is one, else from the first body, additions in order.
- `samples_page` 283 → 2029, `reports_page` 759 → 3015, `estimate_page` 1721 → 2005, `_en_row` 2168 → 2499, `balances_page` 2195 → 2537, `balance_line` 2296 → 2610: one wrap each, folded in.
- `BK_CSS` 1952 → 2387, `_rec_row` 2249 → 2889 (REPLACES): the second written once.
- `MODULES_VERSION` 1 → 2 → 3 → 4 (2683, 3161, 3750, 3856): written once, `= 4`, where the first stood. **`lab_alerts` sets 5 and `lab_centre` 6 from outside at mount — untouched; the Step 0 table shows 6 on both files.**
- The 28 capture lines go with the layers.
- **Outside names kept at module level:** `modules`, `MODULES_VERSION`, `_row_rec`, `_old_row` (wrapped by `lab_pay`, `lab_slip` with `_wrap_row`), `day_money` (asked by S1498's `_marked`), every page function whose endpoint another module wraps (`samples_page`, `reports_page`, `books_page`, `estimate_page`, `desk_page`, `check_page`, `lab_page`, `balances_page`, `api`).
- **Proof specific:** all 20 of this file's addresses as five logins, old and new, bytes equal; the POST door's actions; the Step 0 table (which object each of the twelve wrapped endpoints holds after the whole door mounted — must be the same outer wrapper class on both); the 50 walks green; mutants: one layer's addition removed from `api`, from `attach`, from `rec_balance_page` → each a red of its own.

### Kit c5 · `lab_masters_page.py` (2,700 lines; 10 names, 27 extra bindings)
- `api` ×7 (705; 1208 S1201; 1409 S1293; 1617 S1295; 2037 S1299; 2208 S1300; 2663 S1301): folded in reverse, newest actions first. **`lab_master.api` wraps it once more from outside (`P.api = api`, 904) and calls `_api_old()` — the folded `api` is what `_api_old` becomes; its answers for `rate`, `bulk`, `undo`, `bulk_undo`, `pkg`, `pkg_ok`, `pk_all`, `pkg_add` keep status 200 on success (lab_master's `sync` reads the status).**
- `model5` ×7 (845; 1486; 1543; 1804; 2157; 2243; 2312 S1427): one function, the seven passes in order.
- `page` ×4 (674; 1184 REPLACES; 1392; 1600), `draw5` ×4 (1113; 1382; 1560; 2003), `model` 294 → 1734, `_mka_cards` 1914 → 2192, `_tat_row` 597 → 1356 (REPLACES): folded as above.
- `CSS` built from itself ×4 (470; 977; 1852; 2284), `JS` ×3 (499; 984; 1857): the final text once, at 470 and 499; `KINDS` 37 → 798 (`m_dup`, `m_mka`): written once — **`lab_costs` adds `m_exp` and `lab_master` adds `m_test`, `m_cost`, `m_sw` from outside at mount: untouched.**
- `rates_page` 2366 and `packs_page` 2604 (S1429, S1431) are not layers: `lab_master` takes their addresses over at mount and still opens them on `?old=1` / `?v=more` — untouched.
- **Outside names kept at module level:** `rates_page`, `packs_page`, `api`, `estimate_rates`, `KINDS`, `_fin_db`, `user`, `may`, `_bad`, `num`, `con_ro` (all read by `lab_master` / `lab_costs` as `P.`).
- **Proof specific:** `/finance/lab/masters` on its four tabs, `/finance/lab/rates`, `/finance/lab/packages` (through `lab_master.view`, and with `?old=1`), `/finance/lab/tests`, `/finance/lab/tests/expenses` as manoj and bhawna, old and new, bytes equal; the POST door's action list; `walk_s1445`, `_1446`, `_1427`, `_1470`–`_1474` green.

### Kit c6 · `lab_bhawna.py` (786 lines; 2 names, 2 extra bindings) — the small one
- `home_data` 305 → 600 (S1330 wraps), `attach` 580 → 781 (S1334 wraps): folded in. **`lab_alerts` wraps `LB.home_data` and `LB.offtime_rows`, `lab_staff_fast` re-binds `LB.staff_data` from outside — kept at module level.**
- The `view_functions` block 573–577 (`s1283_pending`, `s1198_subah` wrapped with `_w_lab`) is the first layer's own: untouched.
- **Proof specific:** her home feed (`/finance/lab/b`, its `api_home`), the check page, the off-time list as bhawna and manoj, bytes equal; `walk_s1322`-family and `_1408`, `_1416` green.
- **At this kit's close the Register's drift line reads 0 for the four, F-2281 and F-2282 are closed by the read of her desk, and NK's line on the card says "clean-up done".**

## C · WHAT A KIT NEVER DOES
No rename · no helper moved to another file · no new index · no new feature or word on a screen · no `.json` in a kit without its `.gitignore` line · no name or number in the kit · no install while another project's clean-up kit is between its publish and its install · no second kit before the first is read live from his login.

*S744 · the NK Pathology chat · Fable 5.1 · 20-Dec-2026 · reading only; the kits take their numbers from `board/_numbers` when each is built.*
