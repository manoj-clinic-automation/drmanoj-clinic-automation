# S1104_NAMES_LEARNER — Sanjeevni, S618, 06-Dec-2026 · S617_BUILD_SEQUENCE item SJ-1 · F-1992

**His word:** 00:40 06-Dec — the build sequence FINAL, built from this session (SJ-0 then SJ-1).

**Why:** the bill-name learner (`item_check.learn`, S454 11.2 — it fills `s454_item_name`, the learnt "dealer's printed name → Marg item"
map that SJ-2/SJ-3 make every matcher read) lives inside `purchase_app.sarvam_compare`, which runs only when a page that calls it is
opened (his Sarvam / items pages; the Needs-you summary only while `purchase.sarvam_trial_until` — 02-Dec — had not passed). The map
grows only when someone happens to open a page. A learner rides a scheduled job, never a trial date (A-D221).

**What changes:** NEW `/root/finance/names_learn.py` — runs that same `sarvam_compare` (compare every linked scan not yet compared, then
learn) and writes one heartbeat setting `names.learn_last`. Two crontab lines `# S1104_NAMES_LEARNER`: **00:05** (after the 23:59
rematch links the day's scans, before the 00:12 order book and the 00:20 nightly check) and **18:05**. `purchase_app.py` and
`item_check.py` are NOT touched (step 5's list, A-D211) — read only, pinned. No service restarted. `purchase.sarvam_trial_until` now
gates only his old trial summary line; nothing the learner needs reads it.

**Readers (Rule 0):** writes only what opening his Sarvam page writes (`purchase_sarvam_check`, `s454_item_name`) + `setting
names.learn_last`. Reads `assets.db` READ ONLY through `purchase_app._assets_con`. The strike list (S488) is honoured by the learner itself.

**Proof:** walk on the 06-Dec copy + a made-up assets.db in the app's shape (built from the copy's own linked bills, no real paper) 7/7 —
the trial date long past, the job compares every linked scan (29 December checks taken away come back); nothing else written; the
heartbeat; a second run adds nothing; the map taken away is learnt again (121 of 127; a name whose Marg line now carries another name is relearnt on Marg's current name and listed; a CLASH = the old Marg name still on that bill -- red, named); a struck pair
stays out; no assets.db → says so, exit 0, map untouched. Control on the live files 6/7 red (the "nothing else written" check rightly
green with no job). Mutant (no compare) killed. Rehearsal 9/9. On the server the walk runs on copies of the REAL finance.db and assets.db.

**First proof live:** [5/6] runs one pass; then 18:05 today and 00:05 tonight in `/root/finance/spine/names_learn.log`.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1104_NAMES_LEARNER/undo_s1104.sh`.
