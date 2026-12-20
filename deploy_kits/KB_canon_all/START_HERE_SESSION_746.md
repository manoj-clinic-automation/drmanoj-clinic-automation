# START HERE — SESSION 746 — written at the S744 close (the NK Pathology chat), 20-Dec-2026, morning

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 746 is RESERVED for the NK Pathology chat** (a pinned write on `board/_numbers` as the first act). First line of every reply: **NK PATHOLOGY chat · S746**. Never run `git` in the device shell. Read the day page.
2. **First, two reads (nothing to build):**
   - the day page of 21-Dec: `lab_door.py` a9686bea · `lab_journey.py` ed9f2d73 · `lab_journey_web.py` 286ae6c5 · `lab_bhawna.py` dcf9cd77 must be CONFIRMED by the 21-Dec bundle (DECLARED-PENDING at this close). `lab_reader.py` stays BLIND till the parent mends F-2345.
   - from his login, the Balances page's "Labmate last reached us": a time after the lab opened on 21-Dec = the lab PC's copies come through S1503's folded door. If not: read `/root/labdata/incoming/log.txt` through a look, never guess (F-2342).
3. **What he, Dr Bhawna or the staff found in using it comes first.**
4. **The live bytes:** the 21-Dec bundle or newer. **Before the next change, read whole:** `lab_masters_page.py` 8c07fb39 (drift 3) · `lab_bhawna_pages.py` 0fc17323 (drift 14) · `lab_activity.py` ca598ead (drift 7). Book **v23** §1, §2; the Runbook §2N; `S744_TECHNICAL_REVIEW.md`; `S744_CLEANUP_BUILD_PLANS.md`.

## The work, in order

**A · S1507_LAB_MASTERS_FOLD** (kit number taken at S744; plan card `nk_c5`). `lab_masters_page.py` read whole first. api ×7: layers at 1617 (S1295: `bulk` with rule b3, `bulk_undo` of a b3 note) and 2208 (S1300: `mka_ok` from Labmate) hand on to the layer below in mid-body — write each as a step that falls through; the layers' own preambles (`may`, `is_json`) answer in the order they did. model5 ×7, page ×4 (1184 replaces 674), draw5 ×4, model ×2, _tat_row (1356 replaces), _mka_cards ×2, CSS ×4 / JS ×3 built from themselves (the final text once), KINDS (37 → 798; `lab_costs` and `lab_master` add theirs from outside at mount). **Kept:** `P.api` (lab_master's `_api_old` = it), `P.model5`, `P.KINDS`, `rates_page`, `packs_page`, `estimate_rates` (lab_master re-binds). The proof as S1503 – S1508: a walk of every POST action old beside new on a copy of the live lab.db with mutants (its control m1 on the box), fold_look with FOLD_GONE / FOLD_RENAMED, the 50 earlier walks, the rehearsal (dry, red4, red5, install, again, undo, drift). Template: `deploy_kits\S1508_LAB_BHAWNA_FOLD`.

**B · Then, on his word:** the alerts for Dr Bhawna's iPhone (`S740_DR_BHAWNA_ALERTS_PLAN.md`; ON HOLD since 20-Dec 05:32) · the money, D1568 step 2 till 31-Dec, step 3 on 1-Jan after his yes · Labmate's support (the 10 packages from 21-Dec) · the website.

**ON HOLD: the patients' page with QR; the iPhone alerts. PARKED: WhatsApp from the lab phone.** Not raised again unasked.

5. **Read live at the open:** the two discounts of 19-Dec on `/finance/lab/b/balances` · "Correct in Labmate" on `/finance/lab/pending` (three old ones) · PS in hand on `/finance/lab/b/ps` · the FNAC of 19-Dec (Lab No. 8) with Dr Bhawna.
6. **Waiting on people:** Labmate's support · Dr Bhawna (PS, three preparation notes) · his salaries and internet, FSH and LH, ten report times · the DTH laptop's Drive (F-2263) · the parent: F-2345 (the lab's programs into the code bundle), F-2346 (health legs for the lab).
7. **Settled, not to be raised again unasked:** package prices cheaper than a test inside them (D1536) · Labmate's charges for direct and indirect bilirubin · a separate page for discounts (no: D1568) · the 151 small helpers copied across lab modules stay (review §3).
8. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace; no name in the repository; a staff login is used to READ only; staff screens Hindi; nothing on the parent's files without a PLANNED line; no `alert()` / `confirm()` on a page (F-2341); before a saved name goes, grep the walks too (F-2347); chat short; no technical questions to him. One kit at a time, one line: `publish S####` in Termius; or `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`. **One project installs clean-up kits at a time:** say so on the board before the first.
9. **An install stopped?** Read its log first (F-2342): `grep -E '^!!|^\[|RED' /root/deploy/S####_install.log | cut -c1-700`

*Written at the S744 close, 20-Dec-2026, 09:5x IST.*
