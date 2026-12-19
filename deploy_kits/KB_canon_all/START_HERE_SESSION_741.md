# START HERE — SESSION 741 — written at the S738 close (the parent, Opus 5.5, full EOS), 19-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 741 is RESERVED for the parent (session_next 742; 718 Sanjeevni and 740 NK Pathology open at this close).* **Model: OPUS 5.5.**

**Counters at this close:** D1555 · F-2332 · A-D292 · kit: read it at the take · session 742.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S741`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. Done 10 of 20.
3. Work from `$HOME/s741` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** Touch nothing in `/tmp` you did not make. No kit is tested inside the repository (F-2247, F-2269).
4. A number is READ from the document just fetched, printed, then written (F-2255).
5. **Pins (F-2267):** the bundle first, THEN the Register's DECLARED-PENDING rows and the board's `installed_` lines, then the newest kit that carries the file. **S738's seven files and the crontab are pending to the 20-Dec bundle:** read them against it first.
6. **Python:** the server is **3.9.25** (F-2291). Rehearse on 3.9: `uv python install 3.9` works in the device shell.
7. `GET /finance/api/whoami` first: the built-in browser was left signed in as the owner.
8. **Hand every install both ways (D1525):** `publish S####` in Termius; or the PC: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then in the server window `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/<KIT>/install_<KIT>.sh`.
9. **A page that will be looked at is drawn from made-up patients and staff** (F-2299); staff pay never in the chat, never in canon.
10. **Say what is about to be touched before starting** (his 17:25, 18-Dec).

## WORK 1 — ATTENDANCE AND SALARY: HIS WORD 17:40, 19-DEC (D1554). IT IS THE START; DO NOT ASK AGAIN
> "Attendance and salary work in next session, along with no punch days of the month on staff attendance card"

### 1A · The salary Month-end flow (plan step p18; D1518; F-1947), target live by 28-Dec
Plan FINAL on 02-Dec (S601), its screens passed: `https://claude.ai/artifact/SDmhNsALoB5cUoPhjLsF6K`. No new mock-up unless a screen changes. The six points:
1. **The ledger close and the informed flags as steps inside the register's Month-end flow** (`/register/salary/flow`, `staff_register.py` FLOW_SHELL), before Sheet 2 can be approved; `/ledger/salary` retired, its address opens the flow.
2. **Two taps, no `confirm()`**: the close, the approve buttons, the lock.
3. **The lock desk stops on a salary below zero** (`/register/salary`, `salary_lock`): per row "Carry all into next month" (a next-month advance in the ledger) · "Forgive fines" (late / uniform / i-card ticked, reason kept; the ledger's `/salary/waive` moves here; Sheet 2 may need one more approval) · "Forgive an amount" (typed, reason); the rest carried.
4. **The lock total in two:** cash to hand over · shortfalls carried.
5. **The close report in plain words** on the flow.
6. **The ledger's New entry warns** when a month's cuts pass the pay earned (as `advance_view` already reads).

**Files, all the parent's, pins of the 19-Dec bundle (read the newest first):** `/root/staff_register/staff_register.py` ea6f7907 · `/root/staff_ledger.py` dcb06b9b · `/root/staff_register/salary_policy.py` c3653896 · `advance_view.py` e80a525a. **Each read whole before the first touch;** they moved since the plan (S995–S1402): lay the plan on today's code first. `/root/wa/staff_ledger.py` 06bf03cb is an old copy, not the live one.
**Proof it owes:** `salary_policy.compute()` called, never changed: October and November locked figures identical before and after, to the rupee; a locked month stays locked; a walk on a made-up register and ledger with a salary below zero.

### 1B · NEW: the month's no-punch days on the staff's attendance card
- **The card:** "Meri attendance", `https://followup.dr-manoj.in/register/me` (`staff_register.py` ME_HTML, the route at about line 4709). Today it shows only today: the punches, or "Aaj aapka punch nahi aaya" and the request. A month page stands beside it already: `/register/me/month` (about line 6826, with the remark door `/me/month/remark`). It draws his own Sheet 1 from `salary_policy.compute()`, and only inside the window his settings allow (`_staff_month_visible`, about line 6763): read both, and say to him in the mock-up whether the no-punch days show all month or inside that window.
- **The rule is there already; use it, do not write a second one:** the function at about line 2790 gives each staff member's rostered no-punch days of a month (off days left out, days already corrected marked, a feed that cannot be read said as such). Its `absent` counts all of them.
- **A mock-up first** (06-Dec, his standing word), Hindi, compact on a phone: the month's days without a punch by date, what became of each (present by request, leave, outstation, waiting, open), and the count on the home's "Meri attendance" line if he wants it there. A day before the joining date, a holiday and today before the shift are not "no punch".
- The owner's login has no card of its own (403): look through a made-up root, and once from a staff login he signs in himself.
- `confirm()` stands on this page's buttons: it works on the staff's phones, not in his browser. Two taps when the page is touched.
- The salary sheet counts the same days: card and sheet must say the same number.

## WORK 2 — SMALL, ONE LOOK EACH
- **The stall, in the evening of 20-Dec** (plan step p12; F-2316): the recording runs to 21:35 and now watches the whole ten minutes of every mark.
```
https://followup.dr-manoj.in/finance/freshness?marks=1
```
Each mark: `health_max`, `health_slow` (answers over 1 s), `health_min` (the worst of each minute), `locks`, `cpu`. Before S1490 (19-Dec, 08:00 – 15:30, 32 s a mark): over 1 s at 39 of 46 marks, over 3 s at 9, worst 7.0 s at 09:00. **Give him the before and after in a few lines, close F-2316, mark p12 done.** Slow answers about 16:45 and 16:57 on 19-Dec were installs.
- **The first real use of the Scooty aur Bike card** (S1486), from his login: a saved fill, a "nahi bhara", a reading.
- **A notice that arrived after 16:45 on 19-Dec** (S1492): ask nothing; read `owner_notice`'s newest rows in the nightly copy, in the device shell.
- **Darpan's 17-Dec cash** (₹14,560 expected): handed over? His home from the owner's preview `https://followup.dr-manoj.in/finance/mine?as=darpan`.
- **F-2331:** the drop-ins of /etc/systemd/system into `code_bundle.py`, with the next kit that touches it.

## WORK 3 — DARPAN'S ORDER CARD (D1539) — after Sanjeevni's read door (22-Dec at the earliest)
As `START_HERE_SESSION_738`, WORK 3. Never read an order's state from the `purchase_order` tables.

## First chance, small
- D1525's two lines into the common project text (with the next change of that text). `*.ps1` in `.gitattributes`: pin by file.
- **Read from Bhati's login** once (S1428). **S1438 from Shavez's login** once. **F-2268**, on his word. Shivani after 08:00, Alisha after 20:00, Shavez's round trip.
- The hand-over end to end: did Shavez listen, call, and did the result come by itself? `https://followup.dr-manoj.in/portal/console`

## Then, on Opus
p8 (patient record page and Check karein; was due 20-Dec), p9 with F-2250, p10, p11, p13. Two clean-up installs a day; nothing he sees changes. Step 0 before each fold. The salary work goes first.

## Carried
- The "How are you" WhatsApp message (wording final, the template not submitted) and the WhatsApp reminder lists reading the new call list.
- **Extra Sunday jobs** for Shavez, Alisha, Shivani and others: LATER, on his word.
- Sandeep / Surendra / Vikky: their homes next, from `STAFF_HOME_CHECKLIST_v4.md`. Bhati's review. The Help centre's outline (PROPOSED).
- Shavez in every stock count: ON HOLD until Sanjeevni's plan V2 is complete (D1460; F-2200). Shavez's month checklist: ON HOLD on his word.
- F-2185 · F-2152 · physio K5 (Bhati's finger) · GST (first message 07-Jan-2027) · the ₹3,200 flag of 5-Dec · F-1848 · F-2135 · F-2227.
- **The lab's money rule** (reception's entry stands over Labmate's; one source for each fact) is NK PATHOLOGY's, by his paste of 19-Dec.
- Six papers stand only in project knowledge: `S733_CALL_LIST_COUNT`, `S727_CALL_LISTS_FINDINGS`, `CLEANUP_PLAN_AND_PROGRESS`, `S682_CONSOLE_REVIEW`, `S682_ESCALATIONS_PLAN`, `AUDIT_RUN_2026-12-14_slice1`. Do not delete them there before a copy stands in canon.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `D:\dr-manoj-git\_to_delete_S738\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up · 13-Dec every day is a working day · 16-Dec 20:38 a phone screen is compact · 18-Dec "only answer" means nothing is started · 18-Dec no reason picker · 18-Dec the work is done on the page, with big arrows · 19-Dec a copy block is given whole, never in pieces.

**Standing rules:** as START_HERE 738's + D1552–D1554 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt() · a cron line is found by its `# S####` mark; a `sleep N; ` stands in front of its command (S1490).
