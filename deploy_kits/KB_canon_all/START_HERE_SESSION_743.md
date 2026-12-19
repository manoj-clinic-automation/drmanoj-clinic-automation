# START HERE — SESSION 743 — written at the S741 close (the parent, Opus 5.5, full EOS), 19-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 743 is RESERVED for the parent (session_next 744; 742 reserved for Sanjeevni, 740 NK Pathology open at this close).* **Model: OPUS 5.5.**

**Counters at this close:** D1566 · F-2341 · A-D292 · kit: read it at the take · session 744.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S743`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. Done 11 of 20.
3. Work from `$HOME/s743` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** Touch nothing in `/tmp` you did not make. No kit is tested inside the repository (F-2247, F-2269).
4. A number is READ from the document just fetched, printed, then written (F-2255). The counters stand at the top of `_numbers`, not inside `claims`.
5. **Pins (F-2267):** the bundle first, THEN the Register's DECLARED-PENDING rows and the board's `installed_` lines, then the newest kit that carries the file. **Pending to the 20-Dec bundle:** §S741's eleven files, five of §S738's and the crontab, Sanjeevni's seven, NK's. Read them against it first.
6. **Python:** the server is **3.9.25** (F-2291). Rehearse on 3.9: `uv python install 3.9` works in the device shell.
7. `GET /finance/api/whoami` first: the built-in browser was left signed in as the owner.
8. **Hand every install as one line for Termius: `publish S####`** (D1525; the double-click of `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` is the fallback, then the server line of the kit's README).
9. **A page that will be looked at is drawn from made-up patients and staff** (F-2299); staff pay never in the chat, never in canon.
10. **Say what is about to be touched before starting** (his 17:25, 18-Dec). A change of his that comes after a kit is placed is a new small kit: the first may be live already.

## WORK 1 — THE STALL, FROM THE EVENING OF 20-DEC (plan step p12; F-2316)
The recording runs to 21:35 on 20-Dec and watches the whole ten minutes of every mark.
```
https://followup.dr-manoj.in/finance/freshness?marks=1
```
Each mark: `health_max`, `health_slow` (answers over 1 s), `health_min` (the worst of each minute), `locks`, `cpu`.
- **Before** (19-Dec, 08:00 – 15:30, 32 s a mark): over 1 s at 39 of 46 marks, over 3 s at 9, worst 7.0 s.
- **S1490 only** (16:10 – 18:10): over 1 s at 8 of 13, worst 3.05 s (installs about 16:45 and 16:57 among them).
- **With Sanjeevni's S1494** (18:20 – 21:00): over 1 s at 5 of 17, worst 3.0 s at 18:40.
- **The clue to what is left:** `web:portal` used 19 – 22 s of processor in the slow marks 17:40, 18:00, 18:40 and about 2 s in the quick 18:20, 18:30. Not proven: find which portal page or job it is, from the marks of the clinic day.
**Give him the before and after in a few lines. If the clinic day holds, close F-2316 and mark p12 done; what the portal does is its own small item.**

## WORK 2 — THE CLEAN-UP, ON OPUS, TWO INSTALLS A DAY, NOTHING HE SEES CHANGES
p8 (patient record page and Check karein; was due 20-Dec), then p9 with F-2250, p10, p11, p13. Step 0 before each fold: `S720_CLEANUP_BUILD_PLANS`.

## WORK 3 — THE FIRST USES OF WHAT WENT LIVE ON 19-DEC
- **An advance asked by a staff member** (S1497): on Meri attendance, then his console, then the answer on the card. And his first real advance on the new page: the ledger row, and the January or instalment schedule as he chose.
```
https://followup.dr-manoj.in/register/salary/advances
```
- **On 1 January:** the No Punch count on the homes (December's days), one request through Shavez to him; the day reads present on Sheet 1.
- **December's salary, from 1 January, step by step beside him** (S1495): attendance approved, the advances closed, the money sheet, a salary below zero settled, the lock, the final sheets; then the ledger rows the lock wrote. **Then F-1947 is CLOSED.** The New advance page on 1 – 5 January says what of December's pay is not handed over yet.
```
https://followup.dr-manoj.in/register/salary
```
- **How it stands:** `salary_month.py`, `no_punch.py`, `advance_new.py` in `/root/staff_register/`, hooked in at the end of `staff_register.py`; the pages they replace stay underneath (`?old=1` on `/ledger/salary`, `?view=old` on the advances) and are shown when one is at fault. Their walks are in the kits S1495, S1496, S1497: run all three when one of the files moves.

## Small, one look each
- **The first real use of the Scooty aur Bike card** (S1486), from his login: a saved fill, a "nahi bhara", a reading.
- **A notice that arrived after 16:45 on 19-Dec** (S1492): ask nothing; read `owner_notice`'s newest rows in the nightly copy, in the device shell.
- **Darpan's 17-Dec cash** (₹14,560 expected): handed over? His home from the owner's preview `https://followup.dr-manoj.in/finance/mine?as=darpan`.
- **F-2335:** `*.ps1` pinned in `.gitattributes` (the records of one publish carry it). **F-2331:** the drop-ins of /etc/systemd/system into `code_bundle.py`, with the next kit that touches it. **F-2340:** a fixed clock for the ledger's selftest, with the next kit that touches `/root/staff_ledger.py`.
- **The console's words "Order sheet … daily, Darpan"** no longer fit: his order has no fixed days (D1560, Sanjeevni's close).
- **Alisha's login and the order pages** (Sanjeevni asks): the same grants as Shivani's; look once from her login when she signs in.

## Then — DARPAN'S ORDER CARD (D1539) — after Sanjeevni's read door (22-Dec at the earliest)
As `START_HERE_SESSION_738`, WORK 3. Never read an order's state from the `purchase_order` tables.

## First chance, small
- D1525's two lines into the common project text (with the next change of that text).
- **Read from Bhati's login** once (S1428). **S1438 from Shavez's login** once. **F-2268**, on his word. Shivani after 08:00, Alisha after 20:00, Shavez's round trip.
- The hand-over end to end: did Shavez listen, call, and did the result come by itself? `https://followup.dr-manoj.in/portal/console`

## Carried
- The "How are you" WhatsApp message (wording final, the template not submitted) and the WhatsApp reminder lists reading the new call list.
- **Extra Sunday jobs** for Shavez, Alisha, Shivani and others: LATER, on his word.
- Sandeep / Surendra / Vikky: their homes next, from `STAFF_HOME_CHECKLIST_v4.md`. Bhati's review. The Help centre's outline (PROPOSED).
- Shavez in every stock count: ON HOLD until Sanjeevni's plan V2 is complete (D1460; F-2200). Shavez's month checklist: ON HOLD on his word.
- F-2185 · F-2152 · physio K5 (Bhati's finger) · GST (first message 07-Jan-2027) · the ₹3,200 flag of 5-Dec · F-1848 · F-2135 · F-2227.
- Six papers stand only in project knowledge: `S733_CALL_LIST_COUNT`, `S727_CALL_LISTS_FINDINGS`, `CLEANUP_PLAN_AND_PROGRESS`, `S682_CONSOLE_REVIEW`, `S682_ESCALATIONS_PLAN`, `AUDIT_RUN_2026-12-14_slice1`. Do not delete them there before a copy stands in canon.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `D:\dr-manoj-git\_to_delete_S738\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up · 13-Dec every day is a working day · 16-Dec 20:38 a phone screen is compact · 18-Dec "only answer" means nothing is started · 18-Dec no reason picker · 18-Dec the work is done on the page, with big arrows · 19-Dec a copy block is given whole, never in pieces · 19-Dec 20:10 the salary work is done on a laptop.

**Standing rules:** as START_HERE 741's + D1563–D1565 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt() · a cron line is found by its `# S####` mark; a `sleep N; ` stands in front of its command (S1490).
