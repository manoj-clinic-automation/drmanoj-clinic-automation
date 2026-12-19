# START HERE — SESSION 744 — written at the S740 close (the NK Pathology chat), 20-Dec-2026, early morning

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections (also his folder `labmate data files`, needed for a rehearsal); **session 744 is RESERVED for the NK Pathology chat** (a pinned write on `board/_numbers` as the first act). First line of every reply: **NK PATHOLOGY chat · S744**. Never run `git` in the device shell. Read the day page.
2. **What he, Dr Bhawna or the staff found in using it comes first.** Ten kits went live on 19-Dec; read the live pages before answering.
3. **The live bytes: the 20-Dec bundle or a newer one.** Every NK pin of the Register's §S740 table was equal to it; `lab_reader.py` 02f0d369 is not in the bundle (from S1487's `to/`). Nothing is DECLARED-PENDING.
4. **Before their next change, read whole:** `lab_journey_web.py` f75a5841, `lab_bhawna_pages.py` 0fc17323, `lab_journey.py` dd738d2d, `lab_activity.py` ca598ead. Book **v22** §1, §2, §4; the Runbook §2N.

## The work, in order

**A · The alerts for Dr Bhawna's iPhone** — plan and every text: `S740_DR_BHAWNA_ALERTS_PLAN.md` (project, canon, `03_WORKING_PAPERS\S740\`). Settled with him word by word; **his word to build has not come. Ask once, then build.** Install 1: the alerts, reception's one Urgent button (the test buttons go), her on/off page. Install 2: the NK Pathology app (the parent's `portal.py` and `ring_common`: a PLANNED line first). The icon is ready.

**B · The money, D1568.** Step 2, till 31-Dec: `lab_disc.state` worked out silently beside the day statement on every bill since 1-Dec; a LIST for him (not a screen) of each bill where the amount changes; reception's same-day "not entered" reminder. Step 3, 1-Jan, only after his yes: statement, totals and month-end read the one sum; a closed day stays closed, with "Added later for this day". Wordings and drawing: `https://claude.ai/artifact/1tAP8fhXyhVQRw4gXL7vgT`.

**C · Labmate's support.** They go on with the 10 packages on Monday 21-Dec with `D:\Downloads\NK_Labmate_packages_step_by_step.pdf`. A timer in chat S740 reads the result at 18:35 that day. Here: `/finance/lab/tools/labmate` ("For Labmate · 10" on 20-Dec; our copy is read at 00:25, 06:25, 12:25, 18:25) and `/finance/lab/masters?tab=packages`.

**D · Then** — the website (its admin address is asked; he signs in himself through the browser's form card; Screen 4 at ₹2,500, his ₹2,950; "24 hours" on every package) · changing a test's lab on screen everywhere · Dr Bhawna's report texts (D1435), drawn first · the machines' repairs and AMC into Monthly expenses.

**ON HOLD: the patients' page with QR. PARKED: WhatsApp from the lab phone.** Neither is raised again unasked.

5. **Read live at the open:** the discounts waiting on `/finance/lab/b/balances` (two on 20-Dec: Lab No. 10 and 8 of 19-Dec) · "Correct in Labmate" on `/finance/lab/pending` (three old ones) · 18-Dec Lab No. 7 with Dr Bhawna · PS in hand on `/finance/lab/b/ps` (neither entered, one spoilt) · 16-Dec Lab No. 10 (LBC, Agilus, by 20-Dec) · whether a statement ever showed "Labmate still shows …" (S1498, not yet seen live).
6. **Waiting on people:** Labmate's support · Dr Bhawna (PS, three preparation notes) · his salaries and internet, FSH and LH, ten report times · the DTH laptop's Drive (F-2263).
7. **Settled, not to be raised again unasked:** package prices cheaper than a test inside them (D1536) · Labmate's charges for direct and indirect bilirubin · a separate page for discounts (no: D1568).
8. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace, the slips included; no name in the repository, a real case gets another name before its walk is written (F-2323); a staff login is used to READ only; staff screens Hindi but the payment card, the slip and the lab's correction list in English; costs only on his and Dr Bhawna's pages; nothing on the parent's files without a PLANNED line; no reading, critical value or PS to reception; no `alert()` / `confirm()` on a page (F-2341); chat short; no technical questions to him. One kit at a time, one line: `publish S####` in Termius. If Termius is not to hand: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`.
9. **An install stopped?** Read its log before anything is said or changed (F-2342): `grep -E '^!!|^\[|RED' /root/deploy/S####_install.log | cut -c1-700`

**The template for a kit:** `deploy_kits\S1498_LAB_STATEMENT_APPROVED` (installer, `live_look.py` and `same_look.py` as mended, `day_look.py`, its walk and the 49 earlier ones, undo). The rehearsal set: `03_WORKING_PAPERS\S740\s740_root98_madeup.tgz` → `$HOME/s734`, its `README.txt` first: `runw.sh`, `reh.sh`, `seal.sh`, `seed_day.py` (one full made-up day: rehearse on it too). The earlier walks run with the rule off (`LAB_DISC_SINCE=off`), about a minute in eight groups. A `.json` in a kit needs its exact-path line in `.gitignore` (F-2289).

*Written at the S740 close, 20-Dec-2026, 05:0x IST.*
