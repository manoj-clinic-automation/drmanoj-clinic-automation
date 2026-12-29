# S1717_SCANAPP_SMALL_THREE — the Scan App, session 806, 29-Dec-2026

**Why.** Plan card c2g, tidy-up 7 of 8 (S724 kit 7). Three small files had grown by layers: a name defined again later, the earlier
one kept under a saved name (`_s1142_row_was = _s1130_row`) and called by the new one; tables and word lists added to with
`DDL = DDL + (...)`. F-2106(b) rides beside as its own line.

**What he sees.** Nothing changes — the Renewals list, the sorting desk, the after-the-fact checks, the 02:45 state file and the hourly
insurance message answer exactly as before. One word: a renewal every month now reads **"1 month"**, not "1 months" (F-2106(b)).

**Files.**
- `/root/assetapp/renewals_one.py` 70ff84e2 → TO: `section_top`, `init`, `_s1130_row`, `_s1130_come`, `_keep_form` bound once — each
  earlier body now carries the name its next layer already called (`_s1143_top_was`, `_s1262_init_old`, `_s1142_row_was`,
  `_s1142_come_was`, `_s1147_form_was`), the saving lines gone; `DDL`, `TABLES`, `KEEP_HOW`, `CSS1142` hold their final value where they
  are first set (each addition marked `# was S1140 / S1142 / S1147`). `every_word` gives "1 month" (F-2106(b), the one line that
  changes behaviour). `VERSION` unchanged (S890); a new `FOLDED = "S1717"`.
- `/root/assetapp/sorting_desk.py` fda55ebe → TO: `waiting`, `_hint`, `covers`, `paper_json` (twice), `save` the same way
  (`_s1106_*_before`, `_s1140_paper_before`); `DDL` final where it is set, its last line the credit-note table; `S835_DDL = DDL[-1]`.
- `/root/shared/scan_checks_s441.py` eb6ca742 → TO: `answer` (twice), `_refused_pair`, `s1091_apart`, `s1091_settle`,
  `settle_differing_s826` the same way; `VERSION = "S441.3"` once, at the top. The two `__main__` branches (`pass`, `s1101`) each bind
  `_db` and `r` once in their own branch — left as they are.

Every name the other files use is kept: the parent's path imports of `renewals_one` (`vehicle_rows`, `fix_expiry`, `add_vehicle_row`,
`VPAPER` — planned_S641_S1156), `asset_register`'s `S441._s1091_refused_pair_before` (still the first body), and every final name.
The finance process loads `renewals_one` by path; it reads the new bytes at its own next start (the same behaviour, but the word).

**Proof.** `eq_s1717.py` (the code proof): the live module beside the kit's, every module attribute — 427 functions with the same
byte code, constants, names, arguments and defaults (only their own names and line numbers differ), every value equal, the one
intended difference `every_word`. `walk_s1717.py` on the real app (every live module, the live shared readers), made-up root, frozen
clock, run twice live and once with the kit's files: renewals of every group and cadence, bills on each lane; the route table, every
view's name, the schema made at mount; every GET of /renewals and /desk for his login, Shavez, reception, no login; the renewals and
desk doors with fields and the store after each; the renewals, desk and checks functions; the three files' command lines — 463
answers, byte for byte, but 8 where "1 months" became "1 month" (`--fix`); with the folded files alone (no F-2106 line) all 463
equal. Control (`control_s1717.py`: S1147's style dropped) red; `mut_s1717.py` 10/10 fold mistakes red. The installer also runs, on
a copy of his database, the hourly insurance-message check and the duplicate rule's check with the old files and the new: the same.
Rehearsed on a made-up box-shaped root.

## Install (the owner)
After the publish, on the phone: `publish S1717`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1717_SCANAPP_SMALL_THREE/install_S1717_SCANAPP_SMALL_THREE.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1717_SCANAPP_SMALL_THREE/undo_s1717.sh`

check: crawl -- no address changes; the doctor's existing checks see the pages as before.
