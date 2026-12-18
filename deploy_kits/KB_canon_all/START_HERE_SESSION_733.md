# START HERE — SESSION 733 — written at the S729 close (the parent, Opus 5.5, full EOS), 18-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 733 is RESERVED for the parent (session_next 734; 732 NK Pathology, open at this close).* **Model: OPUS 5.5** — his 06:54 on 18-Dec: Fable is not needed for the call list (D1517). *729 was the second part of the S727 chat; `START_HERE_SESSION_729` is superseded by this paper.* If he types "start S729", it means this paper.

**Counters at this close:** D1519 · F-2284 · A-D292 · kit: read it at the take (S1445 or later) · session 734.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S733`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. Three lines to him: Done 8 of 20 · Today · Remaining. p14 (the call list) is first, p18 (the salary flow) second.
3. Work from `$HOME/s733` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** No kit is tested inside the repository (F-2247, F-2269).
4. A number is READ from the document just fetched, printed, then written (F-2255).
5. **Pins (F-2267):** the bundle first, THEN the Register's DECLARED-PENDING rows and the board's `installed_` lines, then the newest kit that carries the file. The 18-Dec bundle confirms every parent file of S727 and S729. Moved by others since: `owner_console.py` f38008e3, `owner_console.html` 0aa0bc09 (Sanjeevni's S1437); `bhawna_home.py` 32119a74 (NK's S1443, pending to the 19-Dec bundle).
6. **Python (F-2266):** rehearse finance, portal and register files with 3.9, the tracker's with its own venv (3.11).
7. `GET /finance/api/whoami` before any read in the built-in browser.

## WORK 1 — THE CALL LIST, WHOLE AND FROM THE SERVER (plan step p14; D1497, D1517)

**Read first:** `claude/S727_CALL_LISTS_FINDINGS.md` (project knowledge: the eight findings, his rules, Kit A done = S1426, Kit B = this) · `S720_CLEANUP_BUILD_PLANS.md`, p14 · `/root/followup_tracker/processor.py` 6c869ed0, `/root/portal/calls_console.py` 71ad5b77, `calls_staff.py` b22bc390, `/root/finance/reception_home.py` 61817adc, each whole.

**Where it stands (read live 18-Dec 06:49, his "has it corrected the issues?").**
- *Corrected by S1426:* the newest on top in every section; June's rows gone; Alisha's grace list without those reached (8 of 9). The family rows could not be seen working: no such pair waits today.
- *Not corrected (F-2265):* today 10 · grace 9 · overdue 52 · lapsed 6, all six due 2 or 3-Dec. **At least 198 patients due 23-Oct to 1-Dec have not come back and stand on no list** (counted on the 18-Dec copy from `dx_visit` and `patient_visit`; a floor, since the advice is known only for visits up to 20-Nov). The page does not say that the list was cut.
- *His rules do not run yet:* a patient reached on 17-Dec, "on medicines", still stands in grace.
- *"Not coming" closes for good:* of 18 rows under "Came / closed", 16 were closed by that button, 2 by a visit.
- *The calling itself:* of 52 overdue, 2 have been called since the due date.

**What to build**
1. The whole list from the server's ledger: no Google Sheet, no limit of 120. A missed evening export is caught up by the next one (03-Nov and 18-Nov have no follow-up log).
2. His rules in ONE place, `followup_list()`: coming = 3 days, then 'said coming, not come' · call later = 2 days · on medicines / treatment complete / already seen = closed · not coming = closed, unless the AI heard otherwise · out of town = the day named, else 7 days · did not pick up = next day, after 3 tries to him.
3. 'Said coming' → came / did not come, by the patient's own visit (mobile and name). A slip today takes him off the list at once.
4. The WhatsApp reminder steps on the same list.
5. Every page that shows these patients reads that one function: his Call Console, the staff's page, the three homes, the command console's line.

**Order:** count first, on the nightly copy: how many the whole list holds, by age (old lapsed ones may be hundreds; propose to him what Shavez gets in a day). Then the mock-up. **Nothing is built before his FINAL.** **The proof this build owes (said to him 06:52):** the new list beside the old one on the same copy, and EVERY patient who stands on one and not on the other accounted for, before the install.

## WORK 2 — THE ATTENDANCE AND SALARY BUILD, LIVE BEFORE THE MONTH END (plan step p18; D1518)

His word 18-Dec 06:54: "add to list the attendance salary build decided earlier this month, which we can do before month end". It is **the salary Month-end flow**, plan FINAL on 02-Dec (S601; F-1947), its screens passed: `https://claude.ai/artifact/SDmhNsALoB5cUoPhjLsF6K`. No new mock-up unless a screen changes. **Its hold is lifted.** Target: live by 28-Dec, so that December is closed and locked on it in the first days of January.

1. **The ledger close and the informed flags as steps inside the register's Month-end flow** (`/register/salary/flow`, `staff_register.py` FLOW_SHELL), before Sheet 2 can be approved; `/ledger/salary` retired, its address opens the flow.
2. **Two taps, no `confirm()`**: the close, the approve buttons, the lock (his browser cannot answer a pop-up).
3. **The lock desk stops on a salary below zero** (`/register/salary`, `salary_lock`): per row "Carry all into next month" (a next-month advance in the ledger) · "Forgive fines" (late / uniform / i-card ticked, reason kept; the ledger's `/salary/waive` moves here; Sheet 2 may need one more approval) · "Forgive an amount" (typed, reason); the rest carried.
4. **The lock total in two:** cash to hand over · shortfalls carried.
5. **The close report in plain words** on the flow.
6. **The ledger's New entry warns** when a month's cuts pass the pay earned (as `advance_view` already reads).

**Files, all the parent's, pins of the 18-Dec bundle:** `/root/staff_register/staff_register.py` ea6f7907 (7,887 lines) · `/root/staff_ledger.py` dcb06b9b (6,161) · `/root/staff_register/salary_policy.py` c3653896 · `advance_view.py` e80a525a. Each read whole before the first touch; they moved since the plan (S995–S1402), so the plan is laid on today's code first.
**Proof it owes:** `salary_policy.compute()` called, never changed: October and November locked figures identical before and after, to the rupee; a locked month stays locked; a walk on a made-up register and ledger with a salary below zero; staff pay never in the chat, never in canon. `/root/wa/staff_ledger.py` 06bf03cb is an old copy: not the live one.

## First chance, small
- **Read from Bhati's login** when he or the owner signs in once: petty month, "Kis din?", "Galat hai" (S1428, not seen live).
- **S1438 from Shavez's login** once: "Theek karein" on a slip. Read live from the owner's login only.
- **F-2268**, on his word: a counter day equal to its neighbour asks once; 'Reception ka jod galat hai' beside 'Farak'.
- Still owed from 727: Shivani after 08:00 (last evening's X-rays), Alisha after 20:00 (closing band), Shavez's round trip. One sign-in each, when convenient.

## Then, on Opus
p7 (the notices' fold, with F-2256), p8, p9 with F-2250, p10, p11, p12, p13. Two clean-up installs a day; nothing he sees changes. Step 0 before each fold. The two works above go first.

## Carried
- **Extra Sunday jobs** for Shavez, Alisha, Shivani and others: LATER, on his word.
- Sandeep / Surendra / Vikky: their homes next, from `STAFF_HOME_CHECKLIST_v3.md`. Darpan and Bhati reviews. The Help centre's outline (PROPOSED).
- Shavez in every stock count: ON HOLD until Sanjeevni's plan V2 is complete (D1460; F-2200).
- F-2185 · F-2152 · physio K5 (Bhati's finger) · GST (first message 07-Jan-2027) · the ₹3,200 flag of 5-Dec · F-1848 · F-2135 · F-2227.
- Shavez's month checklist: ON HOLD on his word (the salary flow no longer is).
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up · 13-Dec every day is a working day · 15-Dec 16:01 one staff home is cleared before the next is built · 16-Dec 08:33 every session says the step, its model and the progress · 16-Dec 20:38 **a phone screen is compact: no wide top part, one row an entry** · a staff home: the checklist v3.

**Standing rules:** as START_HERE 727's + D1497–D1498, D1516–D1518 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
