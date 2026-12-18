# START HERE — SESSION 735 — written at the S733 close (the parent, Opus 5.5, full EOS), 18-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 735 is RESERVED for the parent (session_next 736; 734 NK Pathology, open at this close).* **Model: OPUS 5.5.**

**Counters at this close:** D1529 · F-2299 · A-D292 · kit: read it at the take (S1459 or later) · session 736.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S735`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. Done 9 of 20; p14 is done; p18 (the salary flow) is the next step of the plan.
3. Work from `$HOME/s735` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** Touch nothing in `/tmp` you did not make (other chats' folders are there). No kit is tested inside the repository (F-2247, F-2269).
4. A number is READ from the document just fetched, printed, then written (F-2255).
5. **Pins (F-2267):** the bundle first, THEN the Register's DECLARED-PENDING rows and the board's `installed_` lines, then the newest kit that carries the file. **S733's nine files are pending to the 19-Dec bundle:** read them against it first.
6. **Python:** the server is **3.9.25** (F-2291). Rehearse on 3.9; the tracker's files with their own venv (3.11).
7. `GET /finance/api/whoami` first: **the built-in browser was left signed in as Shivani.**
8. **Hand every install both ways (D1525):** `publish S####` in Termius; or the PC: Windows+R `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then in the server window `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`. The server fetches by itself only at :07 and :37.

## WORK 1 — HIS FOUR THINGS OF 12:38, AND ONE OF MINE (build these; say the plan in a few lines first)

**0 · The new call list's store into the nightly backup (F-2298), first, small.** `/root/state_backup/clinic_state_backup.py`, the list that holds `/root/portal/call_review.db`: add `/root/portal/call_rules.db` and `/root/wa/call_facts.db` (absent = FATAL 41, so the installer proves both present and sound first). Read the next morning's bundle for them.

**1 · Blood reports (F-2296; D1528).** Files: `/root/finance/slip_log.py` f450635f (`blood_pending`, `_report_for`, LAB_WINDOW_DAYS 14, PEND_BLOOD_DAYS 30, `lab_report`, `lab_noid`, `blood_order`) and `check_screens.lab_items`; the evidence with the IDs is on his PC only: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S733\BLOOD_REPORTS_EVIDENCE.txt`.
- A report whose name is not the ID's patient is **not filed**: Shivani gets one tap, "Is this <name> (<ID>)?", with the patient whose order is open offered first. Names by the estate's fuzzy rule, not letter by letter.
- The three wrong copies are moved to the right patients (undo kept).
- A late report clears the line as long as the patient is on the list (one number of days for both).
- A subject with the closing bracket missing still gives its ID.
- First read which of the four came again since (he was told on 18-Dec to have the lab mail the 4-Dec one again that day).

**2 · Genset (D1526).** His words: "filled once in a month, and I want the diesel alert to come up at 25% Diesel tank reading, which is taken every Monday by Sukhveer. So in Shivani and wherever it should show the last reading, and if the reading is below 25%, everybody should be alerted to get generator refilled with diesel." The reading: `sj_diesel(day, pct, by_whom, at, voided_at)` in `assets.db` (`/root/assetapp/staff_jobs.py` 62747d09); fills: `rm_fuel`. The morning card's line: `/root/finance/morning_entry.py` 6d0e1fb7, key `genset`, "kal diesel bhara?". It becomes the last reading with its date, no daily question; below 25 % a red line and a push to every staff member and to him, until a fill is entered or a newer reading is 25 % or more. A Monday with no reading says so.

**3 · Scooty and bike lines (D1527).** His words: "there should be an option on that whether it was refilled today or not, yes or no, for both vehicles. And if not, then they select that option and this notification then becomes accordingly." Cause, read in the code: a card runs **noon to noon** (`Days.window`, `_in_window`), so scooty petrol dated today and entered after noon belongs to tomorrow's card and today's stays late. The bike line was answered by its ₹200 and still waits: "meter baaki", while the bike's last meter reading is of 08-Dec (the meter does not work). Build: the line asks "Aaj petrol bhara?" Haan / Nahi for each; an entry of that date counts for that date whatever the hour; the bike's line does not wait for a meter until the meter works (one switch). Check first in `assets.db` that the day's two ₹200 entries are two fills, not one written to the wrong vehicle.

**4 · When the scooty needs petrol (D1527).** His words: "the tracker takes the readings and we enter the Scooty petrol which is filled. So by that log, try to set an alert when petrol refill is needed for Scooty. When bike meter becomes operational reading, then we will apply this for bike also." `rm_vreading` (source `tracker`, km) since the last `rm_vfuel` fill, against the km each earlier fill lasted. Count on the copy first how many fills there are: with too few, start from a plain km figure and say so to him. The alert to Shavez and Shivani, once, and on the line.

These are small changes on screens he knows: no mock-up unless he asks; the wording of 1, 2 and 3 is shown to him in three lines before the kits.

## WORK 2 — THE SALARY MONTH-END FLOW (plan step p18; D1518) — ONLY ON HIS WORD "start salary"
His word 18-Dec 06:54: "add to list the attendance salary build decided earlier this month, which we can do before month end". It is **the salary Month-end flow**, plan FINAL on 02-Dec (S601; F-1947), its screens passed: `https://claude.ai/artifact/SDmhNsALoB5cUoPhjLsF6K`. No new mock-up unless a screen changes. **Its hold is lifted.** Target: live by 28-Dec, so that December is closed and locked on it in the first days of January.

1. **The ledger close and the informed flags as steps inside the register's Month-end flow** (`/register/salary/flow`, `staff_register.py` FLOW_SHELL), before Sheet 2 can be approved; `/ledger/salary` retired, its address opens the flow.
2. **Two taps, no `confirm()`**: the close, the approve buttons, the lock (his browser cannot answer a pop-up).
3. **The lock desk stops on a salary below zero** (`/register/salary`, `salary_lock`): per row "Carry all into next month" (a next-month advance in the ledger) · "Forgive fines" (late / uniform / i-card ticked, reason kept; the ledger's `/salary/waive` moves here; Sheet 2 may need one more approval) · "Forgive an amount" (typed, reason); the rest carried.
4. **The lock total in two:** cash to hand over · shortfalls carried.
5. **The close report in plain words** on the flow.
6. **The ledger's New entry warns** when a month's cuts pass the pay earned (as `advance_view` already reads).

**Files, all the parent's, pins of the 18-Dec bundle:** `/root/staff_register/staff_register.py` ea6f7907 (7,887 lines) · `/root/staff_ledger.py` dcb06b9b (6,161) · `/root/staff_register/salary_policy.py` c3653896 · `advance_view.py` e80a525a. Each read whole before the first touch; they moved since the plan (S995–S1402), so the plan is laid on today's code first.
**Proof it owes:** `salary_policy.compute()` called, never changed: October and November locked figures identical before and after, to the rupee; a locked month stays locked; a walk on a made-up register and ledger with a salary below zero; staff pay never in the chat, never in canon. `/root/wa/staff_ledger.py` 06bf03cb is an old copy: not the live one.

## READ FIRST, ONE LOOK EACH (what S733 could not see)
- **The hand-over end to end:** did Shavez listen, call, and did the result come by itself (`With Shavez` on the Call Console)? Did the pushes reach both phones? Does Listen play on his phone? `https://followup.dr-manoj.in/portal/console/calls`
- The AI's reading of one bad-language call was wrong; it stands as "Problem" with his note. He does not want a reason picker.

## First chance, small
- D1525's two lines into the common project text (a v1_2 for his paste, with the next change of that text; not alone).
- `*.ps1` in `.gitattributes`: four kit files are CRLF and their sums with them; pin by file, not by a blanket rule.
- **Read from Bhati's login** when he or the owner signs in once (S1428). **S1438 from Shavez's login** once: "Theek karein" on a slip.
- **F-2268**, on his word. Still owed from 727: Shivani after 08:00, Alisha after 20:00, Shavez's round trip.

## Then, on Opus
p7 (the notices' fold, with F-2256), p8, p9 with F-2250, p10, p11, p12, p13. Two clean-up installs a day; nothing he sees changes. Step 0 before each fold.

## Carried
- The "How are you" WhatsApp message (his "final" of 08:16 covers its wording; the template is not submitted) and the WhatsApp reminder lists reading the new call list.
- **Extra Sunday jobs** for Shavez, Alisha, Shivani and others: LATER, on his word.
- Sandeep / Surendra / Vikky: their homes next, from `STAFF_HOME_CHECKLIST_v3.md`. Darpan and Bhati reviews. The Help centre's outline (PROPOSED).
- Shavez in every stock count: ON HOLD until Sanjeevni's plan V2 is complete (D1460; F-2200).
- F-2185 · F-2152 · physio K5 (Bhati's finger) · GST (first message 07-Jan-2027) · the ₹3,200 flag of 5-Dec · F-1848 · F-2135 · F-2227.
- Shavez's month checklist: ON HOLD on his word.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up · 13-Dec every day is a working day · 16-Dec 20:38 a phone screen is compact · 18-Dec **"only answer" means nothing is started; a build begins on his word** · 18-Dec no reason picker.

**Standing rules:** as START_HERE 733's + D1523–D1528 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
