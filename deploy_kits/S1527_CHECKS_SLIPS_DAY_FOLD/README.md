# S1527_CHECKS_SLIPS_DAY_FOLD (the parent, S748, 21-Dec-2026) -- clean-up step p10, part 2 of 2: Check karein, the slip log and the day check, every function written once
**What he notices: nothing.** `/root/finance/check_screens.py` 8edb56e1 (2,532 lines -> 2,510) . `slip_log.py` 4c1cb332 (3,878 -> 3,810) . `day_check.py` b34850f7 (2,931 -> 2,920) -> TO_PINS.md5.
Twenty-two functions and three constants had been re-written 31 times by S1022 - S1468. Now: each first body is `<name>_own` (or `_s1029_split_own`) and the
final `<name>` calls it once with each later kit's part in the order it ran, marked `# was S####:`. Where a kit called the earlier answer twice or fell back to
it on a fault, that stage stays its own named function, once: `day_check._check_day_net` (S1034's net reading; S1074's join reads it and falls back to it).
`attach`, `blood_pending`, `xray_pending`, `_s1029_split` (S1029's split, S1036's once-a-request memo, S1051's 'Sirf X-ray') and `noid_candidates` carry two
kits each in one body. `LAB_WEEK` 14, `LAB_WINDOW_DAYS` 30, `PEND_BLOOD_DAYS` 30 are set at their first lines (each was re-set later; all are read only when a
function runs). check_screens' import-time edits of the page text (S1026, S1042, S1054) are one block at the end, in the order they ran.
**Dropped as dead:** slip_log's first `name_mismatches` (replaced by S1462's, never called since).
**Step 0 (which object is really used):** on an imported copy, no route, list, default, closure or other module held an older object of any of the 22 names
(no `from ... import` of them anywhere); every caller reaches them through the module when it runs.
**Proof:** walk_s1527.py -- old files and new, each on its own copy of the live database with the clock pinned, slip_log, records (with check_screens) and
day_check mounted in a bare app: 960 doors for the doctor, a desk login and a viewer; the day check of 45 days with its cards in both languages; the pending
lists, the split (twice, and after an answer), the no-ID matches for every held name and made-up ones; the photo pick lists; the writes (the auto rules, the
answers in their check form, an ID with letters) -- 1,491 answers and all 538 tables after: EQUAL. Made-up rows (W1527, the copy only) give every folded part
something to do. 27 mutants (each folded part turned off), 27 red. Python 3.9.25.
**The one line (phone or PC):** `publish S1527`. After the double-click of PUBLISH_ALL.bat instead:

    cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1527_CHECKS_SLIPS_DAY_FOLD/install_S1527_CHECKS_SLIPS_DAY_FOLD.sh

**Undo:** `bash /root/deploy/repo/deploy_kits/S1527_CHECKS_SLIPS_DAY_FOLD/install_S1527_CHECKS_SLIPS_DAY_FOLD.sh --undo`
