# S668 — His six points of 10-Dec 06:48, analysed against Labmate (NK Pathology)

*Owner: the NK Pathology chat. Status: ANALYSIS for mock-up v6 — nothing built. Basis: `S668_LABMATE_STUDY.md` (job 06:26) and a second read-only job on the lab PC, `20261210T065116_j_logins_S668.py` (06:52–06:53 IST, agent S655.3, 75 s, exit 0; Drive `FromLab\results\…out.txt`). Counts only; login ids as they appear in Labmate's own log; no password, patient name or number read or printed.*

## 1 · "DTH OPD R- is the DTH receipt number" — recorded

Recorded in `S666_LAB_FLOW_RULES.md` §8. The data agrees with a receipt number: in 60 days, 57 DTH OPD entries carried an R number, **57 distinct, none reused, all 4 digits** — one per visit, as a receipt is. (IPD numbers, by contrast, repeat across a stay: 4 digits on 159 of 165, two numbers typed into one box on 5.)

## 2 · The IPD / R number (my point 4) — what is possible, what is not

**Possible, from Labmate alone (the server's reader, part 3 — a build for later, not now):**
1. Read the digits out of every spelling seen — IPD-1234, IPD NO 1234, IPDN 1234, R-1234, RNO 1234, R.1234 — and keep the raw text beside the clean number and its kind (IPD / R).
2. Where two numbers were typed into one box (5 cases in 60 days), keep both and flag the entry for a human look.
3. Flag a mismatch between prefix and kind: an R number on an indoor entry, an IPD prefix on an OPD entry.
4. Flag a missing number the next morning where one is expected (the morning list, already live) — and **stop asking for one on camp entries** (see §4: the camp is why "half of Ayushman has no number").
5. Gather an admission across days **and across companies** by the IPD number (5 cases in 60 days changed company mid-stay).
6. Show, at the discharge step, every test Labmate holds for that IPD number.
7. Once the reception and DTH apps carry the number (his points 5 and 6): **compare** the app's number with Labmate's and list the differences — the only way a wrong-but-plausible number is ever caught.

**Not possible (from our side):**
1. Verifying that an IPD or receipt number is a real DTH number — DTH's hospital system is not connected; the DTH staff's own entry (point 6) is the check.
2. Filling a number Labmate never had, for the past: 16 % of indoor entries outside the camp (regular Ayushman 16 %, IPD cash 14 %, TPA 23 %) carry none — only the staff or DTH's records can supply them; the morning list asks, nothing else can.
3. Catching a digit typo that still looks valid, from Labmate alone (see possible 7).
4. Recovering the 2 entries whose box holds no digit at all.
5. Anything in real time: the lab PC copy is every 15 minutes while the bytes change; the apps' own entries are instant, Labmate's side lags up to 15 minutes.
6. Knowing *who* typed a number: Labmate records the login (AAR for 98 %), not the person (§3).

## 3 · The logins — AAR (staff), BHA (Dr Bhawna), MGR (his) — what the log can show

Labmate's activity log today holds rows from **28-Jul-2026** (11,675 rows). The log is not for ever — the server must keep its own copy as rows arrive (reader part 3), or the history is lost.

| Login | Rows | Bills | Active days | Hours | What stands out |
|---|---|---|---|---|---|
| AAR | 11,209 | 2,121 | 135 | 11:00–21:00, peaks 13:00 and 20:00 | all the ordinary work; **no deletion** (D) ever; receipt deletions (DR) 2 |
| BHA | 449 | 114 | **15 days** (Aug–Nov) | 12:00–21:00 | **every bill deletion in the log — 13 of 13 — is under BHA**; plus 18 receipt actions, 14 reprints, 1 RD. Big days: 01-Sep (97 rows), 09-Oct (103), 05-Oct (71), 19-Nov (52), 30-Nov (33) |
| MGR | 17 | 7 | **3 days** — 10-Aug, 17-Sep (12 rows), 29-Oct | 16:00–19:00 | **3 of the 5 receipt deletions (DR) in the log are under MGR**; 7 edits |

- 67 bills were touched by two logins: AAR/BHA 60, AAR/MGR 7 — the pattern is *staff make the bill under AAR, the privileged action (delete, receipt delete, late edit) happens under BHA or MGR*. Whether that is Dr Bhawna and him at the keyboard, or staff using their logins for the rights, the log cannot say — **only they can, day by day**. That is exactly the page: every BHA and MGR row, by day, with the action and the bill, for the two of them to confirm or disown.
- Result entry is separate from this log: BHA has 4,672 result lines (every month, 12:00–21:00, ~200–380 a month), MGR 603 (last in Jul). So her login is in daily use on the results side and on **only 15 days** on the billing side — a good baseline: a BHA billing row on a day she was not at the lab is the flag.
- Labmate's login table has 6 logins with a `security` level and a `reportmodificationdays` setting per login; the values are scrambled in the file and are not read. The Labmate engineer can say which rights each level carries (why deletions need BHA/MGR).

**The owner page, when built (his and Dr Bhawna's logins, English):** (a) every BHA / MGR row by day — action, time, bill, money before/after; (b) under AAR, the *relevant* rows: edits after the first print (79 in 60 days), deletions and receipt deletions, receipt cancellations, discounts of 50 % or more (62) and 100 % (18), rows after 21:00 (about 90 log rows in 60 days) or before 10:00, reprints (DP, once the engineer confirms); (c) per login per day counts, so a quiet login going busy shows. Differences go to his list, never to staff as blame (the plan's rule).

**Not possible:** telling two staff apart under AAR; knowing a login time (only actions are logged); seeing what was changed in a result after it was printed (the result table keeps the last value, not the history); anything before 28-Jul.

## 4 · "70000 issue" — explained

The S666 rules say "Ayushman entries carry their own Lab No. series from 7001", because on 09-Dec five Ayushman entries were numbered 7001–7005. The whole database says otherwise:

- **The 7000-series has been used 14 times in three years**: 3 entries in Oct-2023, 3 NKP entries on 01-Apr-2026, 2 on 03-Sep-2026 (NKP + blank), 1 Ayushman on 06-Oct-2026, and the 5 Ayushman on 09-Dec. It is a stray series, not a rule.
- **Ayushman's regular numbering is the daily 1, 2, 3 …** — in the last 60 days Ayushman entries sat in the daily series on 49 of 50 days (113 entries), and 84 % of those carry an IPD number.
- **The 8000-series is the camp.** Before October it was used every month for 100–200 Ayushman entries (restarting at 8001 each month); since October it appears on 4 days only — 23-Oct (1), 01-Dec (1), **05-Dec (74 entries — the camp)**, and 1 in Dec besides. **Of the 76 camp-series entries, 1 has an IPD number**: camp patients are not admitted, so there is no IPD number to type. This is the whole of "half of Ayushman has no number".
- Labmate marks the series itself: Type1 = daily, Type9 = 8000s, Type8 = 7000s.

**What the screens need from him (one answer, what he can see):** is Ayushman numbered in the daily series (as the staff do) with the 8000s kept for camp days — or is a separate Ayushman series wanted (then 7001+ or 8001+, restarting daily or monthly)? The screens can read any of these; the staff need one rule. My recommendation, from the data: **daily series for Ayushman like everything else; the 8000-series for camps only; the 7000-series retired.** The §2 rule line is corrected once he says.

## 5 · The reception app's DTH flow (his design) — analysed

**The design:** one tap "DTH" → four buttons TPA · Ayushman · IPD cash · OPD → indoor kinds take the IPD number; OPD takes the R number (DTH receipt) and the booking-slip number; the day's Lab No. is the joiner in every kind.

**Fit with the data — good:**
- The four buttons are exactly Labmate's four DTH companies (DTH CASHLESS = TPA, DTH AYUSHMAN, DTH IPD, DTH OPD), so every app entry can be matched to its Labmate bill and the kind cross-checked.
- The joiner is right: **date + series + Lab No.** is the only key that is unique (Lab No. restarts at 1 daily; IPD numbers repeat across a stay; R numbers are unique but exist only for OPD).
- Volumes are small: DTH is ~6 entries a day in all (Ayushman median 2, IPD 1, OPD 1, TPA 1) — a tap-and-type flow is enough; no keyboard-heavy screen.
- Money: no payment step on any DTH button (the rule) — the data confirms Rs 730 collected against DTH in 60 days.
- The IPD number is known at the sample: 84 % of regular Ayushman, 86 % of IPD cash, 77 % of TPA entries already carry it in Labmate; the app makes it mandatory, so the morning list shrinks to the genuinely unknown.

**What the data adds — five things the flow must take:**
1. **A fifth button, "Ayushman camp"** (or a "camp day" switch on Ayushman): no IPD number, one referrer, one scheme, 74 samples in a day — batch entry (next number, same kind, one tap each). Without it the staff will type 74 "no IPD" entries or stop using the app on camp days.
2. **The series on the Lab No. field**: daily by default; camp entries show the 8000-series. (Pending his word in §4.)
3. **"Seen before":** when an IPD number is typed, show "sample 3 of this admission, first on 05-12, kind IPD cash" — catches a wrong number and shows a company change mid-stay (5 cases in 60 days) for a one-tap confirm.
4. **The OPD slip number** goes to the DTH OPD book range 7700–7799 — the app checks the range on entry (a lab-counter slip 82xx on a DTH OPD button is a mistake caught at once).
5. **Two numbers in one box** never happens in the app (one field per number) — the comparison with Labmate then shows where the staff typed both into Labmate.

**Decisions for him, visible ones:** the camp button (yes/no); the Ayushman series (§4); whether the reception app is used for DTH samples at all when the DTH staff log them first (§6) — i.e. does reception *receive* (one tap: "arrived", Lab No. given) rather than *enter*?

## 6 · The DTH lab staff's app (his design) — analysed

**The design:** the same four DTH buttons; IPD number (indoor) or R number + booking-slip (OPD); the sample is logged in the system at DTH, before it travels; the DTH laptop can be used; DTH staff track DTH reports there.

**What it gives:**
- **A chain of custody.** DTH logs the sample at draw; NK reception marks it received and gives the Lab No.; Labmate's print time marks it reported. Three stamps per sample, and two control lists for his snapshot: *logged at DTH, not received at NK within N hours* and *received at NK with no DTH entry* (the number arrived without the app).
- **The number typed once, by the people who have it.** DTH staff hold the IPD slip and the receipt; typing it at DTH is where the error rate is lowest. NK's reception then matches rather than types.
- **The discharge step gets its paper link early:** the admission-slip number (TPA 6601–6700, Ayushman 7800–7899) can be typed at DTH at the first sample of a stay, not only at discharge.
- **Report tracking at DTH:** per IPD / R number, "sample received 11:20 · reported 12:05 · reprinted —", from Labmate's print time (15-minute lag). The PDF itself can follow later — Labmate prints to PDF (Bullzip) on the lab PC; the agent can carry the file to the server, and the DTH app can open it — a separate kit, patient data server-side only.

**Fit with the data:** DTH entries are made 11:00–17:00 almost entirely, 6 a day, 76 on a camp day — the same camp button is needed at DTH, more than at NK. Indoor stays are short (median 5 days) — the "seen before" line is the same.

**Not possible:** knowing the report was physically handed over at DTH unless a DTH staff member taps it (no field in Labmate; the same as at NK); verifying the number against DTH's system; the DTH laptop offline — entries kept on the device and sent when the wifi returns (the rule), but Labmate's side still lags until the lab PC copies.

**Decisions for him, visible ones:** who at DTH gets a login (names), and whether the DTH laptop is their only device or phones too; whether DTH staff may see **all** DTH reports or only their kind; whether the PDF reaches the DTH app (later kit).

## 7 · What is NOT possible — the one list he asked for

1. Verifying an IPD or receipt number against DTH's own system (not connected).
2. Filling a number Labmate never had, for past entries.
3. Telling two staff apart under the shared AAR login.
4. Knowing whether a BHA / MGR row was Dr Bhawna or him — only they can say, per day.
5. A login's sign-in time (actions only are logged).
6. The history of a result value after printing (only the last value is kept).
7. Activity before 28-Jul-2026 (the log has rolled).
8. Knowing a report was handed over, at NK or at DTH, without a tap.
9. Real-time Labmate data (15-minute copy).
10. The meaning of the log codes DP / SR / MR / BR / RM / DR / RC with certainty, until the Labmate engineer confirms (DP = reprint is the strong reading).

## 8 · Still to read (next read-only jobs, no build)

The profile-name table (G02, G03, G06, G08 …) · the receipt mode codes · the `security` level per login from the engineer · the log codes · the Bullzip PDF folder on the lab PC (for §6's PDF).

*Written at S668, 10-Dec-2026 ~07:1x IST. Jobs: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S668\study\j_study_S668.py` (dc9f0830) and `j_logins_S668.py` (7a3ffd87, the live-signed copy). Nothing built; mock-up v6 waits on §4 and §5's decisions.*

## 9 · His replies of 07:29, and the way for "quicker than 15 minutes"

His replies are recorded in `S666_LAB_FLOW_RULES.md` §8. Two of them change the design:

**Reception's verify step (reply 1).** Every DTH entry at reception shows the number typed at DTH (if any) beside the number on the slip; one tap "checked" turns the line green; a correction is typed in place and both values are kept. The server then holds three readings of each number — DTH app, reception, Labmate — and lists any two that differ, against the physical slip. Because IPD numbers are issued in sequence, the server keeps the running range per day (last 60 days: 4-digit numbers, 159 of 165) and flags a number far outside it, or one already used by a different admission — a wrong digit is caught the same day without anyone looking for it.

**Quicker than 15 minutes (reply 9) — the decision.** Today the lab PC agent hashes `Lab.mdb` every 15 minutes (07:30–21:30) and sends the whole 12 MB zip when the bytes changed. The way: the agent checks the file every 2 minutes (a size-and-time look, costing nothing); when it changed, it copies the file locally and reads only the three small tables — bills (7,500 rows), the activity log (11,700), receipts — in a few seconds, and pushes just the rows new or changed since the last push as a small signed message to the server (the same door the heartbeat uses). The results table (126,000 lines, ~60 s to read) stays on the 15-minute full copy, which also remains the fallback and the nightly's source. Effect: a bill, an edit, a deletion or a receipt reaches the server and the monitor within ~2–3 minutes of the keystroke; nothing on the lab PC changes for the staff; Labmate is never opened or locked (the local copy is read, as the jobs do). This is a lab-PC agent kit plus a server door — built in a later session on his word, never from this one.

**Not needed now, by his word:** own logins per staff member (3); activity history before the server's own copy begins (7).
