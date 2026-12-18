# START HERE — SESSION 736 — written at the S735 close (the parent, Opus 5.5, full EOS), 18-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 736 is RESERVED for the parent (session_next 737; 734 NK Pathology, open at this close).* **Model: OPUS 5.5.**

**Counters at this close:** D1532 · F-2303 · A-D292 · kit: read it at the take (S1472 or later) · session 737.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S736`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. Done 9 of 20; p18 (the salary flow) is the next step of the plan.
3. Work from `$HOME/s736` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** Touch nothing in `/tmp` you did not make. No kit is tested inside the repository (F-2247, F-2269).
4. A number is READ from the document just fetched, printed, then written (F-2255).
5. **Pins (F-2267):** the bundle first, THEN the Register's DECLARED-PENDING rows and the board's `installed_` lines, then the newest kit that carries the file. **S733's nine files and S735's ten are pending to the 19-Dec bundle** (`check_screens.py` is in both: 8edb56e1 is the newer): read them against it first.
6. **Python:** the server is **3.9.25** (F-2291). Rehearse on 3.9; the tracker's files with their own venv (3.11).
7. `GET /finance/api/whoami` first: the built-in browser was left signed in as the owner.
8. **Hand every install both ways (D1525):** `publish S####` in Termius; or the PC: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then in the server window `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`. The server fetches by itself only at :07 and :37.
9. **A page that will be looked at is drawn from made-up patients** (the real table shapes and price list, no patient), never from the database copy (F-2299).

## WORK 1 — SMALL, FIRST
**1 · The clinic mailbox script (F-2300; his word 18-Dec 16:05 "add script in fresh session").** One function, `_fileLate()`, in `VPS_Lab_Files.gs` of the Apps Script project *UPIReconciliation* (the clinic account), through the built-in browser. The file, the hashes and the steps: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S735\GAS_NEXT\READ_ME.md` (before 7b178cb5, after c0d40fa9). The live file must be the 'before' bytes first. Then one run, the PDFs seen on those patients' record pages, the file and its sum into `deploy_kits/GAS_CURRENT`.
**2 · The 19-Dec bundle:** the pending files; `/root/portal/call_rules.db` and `/root/wa/call_facts.db` in the encrypted state bundle (S1460); the morning card and Report baaki read once from his login.
**3 · The slip desk as reception sees it:** once reception's login is in the browser, one look at `https://followup.dr-manoj.in/finance/slips/desk`.

## WORK 2 — THE SALARY MONTH-END FLOW (plan step p18; D1518) — ONLY ON HIS WORD "start salary"
His word 18-Dec 06:54: "add to list the attendance salary build decided earlier this month, which we can do before month end". It is **the salary Month-end flow**, plan FINAL on 02-Dec (S601; F-1947), its screens passed: `https://claude.ai/artifact/SDmhNsALoB5cUoPhjLsF6K`. No new mock-up unless a screen changes. **Its hold is lifted.** Target: live by 28-Dec, so that December is closed and locked on it in the first days of January.

1. **The ledger close and the informed flags as steps inside the register's Month-end flow** (`/register/salary/flow`, `staff_register.py` FLOW_SHELL), before Sheet 2 can be approved; `/ledger/salary` retired, its address opens the flow.
2. **Two taps, no `confirm()`**: the close, the approve buttons, the lock (his browser cannot answer a pop-up).
3. **The lock desk stops on a salary below zero** (`/register/salary`, `salary_lock`): per row "Carry all into next month" (a next-month advance in the ledger) · "Forgive fines" (late / uniform / i-card ticked, reason kept; the ledger's `/salary/waive` moves here; Sheet 2 may need one more approval) · "Forgive an amount" (typed, reason); the rest carried.
4. **The lock total in two:** cash to hand over · shortfalls carried.
5. **The close report in plain words** on the flow.
6. **The ledger's New entry warns** when a month's cuts pass the pay earned (as `advance_view` already reads).

**Files, all the parent's, pins of the 18-Dec bundle (read the newest first):** `/root/staff_register/staff_register.py` ea6f7907 (7,887 lines) · `/root/staff_ledger.py` dcb06b9b (6,161) · `/root/staff_register/salary_policy.py` c3653896 · `advance_view.py` e80a525a. Each read whole before the first touch; they moved since the plan (S995–S1402), so the plan is laid on today's code first.
**Proof it owes:** `salary_policy.compute()` called, never changed: October and November locked figures identical before and after, to the rupee; a locked month stays locked; a walk on a made-up register and ledger with a salary below zero; staff pay never in the chat, never in canon. `/root/wa/staff_ledger.py` 06bf03cb is an old copy: not the live one.

## READ FIRST, ONE LOOK EACH (what S733 and S735 could not see)
- **The hand-over end to end:** did Shavez listen, call, and did the result come by itself (`With Shavez` on the Call Console)? Did the pushes reach both phones? Does Listen play on his phone? `https://followup.dr-manoj.in/portal/console/calls`
- The first real petrol alert (scooty) and diesel alert (below 25 %) when they come (S1463).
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

**Standing rules:** as START_HERE 733's + D1523–D1531 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
