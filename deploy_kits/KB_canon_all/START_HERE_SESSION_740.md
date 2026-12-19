# START HERE — SESSION 740 — written at the S739 close (the NK Pathology chat), 19-Dec-2026, early morning

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 740 is RESERVED for the NK Pathology chat** (a pinned write on `board/_numbers` as the first act). First line of every reply: **NK PATHOLOGY chat · S740**. Never run `git` in the device shell. Read the day page; check once that the nightly ran again on 19-Dec from 07:30 (S1481, the parent's).
2. **THE WORK IS THE BUILD, his word 05:45 and 05:48 on 19-Dec. Do not ask again whether to start.** Read whole: `claude/S739_PATIENT_CARD_BUILD_PLAN.md` (also `03_WORKING_PAPERS\S739\` and canon). It holds what was found, his rulings D1546 – D1551, the four kits, the patterns for the typed values. The drawing, FINAL: `https://claude.ai/artifact/DF2g743RQdU3KdjCo3ktHn` (ten boards; their source `03_WORKING_PAPERS\S739\S739_patient_card_drawing_source.tgz`).
3. **The live bytes: the 19-Dec bundle or a newer one.** Every NK pin of the Register's §S739 table was equal to it (38 files); nothing is DECLARED-PENDING.
4. **Before the first change, read whole:** `lab_journey_web.py` bf9811a4, `lab_journey.py` 1119ab83, `lab_bhawna_pages.py` 01bed939, `lab_activity.py` 52573a40 (10, 6, 8, 6 changes since anyone did). Book **v21** §1, §2, §4 and the Runbook §2N.

## The work, in order

**First** — what he, Dr Bhawna or the staff found in using it.

**Then the four kits, one at a time, each installed and looked at before the next:**
- **A · the card** and the call bar.
- **B · payments and discounts** at reception: Receive payment for any patient, Authorise, "Add slip" on every patient reception enters. When it is live, tell him reception can enter the payment of 15-Dec Lab No. 7.
- **C · "Correct in Labmate"** on the lab's page: left from yesterday first, then today.
- **D · the typed values**, after the count on a current full copy on the server.

**Then** — the website (its admin address is asked; he signs in himself through the browser's form card) · changing a test's lab on screen everywhere · Dr Bhawna's report texts (D1435), drawn first · the machines' repairs and AMC into Monthly expenses.

**ON HOLD: the patients' page with QR. PARKED: WhatsApp, till the errors are gone.** Neither is raised again unasked.

5. **Read live at the open:** `/finance/lab/tools/labmate` (73 lines on 19-Dec: support has not begun) · "no report time yet" on `/finance/lab/tests` (ten) · PS in hand on `/finance/lab/b/ps` (NK −23, DTH none) · 16-Dec Lab No. 10 (LBC, Agilus, by 20-Dec) · the day statement's CHECK lines.
6. **Waiting on people:** Labmate's support · Dr Bhawna (three preparation notes) · his salaries and internet, the tests without a rate · the DTH laptop's Drive (F-2263) · reception's mobile number, only if the staff list does not have it.
7. **Settled, not to be raised again unasked:** package prices cheaper than a test inside them (D1536) · Labmate's charges for direct and indirect bilirubin.
8. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace, the slips included; no name in the repository, a real case gets another name before its walk is written (F-2323); a staff login is used to READ only; staff screens Hindi but the payment card, the slip and the lab's correction list in English (D1547); his and Dr Bhawna's English; costs only on his and Dr Bhawna's pages; nothing on the parent's files without a PLANNED line; no reading, critical value or PS to reception; amounts on the lab's page only where reception and Labmate differ (D1549); chat short; no technical questions to him. One kit at a time, one line: `publish S####` in Termius. If Termius is not to hand: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`.

**The template for a kit:** `deploy_kits\S1480_LAB_FIX_PAYMENT` (installer, `live_look.py`, `same_look.py`, `day_look.py`, its own walk and the 39 earlier ones, undo). The rehearsal root after S1478, with the scripts (`reh80.sh`, `runw.sh`, `mut80.py`, `seal.sh`, `prof/`): `03_WORKING_PAPERS\S737\s737_root80_madeup.tgz`; put S1480's `to/` on it. The 39 walks run in under a minute, five at a time on four lines (`xargs -P 4 -n 5`). A `.json` in a kit needs its exact-path line in `.gitignore` (F-2289).

*Written at the S739 close, 19-Dec-2026, 06:0x IST.*
