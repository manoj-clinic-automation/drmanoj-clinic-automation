# START HERE — SESSION 739 — written at the S737 close (the NK Pathology chat), 18-Dec-2026, night

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 739 is RESERVED for the NK Pathology chat** (a pinned write on `board/_numbers` as the first act). First line of every reply: **NK PATHOLOGY chat · S739**. Never run `git` in the device shell.
2. **The live bytes: 27 files DECLARED-PENDING to the 19-Dec bundle** (the Register's §S737 table, nine; §S734's, sixteen not moved since; S732's `lab_costs` ad2177dd, `bhawna_home` 32119a74). Before that bundle, take them from the kits' `to/` folders. The newest: `lab_door` **163a5ad0** (26 mounts) · `lab_labmate` **82d83497** · `lab_test_list` **a0e99c85** · `lab_master` **589650eb** · `lab_names` **271b5874** · `lab_one_exam` **901792c3** · `lab_ps` **c4e66695** · `lab_payfix` **ffc706c0** · `lab_tools` **f314be43**.
3. **Read first:** the Runbook §2N · the Book **v20** §1, §2, §4. **Before the first change of any of them, read whole:** `lab_journey_web.py`, `lab_journey.py`, `lab_bhawna_pages.py`, `lab_activity.py` (10, 6, 8, 6 changes since anyone did). Until then a new file may wrap them, as `lab_ps.py` and `lab_payfix.py` do.

## 4 · The work, in order

**First — what he, Dr Bhawna or the staff found in using it.** It comes before anything new.

**Then — the website** (nkpathology.com). He has its user name and password and asked whether the assistant can put the tests and packages there itself. Its login page's address is asked; `/admin` gives 404. He signs in himself through the browser's form card, never in chat. Look first, change nothing: what it runs on, what can be edited, whether his list can go in; then tell him in three lines.

**Then** — changing a test's lab on screen everywhere · Dr Bhawna's report texts (D1435), drawn first · the machines' repairs and AMC from the assets app into Monthly expenses.

**ON HOLD (his 20:02): the patients' page with QR. PARKED (his 20:09): WhatsApp, till the errors are gone.** Neither is raised again unasked; the errors are Labmate's list and the ten report times.

5. **Read live at the open:** has Labmate's support begun (`/finance/lab/tools/labmate`, 73 lines on 18-Dec; LBC's new code must meet our `x:lbc`) · "tests have no report time yet" on `/finance/lab/tests` (ten) · PSDTH's stock in hand on `/finance/lab/b/ps` · Correct a payment (`/finance/lab/payments/fix`): anything under "Looks entered twice"? · "Not on our list" on `/finance/lab/tests/names` · 16-Dec Lab No. 10 (LBC, Agilus, by 20-Dec).
6. **Waiting on people:** Labmate's support · Dr Bhawna (three preparation notes) · his salaries and internet, the tests without a rate · the DTH laptop's Drive (F-2263).
7. **Settled, not to be raised again unasked:** package prices cheaper than a test inside them (D1536) · Labmate's charges for direct and indirect bilirubin.
8. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace; no name in the repository, a real case gets another name before its walk is written (F-2323); a staff login is used to READ only; staff screens Hindi, his and Dr Bhawna's English; costs only on his and Dr Bhawna's pages; nothing on the parent's files without a PLANNED line; no reading, critical value or PS to reception; chat short; no technical questions to him. One kit at a time, one line: `publish S####` in Termius. If Termius is not to hand: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`.

**The template for a kit:** `deploy_kits\S1480_LAB_FIX_PAYMENT` (installer, `live_look.py`, `same_look.py`, `day_look.py`, its own walk and the 39 earlier ones, undo). The rehearsal root after S1478, with the scripts (`reh80.sh`, `runw.sh`, `mut80.py`, `seal.sh`, `prof/`): `03_WORKING_PAPERS\S737\s737_root80_madeup.tgz`; put S1480's `to/` on it. The 39 walks run in under a minute, five at a time on four lines (`xargs -P 4 -n 5`). A `.json` in a kit needs its exact-path line in `.gitignore` (F-2289).

*Written at the S737 close, 18-Dec-2026, 21:5x IST.*
