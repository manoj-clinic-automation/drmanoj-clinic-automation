# S1524_MONTH_JOBS_FOLD (the parent, S748, 21-Dec-2026) -- clean-up step p10, part 1 of 2: Darpan's monthly jobs file, every function written once
**What he notices: nothing.** `/root/finance/month_jobs.py` b45aabc6 (2,189 lines -> 2,140) -> TO_PINS.md5.
Four functions had been re-written by S1156, S1239 and S1240 (seven extra bindings); each is now written once, the later kits' parts marked `# was S####:`:
`init` (the mount, then S1156's words on the owner page, Kaagaz ki yaad, the hub and Gaadi ki jaanch) . `ensure` (S687's tables, then S1239's repairs table,
then S1240's done-record table) . `item_label` (S1239's new item words first) . `_gv_msg` (S1240's two jobs' words, then S1239's).
**Dropped as dead:** the first `paper_rows` (the typed dates; never called since S1156, which said so).
**Step 0 (which object is really used):** every caller reaches these names through the module at call time (`_ensure`, the pages, `finance_app`'s
`month_jobs.init`); no route, list or other module held an older object. The four page views stay wrapped at the mount exactly as S1156 wrapped them.
**Not in this kit:** `hub_panels.py` (the pharmacy Hub, Sanjeevni's -- left to Sanjeevni's own clean-up). Part 2: `check_screens.py`, `slip_log.py`, `day_check.py`.
**Proof:** walk_s1524.py -- old file and new, each in a bare app with made-up logins, on a copy of the live database and on a fresh one: 1,838 answers
(every page for darpan / manoj / shavez at four clocks, every message word, 16 saves: the owner's lists, the switch both ways, the vehicles check with
repairs, two fixes, a PUC, a service, a paper date, the join), every mj_* table after, the route table and the four wrapped views -- all equal.
5 mutants (each folded part dropped), 5 red. The old walks S1156, S1239, S1240, S1242 read the same on both (their switch-OFF cases fail on both:
the live card is ON). Python 3.9.25.
**The one line (phone or PC):** `publish S1524`. After the double-click of PUBLISH_ALL.bat instead:

    cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1524_MONTH_JOBS_FOLD/install_S1524_MONTH_JOBS_FOLD.sh

**Undo:** `bash /root/deploy/repo/deploy_kits/S1524_MONTH_JOBS_FOLD/install_S1524_MONTH_JOBS_FOLD.sh --undo`
