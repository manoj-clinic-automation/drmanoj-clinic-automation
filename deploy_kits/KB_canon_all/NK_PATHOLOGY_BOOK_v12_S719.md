# NK PATHOLOGY — THE BOOK, v12 (S719, 16-Dec-2026)

*The one place for the lab's digital system: what is live, how it is built, what the data is, the owner's rules, the plan ahead, the papers. **v12 is a rewrite, not a layer:** v11's six "what changed" sections and the S707 system map are folded into §1 and §2 — this is the current picture and the only one. The history of each change is in the History Archive (§S657 – §S719), the kits' READMEs and v11 (canon, superseded). §3 and §4 stand as v11 carried them, with the log codes settled. No patient name, number or ID in this book. The next version is written at the next close that changes it.*

---

## 1 · WHAT IS LIVE — by person

Live since 14-Dec-2026 08:46 (`lab.journey.on` = `lab.collect.on` = 1). Staff pages Hindi with names in English; the owner's and Dr Bhawna's pages English. Every address begins `https://followup.dr-manoj.in`.

| Who | Page | What it does |
|---|---|---|
| **Reception** (shivani · alisha · shavez) | `/finance/lab/r` | Samples: Lab / Centre or DTH (OPD · IPD paid · Ayushman · TPA), Lab No. suggested, the slip's origin, cash + UPI + balance, Urgent; every row the report's status; "आने वाले" = the Estimate's bookings |
| | `/finance/lab/r/reports` · `/r/books` | hand-over by name (a report that still owes is refused to the patient unless the balance is taken or released) · slip books |
| | `/finance/lab/r/estimate` | MKA sets, often together, packages, discount on single tests and MKA sets only, fasting, report time, A5 print, "बुक करें" |
| | `/finance/lab/r/balance` · `/r/home` | Payment received (from · cash · UPI · date paid; a part payment waits for Dr Bhawna) · home bookings allotted |
| | `/finance/lab/statement` | the day statement, A4 (also Dr Bhawna, the owner) |
| **Shavez** also | `/finance/lab/backlog` | balances before 14-Dec: paid · still owed · not to take; open till 21-Dec |
| **The lab** (ranjit · sukhveer; sandeep, surendra, vikky have the login) | `/finance/lab/pending` | the list by due time: छपी नहीं / छपी ✓, OK / Not OK, SRL, given to reception |
| | `/finance/lab/subah` (+ `/subah/discharge`) | the morning list; the discharge stamp |
| | their portal home | the lab card: samples · reported · pending · carried · N to print · M to OK; Sukhveer's DTH off-time box |
| **Collectors and centres** (vikky · ranjit · surendra · shivani · alisha · shavez) | `/finance/lab/c` | samples, reports, their account, Home jobs; taps kept when offline |
| **DTH** (sandeep · surendra) | `/finance/lab/dth` | four kinds, batch send with a carrier, given to the ward |
| **Dr Bhawna** | her portal home | the lab tile: counts, critical values to call, urgent, pending, to sign, Agilus, PS, yesterday's money, alerts, balances |
| | `/finance/lab/desk` (+ `/desk/ps`) · `/report?k=` | differences, optional sign, pre-signed sheets · one report checked |
| | `/finance/lab/alerts` · `/offtime?e=` | her alerts; a DTH off-time result: OK / Change / Retest (Sukhveer reads her answer on `/offtime/do?e=`) |
| | `/finance/lab/payments` | staff's part payments: approve all or one by one |
| **The owner and Dr Bhawna** | `/finance/lab/activity` | **Labmate activity — cards:** today's flagged changes and those still waiting, back 90 days; OK / Check; the evening list; counts by login |
| | `/finance/lab/activity/table` | the same as a table: login first, the codes in full, search, dates, status, OK all shown |
| | `/finance/lab/balances` · `/finance/lab/centre/saran` (+ `/pay`) | what is owed, Let go with a reason · Saran Hospital's month statement and cash received, from September 2026 |
| | `/finance/lab/masters` | rates (the in-use list), packages, report times, outputs for the website and Labmate's engineer |
| **The owner** | `/finance/lab/check` | the day: Labmate, with what reception and the staff added |
| | `/finance/lab/discharge` (+ Excel) · `/finance/lab/fix` | the Ayushman / TPA discharge register · company notes, records |
| | his portal and Command console | the tile "Labmate activity"; one console line only when today's changes wait for an OK |

**Phone alerts** (Web Push; each once): the owner and Dr Bhawna — a flagged Labmate change, the 20:30 evening list · Dr Bhawna — her alerts, an urgent sample · Sukhveer and Ranjit — an urgent sample · a collector — a home collection given to him. Staff alerts 07:00 – 21:59. A phone gets them only after "allow alerts" is tapped on that person's home.

**What makes a Labmate change red** (the one rule, `why_red`): bill, report or receipt deleted · receipt cancelled · password changed — always; booking amount reduced, receipt amount changed — only when the money really goes down against the bill line before; any money cut after the report was printed; money received reduced; a line of Labmate's own log that vanished or changed.

**Speed, read from the owner's login on 16-Dec after S1398 and S1399:** activity cards 0.2 s (4.5 s the evening before) · table 0.2–0.5 · reception 0.1–0.2 (3.5) · Reports 0.1 (2.5) · pending 0.1 (0.9) · desk 0.1 · balances 0.2 · Dr Bhawna's home data 0.5–1.1 (10–17) · lab staff card 0.1 · discharge 0.9.

## 2 · HOW IT IS BUILT — the system map

### 2.1 The road the data takes

Labmate on the lab PC (LABPC, 9.08, `E:\Labmate982\Lab.mdb`, **never written** — A-D264) → the agent `C:\ClinicLabAgent\lab_agent.py` (S655.5) sends signed parts: a DELTA about a minute after Labmate goes still (bills of 2 days, receipts, tests, new log lines) and full copies (about a minute after it goes still, and every 15 min 07:30–21:30 when the bytes changed) → `lab_door.py` (`/finance/api/lab/*`) keeps them in `/root/labdata/incoming` (30 days; a day thinned to its last after 48 h; deltas 6 h) → `lab_reader.py` (at once on a delta; cron every 2 min) → **`/root/labdata/lab.db`** → every page.
The DTH laptop (DESKTOP-LV0QQNU, Labmate 9.5.0, `D:\Labmate_982\lab.mdb`): the same road, `dthpc_` names only, its own heartbeat file, no server jobs, read into **`/root/labdata/dth/lab.db`**, never NK's. Its Drive folder is `NK DTH Link`, on nkpathology@gmail.com only.
Jobs to the lab PC: signed on manojz → Drive `ToLab\jobs` → `FromLab\results`. A read-only job needs no word; one that replaces the agent needs his.
`lab.db` is in the encrypted nightly state bundle (S1199).

### 2.2 The files

All in `/root/finance/` unless said; each mounted by **`lab_door.MOUNTS`, one ordered list** (S1398) — a later module may wrap an earlier one, so the order matters. "Layers" = functions defined again lower in the same file (the house's appended-block pattern).

| File (pin at S719) | Lines | Draws / does | Layers |
|---|---|---|---|
| `lab_door.py` 4d37eb9a | 1,023 | the signed doors (heartbeat, snapshots, jobs); mounts the thirteen below | 2 |
| `lab_discharge.py` 7b1c5a63 | 962 | the discharge register | 0 |
| `lab_staff.py` 3d70754b | 1,152 | Subah, its discharge, Fix; `user()`, `setting()`, `shell()` used by all | 0 |
| `lab_masters_page.py` c56a5a6e | 2,210 | masters | 7 |
| `lab_reception.py` 843257c6 | 417 | the old Aaya / Slips: they lead to the new pages | 0 |
| `lab_journey_web.py` 77575517 | 3,162 | 20 routes: reception, pending, desk, check, balances, payments, statement, modules | **15** |
| `lab_journey.py` 3dc5675d | 2,128 | the engine under every page: bills, items, matches, balances, PS (no route) | **11** |
| `lab_collect.py` 7e360819 | 1,632 | collectors, centres, DTH, home collection; "Labmate leads" | 1 |
| `lab_bhawna.py` b0d604b6 | 829 | her home's data, the report page, the staff card's shape, off-time | 2 |
| `lab_alerts.py` 2b0daa4d | 756 | her alerts, off-time review, their push | 0 |
| `lab_centre.py` 3b25b5d3 | 502 | Saran Hospital | 0 |
| `lab_fast.py` 0102bda6 | 80 | the old-balances day lists kept on disk | 0 |
| `lab_activity.py` a9bffba0 | 1,311 | the Labmate activity watch (rewritten whole at S1398) | 0 |
| `lab_staff_fast.py` 9e28a85a | 206 | the lab staff card from a core kept ready | 0 |
| `lab_html_fix.py` 563f8aac | 72 | the one guard: quotes inside button code escaped on every page. **Kept as the single guard** (S719's decision); the sources (`lab_journey_web._tid`, `lab_collect._give_btn`) are left | 0 |
| `lab_due.py` 0cf3e0fb | 68 | his console line (the parent's `owner_console` reads `read()`) | 0 |
| `lab_staff_push.py` dd2bee0f | 197 | the lab staff's alerts (cron only) | 0 |
| `/root/labdata/`: `lab_reader.py` f62a924a · `lab_k2` · `lab_masters` · `lab_state_export` | 1,176 + | fill lab.db; not in the code bundle (BLIND) | 0 |

**Who re-binds whose function at mount** (inside the finance service): `lab_alerts` → `lab_bhawna.offtime_rows`, `home_data`, `W.modules` · `lab_centre` → `J.centre_of_ref`, `_bal_row`, `hand_over`, `W.modules` · `lab_fast` → `J.bk_day_items` · `lab_staff_fast` → `lab_bhawna.staff_data`. Page wraps at registration: `lab_collect` around reception's pages, pending, desk, check, Subah · `lab_bhawna` around pending, Subah · `lab_centre` around balances · `lab_journey_web` around Aaya, Slips, Subah.

### 2.3 The data doors others read

`GET /finance/lab/api/` **modules** (the list the parent places modules from; a message only when one changes) · **staff_home**, `POST` **offtime** · **bhawna_home**, `POST` **bhawna_called** · **balance_line** · **adhoore** · **reception_card** · **payments** · **activity**. In Python, by the parent: `lab_due.read()`, `lab_staff.staff_logins()`, `lab_collect.collectors()`, `centre_logins()`, `dth_logins()` — never renamed. The address `/finance/lab/activity` is on two of the parent's tiles: tell the parent before it changes.

### 2.4 Tables in lab.db

- **Labmate's, read only to the pages** (written by the reader): bills · bill_tests · bill_changes · receipts · lm_results · lm_report · lm_activity · lm_receipt_user · lm_master (+ meta) · test_master · doctors · companies · admissions_labmate · copies · files_read · lm_schema · oth_shapes · settings.
- **NK's own:** lab_sample · lab_event · lab_match · lab_bal · staff_balance · lab_alert · lab_book · lab_slip_cancel · lab_ps · lab_booking · lab_collect · lab_crit_call · lab_rep_check · lab_offtime_review · lab_centre_pay · lab_answer · lab_discharge · lab_reception · lab_act_mark · marks of what was pushed: lab_push_sent, lab_act_sent, lab_staff_sent.
- **The indexes that matter (S719):** `lm_activity_bill (source, refno, id)` — made by `lab_activity.ensure()` · `test_master_asof` — made by `lab_journey.con()` · `bills_date`.

### 2.5 Scheduled jobs (server crontab) and switches

| Every | Job | Mark |
|---|---|---|
| 2 min | `lab_reader.py run --now` | S1190_LAB_READER |
| 2 min | `lab_journey.py tick` (the matcher) | S1281_LAB_JOURNEY |
| 2 min | `lab_alerts.py push` · `lab_activity.py push` · `lab_staff_push.py push` | S1348 · S1363 · S1376 |
| 2 min, 07–22 | `lab_staff_fast.py build` | S1368_LAB_STAFF_FAST |
| :07 :22 :37 :52 | `lab_k2.py` (admissions) | S1193_LAB_K2 |
| 6 h | `lab_masters.py` | S1201_LAB_MASTERS |
| 01:40 | `lab_state_export.py` | S1199_LAB_STATE |

Off switches, a file in `/root/labdata/_off/`: READER_OFF · K2_OFF · STATE_OFF · JOURNEY_OFF · PUSH_OFF (all lab alerts) · ACTIVITY_PUSH_OFF · STAFF_PUSH_OFF · STAFF_FAST_OFF · HTML_FIX_OFF. Logs: `/root/labdata/reader.log`, `journey_tick.log`, `push.log`, `activity_push.log`, `staff_push.log`, `staff_fast.log`.

### 2.6 Settings (finance settings)

- **Switches:** lab.journey.on · lab.collect.on · lab.staff.on · lab.reception.on.
- **Logins:** lab.reception / desk / staff / collect / centre / dth / masters / offtime / backlog / urgent / activity `.logins` · lab.balance.readers · lab.collect.names. Set at S709: staff = ranjit, sukhveer, sandeep, surendra, vikky · offtime = sukhveer · dth = sandeep, surendra, ranjit, vikky.
- **Rules:** lab.balance.days (60) · lab.balance.block (1) · lab.backlog.cut (14-Dec) / until (21-Dec) · lab.carry.short (3) / days (30) · lab.variable.tat · lab.critical.rules · lab.push.hours (7-22) · lab.activity.staff / names / hours (10-21) · lab.saran.start (2026-09) · lab.journey.lead / since · lab.staff.since / register_per_day / uhid_per_day.

### 2.7 Rules for the next builder (earned S707 – S719)

1. **Ask SQLite how it reads** (`EXPLAIN QUERY PLAN`) before adding a cache. Three slow spots of 15/16-Dec were reads of a whole table: the log by its primary key, the bills by `LIKE 'day%'`, the master by the length of every row.
2. `LIKE 'day%'` never uses an index here: a day is `day_span(day)`; with a date range write `+source=?`.
3. A walk posts to the door **and** compiles every button's code (F-2209). Old against new, byte for byte, over every page is the cheapest proof of a clean-up (`walk_s1398` *same*, `walk_s1399` G1).
4. `live_same.py` in a kit: old and new file on the live lab.db, read only, one fingerprint, before anything is placed.
5. One walk for the activity watch: `walk_s1398.py` (45 checks; it holds walk_s1363, 1387, 1390, 1395). The other lab walks: 1381 · 1377 · 1376 · 1368 · 1351 · 1350 · 1348 · 1345 · 1342 · 1341 · 1336 · 1334 · 1330 · 1329 · 1311 · 1304 · 1291 · 1293 · 1295 · 1297 · 1301 – 1303 · 1312 · 1317 · 1399.
6. Six patches in a day on one file is the signal to stop and rewrite it (F-2221). **Still layered:** `lab_journey_web.py` (15), `lab_journey.py` (11), `lab_masters_page.py` (7) — each read whole before its next change, and folded the same way when one is next opened for work.

## 3 · LABMATE AS IT IS — proven on the live data (S664–S668)

1. **A test code** is group + subgroup + test (`G01S01T29`); a package is a G00 TEST row with `profile.Test1..30` members; `resultvalue1.BookingTestCode` = the package billed. Group / subgroup names: `Group`, `subgroup` tables (S668_LABMATE_MASTERS). The item's own `Charge` is the rate of record; PanelRates' nine categories are unnamed.
2. **The Lab No. restarts at 1 every day**; the 8000-series restarts at 8001 each month; the 7000-series is rare. Labmate's `type` column marks the series (Type1 daily · Type9 8000s · Type8 7000s). **The key is date + series + number.** No gaps, no repeats in 60 days.
3. **The 7000 / 8000 series = the Ayushman sugar-testing bulk entries** (his word 07:14): Labmate-only, no screen entry, anomalies read from the copies. Ordinary Ayushman admissions sit in the daily series with an IPD number (84 % carry one).
4. **Company ≠ origin:** collection-centre patients are "1 NKP" with the centre doctor as referrer; the booking-slip number (his ranges) is the origin.
5. **DTH "balance" is never money due** (Rs 35.6 lakh "open" all-time; Rs 730 collected in 60 days). Payment check = 1 NKP only. Receipts in Labmate are day totals, not per patient; the bill's own receipt / balance columns are the per-patient money.
6. **Ref. No (`Oth_refno`)** carries the IPD number for Ayushman / IPD cash / TPA in a dozen spellings (IPD-, IPD NO, IPDN …), and for **DTH OPD the DTH receipt number** (R-, RNO — unique per visit, 4 digits). 5 IPD numbers in 60 days sat under two companies (cash → scheme mid-stay). Stays are short (median 5 days).
7. **Req. No** = the booking-slip box (typed since 08-Dec). **The clinic ID** rides in the name, in brackets or bare at the end (463 patients).
8. **The activity log (`Lab_moniter`)** holds ~4.5 months (today from 28-Jul); its own 15 codes, read off Labmate's Action details panel on 15-Dec: bill A add · M modified · D deleted · BR booking amount reduce; report SR saved · MR modified · DR deleted · P print · DP duplicate print; receipt RA add · RM modified · CR change receipt amount · RC canceled · RD deleted; CP change password. A print or report line's test field holds results, not the booked tests. "Money changed after entry" is normal (A then M); the signal is an **edit after the first print** (79 in 60 days). Reporting = printing (0 min apart).
9. **Logins:** AAR = the shared staff login (98 %); BHA = Dr Bhawna; MGR = the owner. All 13 bill deletions in the log are under BHA; MGR was used on 3 days (10-Aug, 17-Sep, 29-Oct). Own logins per staff: not now.
10. **Promised time** is the entry day on 699 of 710 bills — meaningless; "late" is ours to define. Cancellation and the urgent flag are never used; wrong entries are edited or deleted.
11. **In use:** 232 of 987 tests in the last year (108 used 20+ times); 15 of 90 profiles (CBC 1,692 · LFT 203 · KFT 79 · Lipid 75 · HB-TLC-DLC-ESR 25 · HB-TLC-DLC 24). Duplicates: LFT ×3, KFT ×3, WIDAL ×2, GBP ×2. Saved report texts live in `TestComment` (GBP 9, QBC 4, cultures 5–6 each).
12. **The day:** ~12 bills; peaks 12:00–15:00 and 19:00–21:00; Saturday double; a camp day = 74 bulk entries.
13. **Two Labmate machines (S672).** The DTH laptop's Labmate is a separate database: since Oct-2026 the **Ayushman sugar bulk** — Oct 954 · Nov 1,392 · Dec 666 (to 12-Dec), ~41 a day (busiest 141), Sundays too; 99.6 % DTH Ayushman, 8000-series (Type9), one test (random blood sugar); entered and printed within a minute. **The 8000-series restarts monthly on BOTH machines** (Dec: laptop 8001–8141, lab PC 8001–8076) — **every key carries the machine**: machine + date + series + Lab No. (D1395). The server's reader keys bills `source + refno` (`labpc` / `dthpc`).
14. **Since the study (10–12 Dec, lab PC):** the staff type the slip into Req. No (1 NKP 67 %, rising); DTH Ref. No filled 100 % (receipt no. for OPD, IPD no. for indoor, 4 digits); two DTH indoor bills carried a Req. No in no slip book (a wrong entry by his ruling); Labmate's urgent flag used once; clinic ID 48 %; in Dec the 8000-series had 3 bills under 1 NKP and 2 numbers twice.
15. **Anomalies on the laptop (60 days):** 10 bulk bills under a wrong company (blank 6, "DR ROMI" typed as company 3, COLLECTION CENTRE 1); 14 with a balance (Rs 1,407); 178 same-name pairs a day; 22 unreported + 27 never printed (older than 2 days).

## 4 · THE RULES OF RECORD — the owner's rulings (S666 §1–§8, S668)

- **Who:** reception = Shivani, Alisha, Shavez · lab = Ranjit, Sukhveer · pathologist desk = Dr Bhawna · entry from outside = DTH lab staff, collection-centre staff · the snapshot = the owner.
- **13-Dec rulings (A-D287):** **Req. No is for the booking slip only.** DTH: the slip is used only for OPD — **Ref. No = the DTH receipt number, Req. No = the slip**; DTH indoor (TPA · Ayushman · IPD cash): **Ref. No = the IPD number, Req. No empty** (a Req. No there is a wrong entry). No reception or staff login is opened until the flow is built on the full picture; **until the DTH module is live, reception carries the DTH entries** (16:54).
- **13-Dec evening rulings (A-D289, on mock-up v6 — the rules the build follows; D1397, D1398):** **reception's minimal entry comes first** — the Lab No. it gives (the same number the lab types into Labmate), the booking slip (the screen confirms the origin from the range) or the DTH kind's number (OPD: slip + receipt no., the receipt optional; IPD paid · Ayushman · TPA: IPD no. only, the slip box greyed), payment where there is one (cash + UPI + balance as three amounts; never for DTH), Urgent; the lab enters Labmate with the same Lab No.; **the server matches by machine + date + Lab No.** (slip / IPD / receipt as the second check) and fills name, tests, amount. Labmate's Req. No empty → reception's slip accepted provisionally, to confirm; a receipt no. missing → the slip or the IPD no. settles it provisionally; a slip that differs → amber to Dr Bhawna and **reception may correct its own entry** (logged); a Req. No on a DTH indoor bill → red to the owner. **The per-sample timeline is kept** (received → Labmate → printed → lab OK → lab handed → reception received → handed over to whom → balance how). **Hand-over by name** (DTH → Sandeep, Surendra; Mehta / Bhatia → Vikki, Ranjit; Anju → Alisha, Shivani; a dropdown for others), compulsory on a balance report; **a centre's balance sits on that staff's account** until paid at reception; a lab-counter balance is cash / UPI / not taken with the patient. **The lab's list runs on due time** — report times are a rough guide to the minimum internal time, the report goes out whole so the longest test decides, Urgent = half, a time is promised only to his same-visit patients, a split report is rare (ask Dr Bhawna first); "छपी नहीं" red, "छपी ✓" green, OK / Not OK only then. **Every reception row shows the report's status.** Names in English on every screen; the owner's and Dr Bhawna's pages English; no explanatory lines on staff screens. **Discount only on individual tests and the MKA sets** (RAM · A 1 · PP3 · A1 plus · VBHP), never on an NK package. **Home collection** needs mobile + address, is listed to reception, Dr Bhawna and the owner, allotted to a collector who taps seen / collected (offline-safe) and sees only his jobs. **Reports on WhatsApp** only for home-collection patients and only with no balance (balance → a polite message; Send anyway for the owner and Dr Bhawna, logged); centre reports never. PS: Approve ticks in place; the Issue alert at 20 sheets. The old mock-up pages are deleted when superseded.
- **Keys:** DTH OPD = booking slip (7700–7799) in Req. No + the DTH receipt number · DTH IPD cash / Ayushman / TPA = the IPD number, no slip per sample · lab counter = slip 8200–8299 · centres = their books (Bhatia 7500 · Mehta 7900 · Anju 8000 · Renuka 8300). Admission books TPA 6601–6700 / Ayushman 7800–7899 are admission slips, taken at discharge against Labmate's tests for that IPD.
- **Money:** DTH has no money fields anywhere; reception confirms receipt, gives the Lab No., checks payment where there is one (NKP). Never a DTH balance flagged.
- **The DTH flow (06:48, 07:14, 07:29):** one tap "DTH" → **TPA · Ayushman · IPD cash · OPD**; indoor kinds take the IPD number; OPD takes the receipt number + the booking slip; the day's Lab No. joins. **No camp button** — bulk entries stay in Labmate. Reception gets the DTH slips; what DTH did not enter, reception enters; a **check button** verifies the number (checked, colour, correct in place). Labmate's entry is the third record; mismatches flagged against the physical records; **IPD numbers run in sequence** — out-of-sequence flagged. **"Seen before"**: an IPD number already known shows its samples and kind for a one-tap confirm.
- **DTH lab staff's app:** the same four taps at DTH, the sample logged before it travels; the DTH laptop may be used; they track DTH reports there.
- **Monitoring:** a curated **live** monitor of BHA / MGR rows and the relevant AAR actions (edits after print, deletions, receipt changes, 50 %+ discounts, late hours), on a **2-minute push** from the lab PC (decided S668; the 15-minute copy stays as fallback); past data only for misuse analysis. Differences go to his list, never to staff as blame.
- **Standing:** Labmate never written · no patient data in the cloud workspace or the repository · nothing live rebuilt without his OK · paper registers stay until a month matches · one install for reception + lab, live when he decides · receipt numbers required on DTH paying bills from 01-Nov-2026 only · Screen 4 = ₹2,950 · DTH pays the walk-in card · active-test window 24 months · results into patient history by the clinic ID, later.

## 5 · THE MOCK-UPS — latest versions only

| Screen | State |
|---|---|
| The journey v6 (13-Dec, "all seems sorted out now") `https://claude.ai/artifact/46e4jNkwzZgwp2d2vVcKPW` | built, live, but the WhatsApp reports and reminders boards (kits 10 · 11) |
| The lab staff homes (14-Dec, canvas `M2RCeCApPEmLUaUe96GUxZ` rev 10) | built, live |
| Dr Bhawna's alerts and off-time (15-Dec, canvas `CgpvQQ6Zwk4vbozw6ua4vq`) | built, live |
| Saran Hospital (15-Dec, canvas `L52jRA3pChfrw53VVwxyMY`) | built, live |
| Labmate activity watch v5 (15-Dec, canvas `RGJRxtPVq6sSz6s6Pqz45r`) | built, live |
| The staff app v3.1 · the discharge register v1 · the masters page v2 | built, live |
| His day page (K6) `https://claude.ai/artifact/F8QX3MEXtcGJkHV7og8tUu` | not built |
| Dr Bhawna's "Report texts" (GBP) | to be drawn (S668_INUSE_TESTS §5) |

## 6 · THE PLAN AHEAD

1. **The Labmate support list** — one ready-to-send Doc for him: corrections of rates, packages and tests; the duplicates to merge; the log codes' full forms confirmed.
2. **The DTH laptop's feed** confirmed over some days (41 sugar bills came on 14-Dec).
3. **Dr Bhawna's report texts** (D1435) — mock-up first.
4. **Kits 10 · 11** — reports on WhatsApp from Labmate's PDF export (the parent's `/root/wa/`, a PLANNED line; the agent job on his word) · the reminder store.
5. **When one is next opened:** fold `lab_journey_web.py`, `lab_journey.py`, `lab_masters_page.py` (§2.7).
6. **Watch:** the first real urgent and home-collection alerts (`staff_push.log`); which staff phones have joined.

**Needed from him, when it comes:** where Labmate writes its PDF export on the lab PC, and his word for that agent job (kit 10).

## 7 · OPEN WITH THE OWNER (deferred by him)

Overhead percentages · the recurring ₹550 TPA line · UHID on DTH's statement · the discount-flag limit · the consumables register · the names of PanelRates C1–C9 · own Labmate logins per staff (not now) · who at DTH gets a login, and whether the PDF report reaches the DTH app (later kit).

## 8 · THE PAPERS — where the detail is

| Paper | Holds |
|---|---|
| `S691_NK_JOURNEY_BUILD_PLAN_v1.md` | **the plan of record for the build** — the journey as settled, eleven kits in order, what the server holds, what he must give |
| `S666_LAB_FLOW_RULES.md` | every ruling, §1–§8 (the rules of record) |
| `S672_LABMATE_NEW_DATA_10-12DEC.md` | the road checked (79/79), 10–12 Dec patterns, his rulings of 13-Dec |
| `S672_DTH_LAPTOP_LABMATE.md` | the DTH laptop's Labmate: where, what (the sugar bulk), the anomalies, the machine in the key |
| `S668_LABMATE_STUDY.md` | the 60-day study: 16 findings, the lab in numbers |
| `S668_DTH_FLOW_ANALYSIS.md` | the six points, the logins, the 7000/8000 series, the DTH flows, the not-possible list, the 2-minute push |
| `S668_LABMATE_MASTERS.md` | the group → subgroup → test hierarchy, the 90 profiles |
| `S668_INUSE_TESTS.md` | the 232 tests and 15 profiles in use with codes and rates; the masters-page change; the GBP plan |
| `S664_LABMATE_DATA_FINDINGS.md` | what Labmate holds (results, print times, the log, the shared login) |
| `S664_RECEPTION_BOOKING_PLAN.md` | the booking slip and reception plan |
| `S658_NK_BUILD_PLAN_FINAL.md` v1.2 | K1–K9, the rules every kit follows, his rulings of 08-Dec |
| `S365_NK_LAB_DATA_PLAN_v2.md` | the original data plan (Releases A/B/C, the checks) |
| Runbook §2N · the History Archive §S657–S719 · the Fault Register from §7.400 | the live state, the closes, the faults |
| `S707_NK_SYSTEM_MAP.md` | superseded by §2 of this book |
| Jobs: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S668\study\` | the read-only job templates and their July-copy logs |

*NK_PATHOLOGY_BOOK v12 · S719 · 16-Dec-2026 · the NK Pathology chat. §2's routes, tables, settings, switches and re-binds were read from the placed files by a script, not from memory.*
