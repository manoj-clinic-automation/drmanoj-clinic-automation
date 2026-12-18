# START HERE — SESSION 738 — written at the S736 close (the parent, Opus 5.5, full EOS), 18-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 738 is RESERVED for the parent (session_next 739; 718 Sanjeevni and 737 NK Pathology open at this close).* **Model: OPUS 5.5.**

**Counters at this close:** D1541 · F-2317 · A-D292 · kit: read it at the take (S1480 or later) · session 739.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S738`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. Done 9 of 20. **p12 (the short stall) is set to 19-Dec, on his word.**
3. Work from `$HOME/s738` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** Touch nothing in `/tmp` you did not make. No kit is tested inside the repository (F-2247, F-2269).
4. A number is READ from the document just fetched, printed, then written (F-2255).
5. **Pins (F-2267):** the bundle first, THEN the Register's DECLARED-PENDING rows and the board's `installed_` lines, then the newest kit that carries the file. **S733's, S735's and S736's files are pending to the 19-Dec bundle:** read them against it first.
6. **Python:** the server is **3.9.25** (F-2291). Rehearse on 3.9: `uv python install 3.9` works in the device shell.
7. `GET /finance/api/whoami` first: the built-in browser was left signed in as the owner.
8. **Hand every install both ways (D1525):** `publish S####` in Termius; or the PC: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then in the server window `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`.
9. **A page that will be looked at is drawn from made-up patients** (F-2299).
10. **Say what is about to be touched before starting** (his 17:25, 18-Dec).

## WORK 1 — THE JOBS' START TIMES (F-2316; D1540; plan step p12): HIS WORD 20:55 — "After the morning recording, and then do the planning."
**(a) Read the recording, not before 13:00 on 19-Dec** (it runs till 21:35, 32 seconds at every ten-minute mark). From his login:
```
https://followup.dr-manoj.in/finance/freshness?marks=1
```
Each mark: `cpu_pct`, `running_max` (programs waiting for 2 processors), `health_max`, `cpu` (program, seconds), `locks` (who held finance.db's write lock, the longest stretch). The evening's: 41 – 57 waiting; `order_rules.py` 3.8 s of lock at 20:30 and 20:50, `xray_match.py` up to 2.3, `marg_ingest.py` 1.0; processor: `order_flow_due.py` 5 – 8 s, `report_warm_s1266.py` 5, `owner_console.py` 8.6 (20:40), `stock_record.py` 3.1, `portal_console.py` 2.6.
**(b) Then the plan, put to him in a few plain lines; nothing is built before his word.** The shape he was told: each job as often as now, its own start (a few seconds or a minute apart), those that depend on one another kept in order; one change to the crontab, with undo.
- The crontab of the 18-Dec bundle: 11 lines on `*/10`, 17 on `*/5`, 8 on `*/2`, 14 on `*/30`. Read the newest first.
- **Order to keep:** `spine_evidence` → `spine_build` (one line already) and what reads the spine after it; the Docterz pickup before what reads its days; `patient_sync_on_arrival.sh` leaves HH:20 to the hourly sync; `morning_push`, `register_push`, `order_rules` act on an exact minute (05:30, 09:00, 17:00 …): those lines keep their minute, only the second may move.
- `job_pulse.py` reads the schedule from the crontab: a `sleep N;` in front of a job keeps its line readable, a changed minute moves its expected gap.
- Lines that are Sanjeevni's, NK's or the Scan App's: a PLANNED line on the board first.
- Cheaper too: a job that finds nothing new should stop at once (Sanjeevni's two; `xray_match.refresh` and `owner_console` are ours).
**(c) Measured the same way after** (three pages every 3 s through the mark): 19:30 41.6 s · 20:10 14.1 · 20:40 4.0 · 20:50 3.6.

## WORK 2 — SMALL
- **The 19-Dec bundle:** the pending files; `/root/portal/call_rules.db` and `/root/wa/call_facts.db` in the encrypted state bundle (S1460).
- **Darpan's first real day on his home** (S1476): did he save the cash, a count, an alert? `darpan_kal_audit` and his home from the owner's preview `https://followup.dr-manoj.in/finance/mine?as=darpan`. If he finds something hard, it goes into one kit.
- **The slip desk as reception sees it,** once reception's login is in the browser.

## WORK 3 — DARPAN'S ORDER CARD (D1539) — after Sanjeevni's read door (their kit 6 first, 22-Dec at the earliest)
The design stands on the canvas (DarpanMorning, the Order line). What the door gives, the POST doors and the look reasons: the board, `messages/parent_S736_sanj_darpan_order` (`answer_2` stands over `answer`). Never read an order's state from the `purchase_order` tables. Until then his Order line opens `/finance/darpan/kal#order`.

## WORK 4 — THE SALARY MONTH-END FLOW (plan step p18; D1518) — ONLY ON HIS WORD "start salary"
**It is the salary Month-end flow**, plan FINAL on 02-Dec (S601; F-1947), its screens passed: `https://claude.ai/artifact/SDmhNsALoB5cUoPhjLsF6K`. Target: live by 28-Dec. The six points, the files and the proof it owes: `START_HERE_SESSION_736`, WORK 2 (it stands word for word). Pins, read the newest first: `/root/staff_register/staff_register.py` ea6f7907 · `/root/staff_ledger.py` dcb06b9b · `salary_policy.py` c3653896 · `advance_view.py` e80a525a.

## READ FIRST, ONE LOOK EACH
- **The hand-over end to end:** did Shavez listen, call, and did the result come by itself? `https://followup.dr-manoj.in/portal/console` (736's address for it was wrong).
- The first real petrol alert (scooty) and diesel alert (below 25 %) (S1463).

## First chance, small
- D1525's two lines into the common project text (with the next change of that text; not alone).
- `*.ps1` in `.gitattributes`: pin by file.
- **Read from Bhati's login** when he or the owner signs in once (S1428). **S1438 from Shavez's login** once.
- **F-2268**, on his word. Still owed from 727: Shivani after 08:00, Alisha after 20:00, Shavez's round trip.

## Then, on Opus
p7 (the notices' fold, with F-2256; its day was 19-Dec), p8, p9 with F-2250, p10, p11, p13. Two clean-up installs a day; nothing he sees changes. Step 0 before each fold.

## Carried
- The "How are you" WhatsApp message (his "final" of 08:16 covers its wording; the template is not submitted) and the WhatsApp reminder lists reading the new call list.
- **Extra Sunday jobs** for Shavez, Alisha, Shivani and others: LATER, on his word.
- Sandeep / Surendra / Vikky: their homes next, from `STAFF_HOME_CHECKLIST_v4.md`. Bhati's review. The Help centre's outline (PROPOSED).
- Shavez in every stock count: ON HOLD until Sanjeevni's plan V2 is complete (D1460; F-2200).
- F-2185 · F-2152 · physio K5 (Bhati's finger) · GST (first message 07-Jan-2027) · the ₹3,200 flag of 5-Dec · F-1848 · F-2135 · F-2227.
- Shavez's month checklist: ON HOLD on his word.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up · 13-Dec every day is a working day · 16-Dec 20:38 a phone screen is compact · 18-Dec "only answer" means nothing is started; a build begins on his word · 18-Dec no reason picker · 18-Dec the work is done on the page, with big arrows.

**Standing rules:** as START_HERE 736's + D1538–D1540 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
