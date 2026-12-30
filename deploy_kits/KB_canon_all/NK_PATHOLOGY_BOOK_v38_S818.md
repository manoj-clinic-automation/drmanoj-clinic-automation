# NK PATHOLOGY — THE BOOK, v38 (S818, 30-Dec-2026)

*The one place for the lab's digital system: what is live, how it is built, what the data is, the owner's rules, the plan ahead, the papers. **It is a current picture, not a layer (D1472):** each close rewrites the lines that changed; v38 carries the volumes page as he reviewed it, the cost list, the bottles page, the marks, the slip joins and the report notes (S1721 – S1724, S1727, 29-Dec); v37 carried the test-volume page (S1714, S1716, 29-Dec) and 'DTH payments' on Shavez's home (S1718); v36 carried the IPD series watch (S1710, S1711, 29-Dec) and the lab mobile's WhatsApp found not sending since 25-Dec evening, on hold (S1704, S1706 tried; F-2518); v35 carried the slip photo of an 'on its way' Save kept and the next NK counter slip filled (S1683, S1685, 26-Dec); v34 carried a missed entry's own button and the Lab No. from Labmate (S1666, S1679, 26-Dec); v33 carried the DTH later-urine flow (S1643, 26-Dec); v32 carried 'patients not entered', the report open to Shavez, a no-range far value checked, no Lab No. for a centre's slip before NK, and the DTH later-urine plan (26-Dec); v31 carried the missed reception entry, the morning report 'Yesterday's working' (for the phone, Send to staff), sugar's critical limit 300 and a new slip book by pick (25-Dec); v30 carried the report check: Labmate's notes and the order of our packages (Report fixes), Booking No for a code on old reports, the TEST patient run (24-Dec, night); v29 carried Labmate sanitised step by step (its codes as tables of lab.db, the same test twice found by the server, the steps for support), the Screens' KFT and the paid sample (24-Dec); v28 carried the repeat-test list, the DTH staff's own home and the slip photo at every DTH entry, kept until DTH has paid (23-Dec); v27 carried the lab mobile: its messages, its calls, its nightly copy (22-Dec, night); v26 carried the DTH backlog page, settled from the records and done from the hospital's slips (22-Dec); v25 carried the monthly accounts, collection charges, tick all and DTH payments (20/21-Dec); v24 carried the last tidy-up, the one sum beside the old, the discharge words and the monthly accounting's design (20-Dec, evening); v23 carried the clean-up of 20-Dec (the review, four tidy-ups: nothing on a screen changed); v22 carried the ten kits of 19-Dec (the patient's card, slip photos, payments and discounts, Correct in Labmate, the typed values, Dr Bhawna's home, the statement) and the alerts settled for her iPhone, not built. The history of each change is in the History Archive (§S657 – §S798) and the kits' READMEs. §3 and §4 stand as v11 carried them, with the log codes settled. No patient name, number or ID in this book. The next version is written at the next close that changes it.*

---

## 1 · WHAT IS LIVE — by person

Live since 14-Dec-2026 08:46 (`lab.journey.on` = `lab.collect.on` = 1). Staff pages Hindi with names in English; the owner's and Dr Bhawna's pages English. **One look on all of them since S1408** (D1483): compact cards — the name, then "Lab No. 8 · 14 Dec, 4:49 pm" once, then the tests and the doctor; a one-line top bar; a red line while the lab PC is silent. Every address begins `https://followup.dr-manoj.in`. **The grouping (D1510; Dr Bhawna's built at S732, the others to come):** A samples and reports · B readings, critical values and PS · C cash, UPI and balances · D bill changes in Labmate · E test prices and booking · F centre collection · G home collection · H DTH samples · I DTH entries and discharge; who may open each page today, and who has a button: `S731_MODULES_LIST.md`.

| Who | Page | What it does |
|---|---|---|
| **Reception** (shivani · alisha · shavez) | `/finance/lab/r` | Samples: Lab / Centre or DTH (OPD · IPD paid · Ayushman · TPA), Lab No. suggested, the slip's origin, cash + UPI + balance, Urgent; every row the report's status and doctor; "आने वाले" = the Estimate's bookings |
| | `/finance/lab/r/reports` · `/r/books` | **reception's stock:** two counts (at reception · not yet there), today's, then ONE list of the older ones, each "at reception" or where it is and till when; any old report found by day + Lab No. Hand-over by name, the patients and centres apart from DTH / Ayushman (Sandeep, Surendra first) (a report that still owes is refused to the patient unless the balance is taken or released) · slip books · **paid, balance or DTH on every card (S1461); reception and Shavez only, never the lab's page** |
| | `/finance/lab/test` | **the test search** (S1427, S1464; the lab, the collectors and the centres have it too): every test of the test master, the sample, the report day; no outside lab's name |
| | `/finance/lab/r/estimate` | the search first, then MKA sets, often together, packages; discount on single tests and MKA sets only; fasting and report time as confirmed, else "ask the lab"; **home collection** with its locality and charge; A5 print, "बुक करें" |
| | `/finance/lab/r/balance` · `/r/home` | Payment received (from · cash · UPI · date paid; a part payment waits for Dr Bhawna) · home bookings allotted |
| | `/finance/lab/r/pay` (S1484, S1491) | **Receive payment for any patient,** a full discount in Labmate too: cash, UPI, paid by, paid on; her own payment of the day can be changed. "Not entered" where only Labmate has the money, with the entry form filled |
| | "Add slip" / "Slip ✓" on every card and in the entry form (S1482) | a photo of the booking slip, opened in place; deleted after its days |
| | `/finance/lab/statement` | the day statement, A4: cash and UPI patient by patient, those Labmate does not have yet too, balances and staff deposits received that day, CHECK where reception and Labmate differ (also Dr Bhawna, the owner) |
| **Shavez** also | `/finance/lab/backlog` | balances before 14-Dec: paid · still owed · not to take; open till 21-Dec |
| **Shavez** (and whom he gives it on Who has what) | `/finance/lab/dthpay` (S1521, S1522) | **DTH payments:** a statement of Ayushman or TPA and its month, its scan, the IPD and amount of each line (name or UHID the backup), the old unpaid cases once; Dr Bhawna sees it |
| **Dr Manoj** | `/finance/lab/month` (S1517 – S1521) | **the monthly accounts:** my revenue, the year, the month's work, patients, collection charges (tick all), DTH receivable, settings — his login only |
| **Ranjit and the lab staff** (Hindi); **Dr Manoj, Dr Bhawna** (English) | `/finance/lab/register` (S1531 – S1547) | **the DTH backlog:** 74 cases to do from the hospital's slips (one card each), settled ones by search; a case he or Dr Bhawna saved, only they change; the figure reaches the receivable, DTH payments and the discharge register |
| **The staff's tools, modules by login** (S1452 – S1470; the button comes on the person's home by itself, `/finance/lab/api/tools.js`) | `/finance/lab/tools/rates` · `/r/estimate` · `/tools/why` · `/tools/send` · `/tools/enquiry` · `/tools/labmate` | the A4 rate list (staff's copy with the vial, patients' without) · the Estimate · Why NK · **WhatsApp to one patient who asked**, opened on the marked lab phone, the staff press Send · **Enquiry**: test, package, locality, "is the report ready", what is owed, never a reading · **the list for Labmate's support (S1470 – S1478): "Replace X (code) with Y (code)", the tests inside its packages, rates; its Excel file and message; a line goes by itself when Labmate is put right** |
| | `/finance/lab/tools` | **who has what:** the owner's page, one tap gives or takes. On 18-Dec: Shivani, Alisha, Shavez all but the Labmate list (nobody) |
| **The lab** (ranjit · sukhveer; sandeep, surendra, vikky have the login) | `/finance/lab/pending` | critical values on top · late · bills with no test in Labmate · in the lab · long tests (where it is, till when) · outside / a part still to come · ready or printed from Agilus's portal · printed: OK / Not OK · given to reception. Older days' samples stay until printed |
| | top of the same page: **Correct in Labmate** (S1485) | where Labmate differs from reception in payment, discount, slip, IPD, receipt number: left from earlier days first; a line goes by itself once corrected; "Labmate is right" sends it back. The only place the lab sees amounts. A reminder from 8 pm while any is open |
| | `/finance/lab/subah` (+ `/subah/discharge`) | the morning list (never the 7000 / 8000 sugar series; an open IPD of the same name offered; old open IPDs two a day); the discharge stamp |
| | their portal home | the lab card: critical values · samples · reported · pending · carried · N to print · M to OK; Sukhveer's DTH off-time box |
| **Collectors and centres** (vikky · ranjit · surendra · shivani · alisha · shavez) | `/finance/lab/c` | samples, reports, their account, Home jobs; taps kept when offline |
| **DTH** (sandeep · surendra) | `/finance/lab/dth` | four kinds, batch send with a carrier, given to the ward |
| **Dr Bhawna, since 18-Dec 08:59** (D1521; one screen since S1489) | her portal home `/finance/mine` | the day's figures in one line; pending, at reception, for you; six tiles (Labmate monitor, Prices and booking, DTH and discharge, Bhati petty book with its balance, Sanjeevni cash, Scan a paper); who is in, with the time; PS of both labs in one line, amber when low, not entered or a spoilt one waits; Sukhveer · Reception · WhatsApp at the foot. The switch `/root/labdata/_on/BHAWNA_PAGES` |
| | `/finance/lab/b` · `/b/patient` · `/b/you` · `/b/pending` · `/b/reception` · `/b/ps` | **samples and reports:** every sample of the day by stage; **one patient's card (S1483):** where the report is, PS Yes / No, one money line (the amount, Discount, Paid, Balance), results out of range first, typed values as numbers (S1487), "No value in Labmate" (S1488), only booked tests "still to come", the slip, call buttons, "What happened" closed; what waits for her; earlier days' pending; at reception; PSNK, PSDTH |
| | `/b/money` · `/b/balances` · `/b/saran` | cash, UPI and balances: the day statement's own sum, patient by patient; **Balances (S1491):** Discount pending and Patients owe, each with the slip and two taps, **Mark discount** (the amount changeable, Undo) and **Take balance**; the discounts of 1 to 18 Dec in a fold; part payments. An approved discount is on its day's statement at once (S1498) |
| | `/b/changes` · `/b/check` | bill changes (Check this / OK, 90 days) · the day check: reception's entries against Labmate's bills |
| | `/b/prices` · `/b/slips` | find a test or package, estimate, A5 print, booking (it lands in reception's coming patients) · the slip books. "Not confirmed yet" where the sample was never confirmed |
| | `/b/dth` · `/b/dth/patient` · `/b/discharge` (+ Excel) · `/b/corrections` | the entries still to fill (the staff's own count), the discharge with its stamp number, the month's register, corrections |
| **The owner and Dr Bhawna** | `/finance/lab/tests` (also `/rates`, `/packages`; their old pages `?old=1`) | **the test master (S1445):** every test (rate, cost, sample, report time, lab) beside every package (tests, total count, MRP = the rates' total, his price, profit) |
| | `/finance/lab/tests/costs` · `/finance/lab/tests/expenses` | **every test's price and cost, those without a cost on top; the bills' and the staff's figure beside each, for him to accept (S1722 – S1724, D1757)** · each package's cost and profit, now or with the EM200 · the months' expenses: electricity a third of the ICICI bill, waste 900, AMC, breakdowns, the DTH lab apart; what a patient carries |
| | `/finance/lab/volumes` (S1714, S1716, S1721; him and Dr Bhawna) | **test volumes and reagent cost** (D1748, D1749; **FINAL, 29-Dec**): this month · the year · one test · by source · EM200 check; a month picker from Apr-2026; Now / EM200; Excel; closed months frozen, "Read this month again" on a closed one |
| | `/finance/lab/payments/fix` | **Correct a payment (S1478, S1480):** one card a bill, 14 days: bill, paid, still due; each balance payment with Take out / Put back; the rest with Write off / Undo; the same amount twice for a bill stands first. What is taken out is counted nowhere. The way to it stands on Payments, Cash and UPI, Balances |
| | `/finance/lab/slip/photos` · `/finance/lab/calls` | the slips kept now; on / off and 3, 5 or 7 days (him) · the numbers behind the call buttons and the lab's WhatsApp (him) |
| | `/finance/lab/repeat` | **Repeat tests due (S1558):** HbA1c, TSH, vitamin D, B12 — due now, within 30 days, late; booked again since leaves the list; a list only, nothing sent (him and the desk) |
| **The lab mobile** (since 22-Dec 23:32) | `/finance/lab/messages` · `/messages/lines` · `/messages/calls` (him; Dr Bhawna reads the first two) · `/finance/lab/r/msgs` (reception, Hindi) | **S1554:** reception's Samples form asks for the patient's mobile, a clinic ID, or "not given"; *sample received* and *report ready* go by themselves, each once, 8:30 am to 8:30 pm, one line and one package by the test; his own patients' short result to him; printed reports nobody has said are here: one button. **S1556:** its calls written out and read, a complaint told to him; its macros copied every night. Stop: untick *Messages on* **⚠ ON HOLD since 29-Dec (F-2518, D1740):** since 25-Dec evening WhatsApp Business on the lab mobile takes no press; the macro still reports 'sent' — nothing goes. v3 (S1706) on the phone. Next at his word: regular WhatsApp, else SMS. |
| **The DTH lab staff** (Sandeep, Surendra) | `/finance/mine` · `/finance/lab/dth` | **S1566, D1627:** DTH only — the DTH entry, the lab desk, Aaj ka kaam, Meri attendance; no Scan Purchase, Forms or old console; Subah ki list held. **S1567, S1569, D1628:** स्लिप की फोटो above Save (both papers in one photo); a DTH patient's photo kept until DTH has paid |
| | `/finance/lab/tests/names` | **the names on the cards (S1472):** our own list, the full name, the name on a card, a tick; one list for every page, theirs too; shows at once; a test booked that is not on our list comes first |
| | `/finance/lab/tools/home` · `/tools/ask` · `/tools/sent` | the home collection's limit, charge, free packages, localities, and the lines of Why NK that are true · a collection outside the area, the first answer stands · what went on WhatsApp, and the address, hours and map line patients get |
| | `/finance/lab/tools/notes` · `/finance/lab/tools/bottles` | **the 17 report notes** as Notepad files, a zip and a sheet for Dr Bhawna; a draft opens to the staff only after her OK (S1727, D1759) · **बोतल के टेस्ट**: how many tests a box gives, no price on it (S1724). Both start with Ranjit and Sukhveer |
| | a patient's page, "Wrong test booked?" | a test booked in Labmate under another's name, set right on our pages (S1469); the bill stays |
| *Dr Bhawna's old pages, behind the switch:* | | |
| **Dr Bhawna** | her portal home | the lab tile: counts, critical values to approve, the sugar tests (today and yesterday, lab and DTH), urgent, pending, to sign, Agilus, PS, yesterday's money, alerts, balances |
| | `/finance/lab/desk` (+ `/desk/ps`) · `/report?k=` | **her own reports to write (FNAC, PAP, biopsy: expected day, "Report ready")** · not printed yet · outside, or a part still to come · printed, still in the lab · at reception · to sign (optional) · differences · the sugar tests; PS · one report checked |
| | `/finance/lab/alerts` · `/offtime?e=` | **critical values (Approve)** · late · test not entered · to know · cleared by itself today; a DTH off-time result: OK / Change / Retest (Sukhveer reads her answer on `/offtime/do?e=`) |
| | `/finance/lab/payments` | staff's part payments: approve all or one by one |
| **The owner and Dr Bhawna** | `/finance/lab/activity` | **Labmate activity — cards:** today's flagged changes and those still waiting, back 90 days; OK / Check; the evening list; counts by login |
| | `/finance/lab/activity/table` | the same as a table: login first, the codes in full, search, dates, status, OK all shown |
| | `/finance/lab/balances` · `/finance/lab/centre/saran` (+ `/pay`) | what is owed, Write off with a reason · Saran Hospital's month statement and cash received, from September 2026 |
| | `/finance/lab/rates` | **the short rates page** (S1429; the tile "Lab rates" on his portal): what is left, a button for each known price, one box to correct any rate |
| | `/finance/lab/packages` (+ `?v=more`) | **the short packages page** (S1431): where his list and the website differ, two buttons; the others and his own sets one tap each, a group at once; Change; one box finds any of them again |
| | `/finance/lab/masters` | the full page behind both: rates (the in-use list), packages (a new one is added here), report times, outputs for the website and Labmate's engineer |
| **The owner** | `/finance/lab/me` (tile "NK Pathology") | **his own page (S1458):** what is critical, the five modules with today's figures, the staff's tools, what each of the staff sees |
| | `/finance/lab/check` | the day: Labmate, with what reception and the staff added |
| | `/finance/lab/discharge` (+ Excel) · `/finance/lab/fix` | the Ayushman / TPA discharge register · company notes, records |
| | his portal and Command console | the tile "Labmate activity"; one console line only when today's changes wait for an OK |

**Critical values** (D1484): one list (`lab_critical`) read by her home, her alerts, the staff's homes and pages, and the phones. A value goes ONLY when Labmate saved the report again with the value out of the critical range AND it was printed after that save, or when Dr Bhawna (or the owner) approved it. Another critical value on the same test opens it again. Judged on the normal range printed beside the value, then on the unit. The sugar series is not checked (D1486). A count in CSF or another fluid is named for what it is and never called low or high: the limits are the blood's (S1423; her word on limits of their own is asked).

**Phone alerts** (Web Push; each once): Dr Bhawna, Ranjit and Sukhveer — a new critical value, at any hour · the owner — the lab PC silent more than 20 minutes in lab hours · the owner and Dr Bhawna — a flagged Labmate change, the 20:30 evening list · Dr Bhawna — her alerts, an urgent sample · Sukhveer and Ranjit — an urgent sample · a collector — a home collection given to him. Staff alerts 07:00 – 21:59. A phone gets them only after "allow alerts" is tapped on that person's home.

**What makes a Labmate change red** (the one rule, `why_red`): bill, report or receipt deleted · receipt cancelled · password changed — always; booking amount reduced, receipt amount changed — only when the money really goes down against the bill line before; any money cut after the report was printed; money received reduced; a line of Labmate's own log that vanished or changed.

**Speed, read from the owner's login on 16-Dec after S1398 and S1399:** activity cards 0.2 s (4.5 s the evening before) · table 0.2–0.5 · reception 0.1–0.2 (3.5) · Reports 0.1 (2.5) · pending 0.1 (0.9) · desk 0.1 · balances 0.2 · Dr Bhawna's home data 0.5–1.1 (10–17) · lab staff card 0.1 · discharge 0.9.

**Where a report is** (D1495, D1496; `J.place_of` reads it from the taps in `lab_event`, in their order; `W._place` says it):

| Place | How it gets there | Next |
|---|---|---|
| in our lab | booked in Labmate | printed → "take it from the lab" |
| with Dr Bhawna | a test matching `lab.doctor.reports` (FNAC, PAP, biopsy / histopathology), reported outside Labmate | "Report ready" (`made`) |
| at Agilus | the lab's "where · by when" (`srl_sent` with the lab and the day) | printed from its portal in our lab (`made`) |
| at MDC, Charak or another lab | the same | the paper comes to reception: "report came" (`out_back`) — no button on the lab's page |
| at reception | the lab's hand-over (`lab_handed`) or reception's own tap | "given", by name |
| given, a part still to come | "given" with one test left (`part_left`) | back on the list till it comes |

A place is a person's tap, never Agilus's or Labmate's word. "At reception" or "still being made" said after a "given" stands above it. **A bill's tests** come from its result lines; where there is none (a needle test, a PAP, a biopsy never given a result) from Labmate's own activity log (S1433); a blank test list in that log with the same charge = the same tests (S1440). Needle tests are written FNAC. **A test with no result in Labmate stays on the list by itself** when the rest is given (S1425): an empty result line = not done; the words "Patient report" = a long result is there. What is sent out is marked by test and lab, two labs at once if need be. Which lab a test goes to and its usual day come from `lab_finder`; a person's tap ("in our lab") stands above it (F-2271).

**Alerts close by themselves** (S1408): printed, handed over, sent to Agilus, the test entered, the balance closed — at the next 2-minute tick. "Not to take" by the owner or Dr Bhawna is final (D1485).

## 2 · HOW IT IS BUILT — the system map

### 2.1 The road the data takes

Labmate on the lab PC (LABPC, 9.08, `E:\Labmate982\Lab.mdb`, **never written** — A-D264) → the agent `C:\ClinicLabAgent\lab_agent.py` (S655.5) sends signed parts: a DELTA some 20 seconds after Labmate goes still (built in ~4 s by `lab_delta.py` dcb10b80 since S1420: it reads only the pages of the file that hold the wanted rows; the DTH laptop still has the 70 s one) (bills touched in 2 days, receipts, their results — **not** the test list, so the reader keeps the units in `lm_units` — and new log lines) and full copies (about a minute after it goes still, and every 15 min 07:30–21:30 when the bytes changed) → `lab_door.py` (`/finance/api/lab/*`) keeps them in `/root/labdata/incoming` (30 days; a day thinned to its last after 48 h; deltas 6 h) → `lab_reader.py` (at once on a delta; cron every 2 min) → **`/root/labdata/lab.db`** → every page.
The DTH laptop (DESKTOP-LV0QQNU, Labmate 9.5.0, `D:\Labmate_982\lab.mdb`): the same road, `dthpc_` names only, its own heartbeat file, no server jobs, read into **`/root/labdata/dth/lab.db`**, never NK's. Its Drive folder is `NK DTH Link`, on nkpathology@gmail.com only.
Jobs to the lab PC: signed on manojz → Drive `ToLab\jobs` → `FromLab\results`. A read-only job needs no word; one that replaces the agent needs his.
`lab.db` is in the encrypted nightly state bundle (S1199).

### 2.2 The files

All in `/root/finance/` unless said; each mounted by **`lab_door.MOUNTS`, one ordered list** (S1398) — a later module may wrap an earlier one, so the order matters. "Layers" = functions defined again lower in the same file (the house's appended-block pattern).

| File (pin at S740, all confirmed by the 20-Dec bundle) | Lines | Draws / does | Layers |
|---|---|---|---|
| `lab_door.py` e5ca4205 | 1,038 | the signed doors (heartbeat, snapshots, jobs); mounts the fifty, in order (S1643 and S1714 after lab_month; S1666, S1679, S1685, S1696, S1710 before lab_html_fix) | 2 |
| **`lab_dthbook.py`** 0e22f67a | 438 | the DTH lab's slip book 2501–2600 for NK's own patients sampled there (S801's S1696) | 0 |
| **`lab_ipdseq.py`** 17f3bdc7 | 287 | an IPD number out of the series: the warning at entry (lab_journey.ipd_warning re-bound), the list on /finance/lab/pending, /r, /me until corrected or said right; table lab_ipdseq_ok; off: `_off/IPDSEQ_OFF` (S1710, S1711, D1739) | 0 |
| **`lab_day_report.py`** 1e441825 | 844 | 'Yesterday's working' (`/finance/lab/check/report`): made at 06:00 for the day before (money, reception, DTH, desk, activity, stock, slips, critical); the phone page; Send to staff (lab_day_send); reception's Hindi box of yesterday's missed entries, reminded 20:00 (D1655, D1656) | 4 |
| `lab_discharge.py` b5f8acd0 | 980 | the discharge register | 0 |
| `lab_staff.py` e750b91a | 1,219 | Subah, its discharge, Fix; `user()`, `setting()`, `shell()` used by all | 0 |
| `lab_masters_page.py` 3952da61 | 2,522 | masters; the short rates and packages pages | 0 (folded S1507) |
| **`lab_finder.py`** ed29961a | 300 | the test search; which lab, the day, the price of a test (read by the journey and the rates) | 0 |
| `lab_reception.py` 843257c6 | 417 | the old Aaya / Slips: they lead to the new pages | 0 |
| `lab_journey_web.py` 3d36bd33 | 3,648 | 20 routes: reception, pending, desk, check, balances, payments, statement, modules | 0 (folded S1506) |
| `lab_journey.py` 3afc44ab | 2,852 | the engine under every page: bills, items, matches, balances, PS (no route) | 0 (folded S1504) |
| **`lab_bhawna_pages.py`** 5b5b3fbf | 1,209 | Dr Bhawna's samples, patient, pending, reception, PS, money, balances; her switch, `may()`, `_open()` | 0 |
| **`lab_bhawna_more.py`** a4d2df90 | 914 | her changes, day check, prices, booking, slips, DTH, discharge, corrections; one save door `/b/do` | 0 |
| **`lab_master.py`** 7cae3b0a | 921 | the test master: `master()`, the page, the save (`ms_save`); mounted before `lab_masters_page` | 0 |
| **`lab_test_list.py`** b37addbd | 542 | its starting list (costs from his 2022 rate list, S1721): tests, samples, panels, the 53 packages (no route); the Screens' KFT without the proteins, KFT alone with them (S1591, D1639) | 1 |
| **`lab_costs.py`** 5e31e50d | 459 | costs and monthly expenses | 0 |
| **`lab_test_costs.py`** d78bb6f7 | 349 | every test's price and cost; the price is `m_rate` through `lab_master.save`, the cost `m_cost`, a pack's tests `m_pack` (his) or `m_bottle` (the staff's), the later counts; the Scan App's `assets.db` read only (S1722 – S1724) | 0 |
| **`lab_bottles.py`** 9863077c | 145 | the staff's bottles page, tool id `bottles` (S1724) | 0 |
| **`lab_tools.py`** f314be43 | 835 | the modules and who has them, the rate list, Why NK, the home rule's page, the homes' script | 0 |
| **`lab_home_rule.py`** ad96170e | 324 | what a home collection costs and where we go (no route) | 0 |
| **`lab_send.py`** 9c312c55 | 514 | the message to one patient, from the lab phone | 0 |
| **`lab_enquiry.py`** d185d8d1 | 324 | the Enquiry; the test search's one box | 0 |
| **`lab_owner.py`** b552f431 | 162 | his own page | 0 |
| **`lab_repeat.py`** d4b84ac2 | 271 | the repeat tests due: HbA1c, TSH, vitamin D, B12 by his rules; reach by the lab mobile's number or the clinic's, last four only (S1558) | 0 |
| **`lab_month.py`** c9a23030 | 1,043 | the monthly accounts (`/finance/lab/month`): my revenue, the year, the month's work, patients, collection charges + tick all + the A4, DTH receivable, settings; his login only | 0 |
| **`lab_volumes.py`** 027e8e6e | 816 | the test-volume page: a parameter = a Labmate result line on a lab-PC bill (no headings, blank lines, comments, fees, imaging; TLC, DLC, platelets under the CBC; a lipid profile once); tables lab_vol_month, lab_vol_note; frozen by cron `# S1714_LAB_TEST_VOLUMES` 02:40 IST; off: `_off/VOLUMES_OFF` (S1714, S1716, S1721, S1722, D1748, D1749) | 1 |
| **`lab_dthpay.py`** aeb3bf4b | 747 | DTH payments (`/finance/lab/dthpay`): statements of a month and kind, their scans, the old unpaid cases, differences; Shavez and he, Dr Bhawna sees | 0 |
| **`lab_one_exam.py`** 901792c3 | 236 | one test, one name: urine's parts, HbA1c, Bil, the suggested names, a wrong test set right (no route; used by all) | 0 |
| **`lab_names.py`** 271b5874 | 299 | the names he edits | 0 |
| **`lab_labmate.py`** da720406 | 741 | the For Labmate page, its message and Excel: rates, packages, new tests and packages (PP3), Read Labmate again (S1574), Step 1 change these packages / Step 2 delete these codes from lm_code_dup (S1587, S1590; a code not in use or set to Booking No is done: S1598, S1601, D1653), both kidney blocks checked (S1591), the notes Dr Bhawna OK'd for support (S1595) | 3 (S1595 – S1601; read whole at S766) |
| **`lab_report_check.py`** 929474eb | 496 | Report fixes (`/finance/lab/tools/labmate/report`): D Labmate's notes on our packages' tests — findings, a wording proposed, Dr Bhawna's OK (lab_note_fix); E the order of the tests against the agreed nine sections (D1652) | 2 |
| **`lab_notes.py`** 56ae4474 | 185 | the report notes to download, one source `lab_note_fix`, tool id `notes` (S1727) | 0 |
| **`lab_test_run.py`** e262978c | 627 | the TEST patient run (`.../report/testrun`): the staff's Hindi sheet per package, made once and kept (lab_test_sheet); the check of the newest TEST bill's lines — A missing / extra, B twice, C wrong row / value / unit / range, E the order made (D1654) | 0 |
| **`lab_ps.py`** c4e66695 | 126 | PSDTH: used = the reports the DTH lab's Labmate printed; wraps `J.ps_state`, the statement's foot and the page `/b/ps` | 0 |
| **`lab_payfix.py`** 0239ab24 | 315 | Correct a payment; refuses the same amount twice; puts "Write off" for "Let go" on the balances pages | 0 |
| **`lab_card.py`** cc16a627 | 579 | the patient's card; which lines are asked is learned from 90 days of printed reports | 0 |
| **`lab_slip.py`** 4a87e7a5 | 787 | the slip's photo: add, open, purge, his page; the collectors' photo at the DTH, centre and home entries (S1567); a DTH patient's kept until DTH has paid (S1569); the photo of an 'on its way' Save kept on that entry, his page naming it (S1683; D1722) | 0 |
| **`lab_pay.py`** a2745831 | 493 | Receive payment; the engine's `receive()`, the one road of a payment | 0 |
| **`lab_disc.py`** 53b937ce | 517 | **one sum for one bill** (`state`): bill, paid, balance, discount, pending; Mark discount, Take balance; the ledger wrapped (`wire`); `on_day` for the statement; the page band in place of pop-ups | 0 |
| **`lab_correct.py`** af3dcfad | 455 | Correct in Labmate; keeps `lab_fix` at each tick; the IPD by the hospital slip (`hipd`, S1545) | 0 |
| **`lab_register.py`** 96216e8b | 1,128 | the DTH backlog (`/finance/lab/register`, S1531 – S1547): every unpaid Ayushman / TPA case; two of the Excel, Labmate and DTH's statements agreeing settle it; the rest from the hospital's slips — every test held, tick, correct, add, save; any case by name or IPD; another patient's test under one IPD never counted; a paid sample (DTH OPD / DTH IPD / NKP) under a scheme patient never the case's (S1572, D1637) | 0 |
| **`lab_typed.py`** e34ef44d | 154 | the patient's value out of a typed letter, one pattern a test (no route); reads the old and the new range wordings of CRP, Vitamin D, HbA1c (S1727): a note reworded in Labmate is read against it | 0 |
| **`lab_call.py`** 41418a1e | 130 | the call and WhatsApp buttons, their numbers | 0 |
| `lab_collect.py` 2f8dff00 | 1,744 | collectors, centres, DTH, home collection; "Labmate leads"; `slip_sample()` joins a waiting photo when its slip number is certain (S1727) | 1 |
| `lab_urine_later.py` c57d80ce | 894 | DTH indoor urine done on a later Lab No.: pending (table lab_urine_wait), the DTH tap, reception's question, the link of the urine line, charged twice, `/finance/lab/urine`, the 5-minute tick (S1643, D1697) | 0 |
| `lab_missed_tap.py` a8f7fee9 | 371 | a missed reception entry's own button: reception's form on its tab filled from Labmate and the collector's entry; yesterday's and today's boxes; the report's Enter buttons (S1666, S1679; D1715) | 0 |
| `lab_labno.py` 14b0f327 | 301 | the Lab No. Labmate already gave: the form's fill (GET /finance/lab/labno), the ask on Save, centre_hold re-bound for a billed centre slip, a button's refusal under it (S1679; D1716) | 0 |
| `lab_slipnext.py` a54d53a5 | 140 | reception's form: the next number of NK's own counter book in the empty slip box, editable; centres and DTH not filled; off by `_off/SLIPNEXT_OFF` (S1685; D1723) | 0 |
| `lab_bhawna.py` dcf9cd77 | 776 | her home's data, the report page, the staff card's shape, off-time | 2 |
| `lab_alerts.py` 6060467d | 851 | her alerts, off-time review, their push, the critical values' and the lab PC's push | 0 |
| **`lab_look.py`** ad4af587 | 270 | the one look: the theme, the rows and boxes, the dates, the lab PC's line (no route; used by all) | 0 |
| **`lab_critical.py`** 59c0cbac | 513 | the one list of critical values: the limits, the scale, the sweep, approve, the pushes (no route) | 0 |
| `lab_centre.py` 3b25b5d3 | 502 | Saran Hospital | 0 |
| `lab_fast.py` 0102bda6 | 80 | the old-balances day lists kept on disk | 0 |
| `lab_activity.py` ca598ead | 1,377 | the Labmate activity watch; one cut of a bill (BR + M) is one card | 0 |
| `lab_staff_fast.py` 0b2fa3b9 | 206 | the lab staff card from a core kept ready | 0 |
| `lab_html_fix.py` 563f8aac | 72 | the one guard: quotes inside button code escaped on every page. **Kept as the single guard** (S719's decision); the sources (`lab_journey_web._tid`, `lab_collect._give_btn`) are left | 0 |
| `lab_due.py` 7b0579f9 | 81 | his console line (the parent's `owner_console` reads `read()`) | 0 |
| `lab_staff_push.py` 9a057ba7 | 269 | the lab staff's alerts (cron only); the lab mobile's (S1554) | 0 |
| **`lab_msg.py`** dd939863 | 823 | the lab mobile's messages: reception's box, the queue, the words, his page, the mobile's doors and its code (S1554, S1556) | 0 |
| **`lab_msg_watch.py`** 7ec02205 | 141 | who gets a message, what nobody has said, the mobile silent; no Flask (S1554) | 0 |
| **`lab_msg_macro.json`** 7223fa70 | 441 | the macro `NK WhatsApp v3`, its key a placeholder: the press on Send by an anchored name pattern, then two taps by place (S1704, S1706) — did not cure F-2518 | 0 |
| **`lab_phone.py`** 45efce7b | 602 | the lab mobile's calls and its set-up's nightly copy, by private copies of the parent's `phone_rec.py` and `phone_copy.py` (S1556) | 0 |
| `/root/labdata/`: `lab_reader.py` 02f0d369 · `lab_k2` · `lab_masters` · `lab_masters_now.py` 1ed53304 (S1574: the newest copy that holds lab.mdb; builds the codes' tables) · `lab_codes.py` 63c97403 (S1587: lm_code, lm_pack, lm_code_use, lm_code_dup, lm_code_meta) · `lab_state_export` 13e98b05 (S1521: every lab_ / staff_ / dthpay_ table in the nightly) | 1,223 + | fill lab.db; not in the code bundle (BLIND) | 0 |

**Who re-binds whose function at mount** (inside the finance service): `lab_ps` → `J.ps_state`, `W.statement_data` · `lab_payfix` → `J.bal_take` · `lab_pay` → `J.payments_on`, `W._twice`, `W.pay_chip`, `W.day_money`, reception's rows · `lab_disc` → `J._bal_row`, `J._bal_bill_rows` (`wire()`, also for the cron jobs), every lab page's pop-ups · `lab_slip` → reception's rows · `lab_tools` → `W.est_model` (kept, S1480) · `lab_alerts` → `lab_bhawna.offtime_rows`, `home_data`, `W.modules` · `lab_centre` → `J.centre_of_ref`, `_bal_row`, `hand_over`, `W.modules` · `lab_fast` → `J.bk_day_items` · `lab_staff_fast` → `lab_bhawna.staff_data`. Page wraps at registration: `lab_collect` around reception's pages, pending, desk, check, Subah · `lab_bhawna` around pending, Subah · `lab_centre` around balances · `lab_journey_web` around Aaya, Slips, Subah.

### 2.3 The data doors others read

`GET /finance/lab/api/` **modules** (the list the parent places modules from; a message only when one changes) · **staff_home**, `POST` **offtime** · **bhawna_home**, `POST` **bhawna_called** (her approval of a critical value). Both homes: `strip_line` on every row, `critical[]` (with `corrected`, the new value not yet printed); hers also `sugar {today, yesterday: {lab, dth}}` · **balance_line** (with `patient_n`, `patient_p`) · **adhoore** · **reception_card** · **payments** · **activity**. In Python, by the parent: `lab_due.read()`, `lab_staff.staff_logins()`, `lab_collect.collectors()`, `centre_logins()`, `dth_logins()` — never renamed. The address `/finance/lab/activity` is on two of the parent's tiles: tell the parent before it changes.

### 2.4 Tables in lab.db

- **Labmate's, read only to the pages** (written by the reader): bills · bill_tests · bill_changes · receipts · lm_results · lm_report · lm_activity · lm_receipt_user · lm_master (+ meta) · lm_code · lm_pack · lm_code_use · lm_code_dup · lm_code_meta (S1587) · lm_units · test_master · doctors · companies · admissions_labmate · copies · files_read · lm_schema · oth_shapes · settings.
- **NK's own:** lab_sample · lab_event · lab_match · lab_bal · staff_balance · lab_alert · lab_book · lab_slip_cancel · lab_ps · lab_booking · lab_collect · lab_critical (+ meta) · lab_crit_call · lab_rep_check · lab_offtime_review · lab_centre_pay · lab_answer · lab_discharge · lab_reception · **lab_slip** (who and when, never the picture) · **lab_fix** · **lab_home_visit · lab_send** (the number wiped after 7 days) · lab_act_mark · marks of what was pushed: lab_push_sent, lab_act_sent, lab_staff_sent. · **lab_month_line** (S1518: the charges' taps) · **dthpay_stmt, dthpay_line, dthpay_file** (the scans), **dthpay_log** (S1521).
- **Kinds in `lab_bal`:** taken · undo, taken_x, letgo_x, part_wait_x (S1480) · disc_ok, disc_ok_x (S1484) · **mark, mark_x** (S1491: cash = the whole discount allowed, reason = this tap). **`lm_letter`:** the typed letters, read from the full copies only.
- **The indexes that matter (S719):** `lm_activity_bill (source, refno, id)` — made by `lab_activity.ensure()` · `test_master_asof` — made by `lab_journey.con()` · `bills_date`.

### 2.5 Scheduled jobs (server crontab) and switches

| Every | Job | Mark |
|---|---|---|
| 2 min | `lab_reader.py run --now` | S1190_LAB_READER |
| 2 min | `lab_journey.py tick` (the matcher) | S1281_LAB_JOURNEY |
| 2 min | `lab_alerts.py push` · `lab_activity.py push` · `lab_staff_push.py push` | S1348 · S1363 · S1376 |
| 3 min, 7 am to 11 pm | `lab_phone.py work` | S1556 |
| 2 min, 07–22 | `lab_staff_fast.py build` | S1368_LAB_STAFF_FAST |
| :07 :22 :37 :52 | `lab_k2.py` (admissions) | S1193_LAB_K2 |
| 2 h | `lab_masters_now.py` (reads Labmate's masters, then `lab_codes.py` builds its tables) | S1201_LAB_MASTERS S1574 |
| 01:40 | `lab_state_export.py` | S1199_LAB_STATE |
| 00:25 | `lab_slip.py purge` | S1482_LAB_SLIP_PURGE |

On switch: `/root/labdata/_on/BHAWNA_PAGES` (Dr Bhawna's new pages). Off switches, a file in `/root/labdata/_off/`: READER_OFF · K2_OFF · STATE_OFF · JOURNEY_OFF · PUSH_OFF (all lab alerts) · ACTIVITY_PUSH_OFF · STAFF_PUSH_OFF · STAFF_FAST_OFF · HTML_FIX_OFF. Logs: `/root/labdata/reader.log`, `journey_tick.log`, `push.log`, `activity_push.log`, `staff_push.log`, `staff_fast.log`.

### 2.6 Settings (finance settings)

- **Switches:** lab.journey.on · lab.collect.on · lab.staff.on · lab.reception.on.
- **S740:** lab.slip.on (1) · lab.slip.days (3, 5, 7) · lab.call.sukhveer / reception / bhawna / whatsapp · **lab.disc.since** (unset = 2026-12-19; `off` = the pages before S1491).
- **Logins:** lab.reception / desk / staff / collect / centre / dth / masters / offtime / backlog / urgent / activity `.logins` · lab.balance.readers · lab.collect.names. Set at S709: staff = ranjit, sukhveer, sandeep, surendra, vikky · offtime = sukhveer · dth = sandeep, surendra, ranjit, vikky.
- **The staff's tools (S1452 – S1470):** `lab.tool.<id>.logins` (rates, estimate, why, send, enquiry, labmate), changed on `/finance/lab/tools` · lab.home.inside / ask / charge / free_above / free_packs · lab.line.* (the lines of Why NK that are true) · lab.send.* (address, hours, map) · lab.labmate.add (x:lbc).
- **Rules:** lab.balance.days (60) · lab.balance.block (1) · lab.backlog.cut (14-Dec) / until (21-Dec) · lab.carry.short (3) / days (30) · lab.variable.tat · lab.out.labs (unset = MDC, Agilus, Charak) · lab.doctor.reports (the tests Dr Bhawna reports outside Labmate) · lab.critical.rules · lab.link.hours (9-20) / silent (20) · lab.staff.open_old_per_day (2) · lab.push.hours (7-22) · lab.activity.staff / names / hours (10-21) · lab.saran.start (2026-09) · lab.journey.lead / since · lab.staff.since / register_per_day / uhid_per_day.

### 2.7 Rules for the next builder (earned S707 – S810)

1. **Ask SQLite how it reads** (`EXPLAIN QUERY PLAN`) before adding a cache. Three slow spots of 15/16-Dec were reads of a whole table: the log by its primary key, the bills by `LIKE 'day%'`, the master by the length of every row.
2. `LIKE 'day%'` never uses an index here: a day is `day_span(day)`; with a date range write `+source=?`.
3. A walk posts to the door **and** compiles every button's code (F-2209). Old against new, byte for byte, over every page is the cheapest proof of a clean-up (`walk_s1398` *same*, `walk_s1399` G1).
4. `live_same.py` in a kit: old and new file on the live lab.db, read only, one fingerprint, before anything is placed.
5. One walk for the activity watch: `walk_s1398.py` (45 checks; it holds walk_s1363, 1387, 1390, 1395). The other lab walks: 1381 · 1377 · 1376 · 1368 · 1351 · 1350 · 1348 · 1345 · 1342 · 1341 · 1336 · 1334 · 1330 · 1329 · 1311 · 1304 · 1291 · 1293 · 1295 · 1297 · 1301 – 1303 · 1312 · 1317 · 1399 · 1408 · 1418 · 1421 · 1422 · 1423 · 1425 · 1427 · 1429 · 1431 · 1433 · 1440 · 1441 (S1427 carries the journey's in their current words; S1431 those of the rates and packages).
6. Six patches in a day on one file is the signal to stop and rewrite it (F-2221). **Folded at S744** (every name bound once, proven old beside new on a copy of the live data): `lab_door.py` (S1503), `lab_journey.py` (S1504; `hand_over` kept layered, lab_centre calls `_hand_over_s1281`), `lab_journey_web.py` (S1506), `lab_bhawna.py` (S1508). `lab_masters_page.py` (S1507, S746). **The clean-up is finished.** A fold's proof travels in every later kit: `fold_look.py` + `fold_pages.txt`.
7. **No write stays open across a network call**; judge first, then one short write (F-2242: the push held lab.db 29 s). `walk_s1408` L1, L2 measure how long the database is held.
8. **A partial file never writes a column it does not carry** (F-2243). A value is judged on the normal range printed beside it; when nothing tells the scale, it is shown, not hidden.
9. An alert is born with the test that ends it (F-2239). Every list that reads `bills` says what it does with the sugar series (F-2238).
10. `live_look.py` in a kit: every lab page opened on a COPY of the live lab.db, with counts, before anything is placed (S1408, S1416). Test a kit from its copy outside the repository (F-2247).

11. **Labmate's receipt table has no cash line** (S1418): cash = the bill's `receipt` less its non-cash lines. A money page is proved on a real day's total (F-2257).
12. A tap that takes something off a list needs one that puts it back (F-2259). `kept` / `out_back` / `in_lab` / `srl_sent` / `made` / `part_left` after a `handed_over` reopen it; every page asks `J.place_of`, none reads the events itself.
13. An installer that puts a kit back says why: `log_look.py` names the page, the file and the error; only the lab's own files count (F-2262).
14. A person's word about a sample stands above any list (F-2271). A price is met by Labmate's code, never by a name alone (F-2273).
15. A page where the owner decides shows only what is left and only what differs, a button for each answer; it is drawn first (D1501).
16. Python on a file of the publish folder runs with `-B` (F-2274).
17. A log line that says nothing is not a change: look back to the last one that spoke, and check the charge (F-2277).
18. A total over panels counts a panel once and a shared part once (F-2280). A cost sheet is asked what it is of, and when, before its figure is told (F-2279).
19. A page is delivered when a button on that person's home leads to it, not when the login may open it (F-2281).
20. Never the word "sheet" for PS on any page: PS, PSNK, PSDTH (D1514).
21. Every file of a kit is seen tracked by a scratch git before the publish is named; a `.json` needs its exact-path line in `.gitignore` (F-2289).
22. A check on the live data names a test by its code or full name; the rehearsal's database carries one row of every odd kind (F-2290). A list met to Labmate's codes is read live for twins (F-2288).
23. Where nobody has confirmed a sample, fasting or a report time, the page says so; it never shows a default as a fact.
24. One sum of the day's money: the statement's (F-2284, F-2286).
25. A test's name on a page comes from `lab_one_exam.card` (it carries Labmate's own name with it): which lab, whose report, hours and rates are judged on Labmate's name or code, never on the shown one (S1472). Registers for a company keep the full names.
26. A kit's live check compares what the kit must NOT change, and reads from the settings what the owner can change on a screen (F-2312).
27. A list of his asks is ticked against what was built; what is left out is said when the kit is handed over (F-2311).
28. A new tool for the staff is a module of `lab_tools`: its own logins, given by him; never a name added to another list.
29. What goes to an outside engineer names a test by its code, and says which takes the place of which (F-2317). Labmate's second entries of one test are `TL.TWINS`: shown once, met by every code.
30. Whatever the staff can enter, he or Dr Bhawna can take out on a screen; a page that corrects carries the correction to its end (F-2321, F-2322).
31. A list that many pages ask for is worked out once and kept under a mark of everything it is made of (`lab_master._sig`); each caller gets its own copy (`lab_tools.est_kept`). The service has two workers: each keeps its own (F-2320).
32. A case from real use gets another name before its walk is written (F-2323).
33. "Paid" is said only of money somebody entered; a net of 0 is a full discount, not a payment (F-2324).
34. What is awaited is a booked test, never a result line: Labmate's headings, profile names and never-filled lines are told apart by code (F-2325). A set that adds up to a whole (DLC) is judged when it is whole (F-2326).
35. Before saying a thing is there, or not there, read it in the source's own tables (F-2329).
36. No `alert()` or `confirm()` on a lab page: his app's browser shows none, and the button does nothing in silence. A question stands on the page (F-2341).
37. A kit is rehearsed on one full made-up day too (`seed_day.py`): slips added, discounts approved and waiting, an entry still to meet its bill, Labmate different. A stopped install is read in its own log before a word is said (F-2342).
38. A count told to him comes from the page that lists the thing (F-2344).
39. A fold changes no name an outside module, walk or look calls: grep `/root/finance` AND the kit's walks for every saved name before it goes (F-2347). A page a later kit re-wrote is written once as its first body under its saved name and the page once (D1574).
40. A walk that compares pages across two processes freezes the clock both sides (F-2348); a cross-check against another module's rows uses that module's own key, read from its code (F-2349).
41. A mock-up carries made-up names and numbers only — never a row copied from a live page (F-2350).
42. An earlier walk checks NK's own part of a shared page, never what follows it (F-2359). The rehearsal root holds a row of every table a kit reads; a made-up part clears every table it adds up (F-2360).
43. A backup's list is by name pattern; each kit adding a table proves the nightly carries it (F-2361).
44. A staff form asks only what the staff hold in hand; the rest is optional or his (F-2362). A plan's legal and flow questions go to him before the first build (F-2363).
45. A kit carries every file its earlier walks import; a walk's made-up setting never carries a date that can pass (F-2380, F-2381).
46. Every record he names is read before a plan; where the data stops is said on the screen (F-2382). The hospital's slip is final; Labmate's IPD is evidence, never identity; each card's ticks are read live from his login before the staff start (F-2383).
47. A lab PC job never walks its cloud drives; the server reads Drive, view only (F-2384).
48. The lab mobile is never set up through `/portal/phone/*`, the reception phone's macro or the supplier key: that holds one phone (D1618).
49. A message is handed to the mobile once and never again by itself; that a number has no WhatsApp cannot be known (F-2394). No name, Lab No., result or money in a patient's message; a private test gets the general line (D1619).
50. A patient's number is typed at reception and shown nowhere else but as its last four (D1620). A thing the server demands is drawn on every form that posts it (F-2392).
51. A walk that runs a slice of a live file ends at the next block marker; an install's earlier walks are rehearsed on the newest live bytes of every file they read, other chats' too (F-2399).
52. A package's test is checked by its Labmate code, never by its name: Labmate holds twin tests (F-2400).
53. A photo that is a money record is kept until the money is settled, never by days alone; if what was paid cannot be read, nothing is deleted (D1628).
54. The data a page needs lives in lab.db's own tables, rebuilt at every read, never only in raw rows (D1638).
55. A list for support is plain steps in order, each step shown only when it can be done; reasons stay with the owner (S1590).
56. A Labmate block's name prints on the patient's report: never renamed for our sorting (D1639). A kit number is read from the document just fetched (F-2411); every python run on a kit file with -B (F-2410).
57. A spelling rule never suggests a word that changes the meaning; it names the finding and the pathologist words it (F-2422).
58. What Labmate's screen keeps is checked by him before a server rule counts it done; a code on old reports is put out of use by Booking No, never renamed (F-2421, D1653).
59. A sheet a later check compares with is kept as it was typed from; ranges and decimals come from Labmate's own lines, never from a TEST bill (D1654).
60. A matcher's 'exactly one' first drops what another entry already claims (F-2423).
61. Before saying a thing cannot be done, read the board notes and the live page (F-2425).
62. A kit number two kits share is always given with its full name; every check is read-only and in the clinic doctor's one shape (D1658).
63. A centre's slip entered on reception's form before NK has it takes no Lab No. — it is 'on its way' (D1685, F-2454).
64. Every compile of a kit file with PYTHONPYCACHEPREFIX outside the kit; a walk carried into a new kit carries every file it runs (F-2455, F-2456).
65. The clinic doctor is the parent's; NK reports a fault on the board and builds no check (D1659).
66. A DTH indoor urine booked on one Lab No. and done on a later one: only the urine line of the later bill is linked to the booking-day bill — same IPD across IPD paid / Ayushman / TPA, within 7 days, after it; Labmate never written; charged twice is told, never corrected here (D1697).
67. Every patient not entered at reception has its own filled button (D1715); reception's form takes the Lab No. Labmate already gave that patient and asks once at another (D1716); reception enters DTH samples every day; a refusal is shown where the tap was.
68. At a take, read every PLANNED line and every install of the day on the kit's NEEDS files — the parent changes NK files under D1659 (F-2489); the box has no node (F-2490).
69. A centre slip's photo taken with an 'on its way' Save stays with that entry and shows on the card when the sample comes (D1722); reception's form fills the next number of NK's own counter book, editable — centres and DTH are typed (D1723).
70. A save that can answer more than one shape (a sample id, 'held') — every script riding on it handles each shape (F-2496); a proof line is written only from its run's output (F-2498).
67. A new feature on another NK file's page is a new module that wraps the page or re-binds the function at mount; the big files stay whole (S1643).
51. `finance_app.py` is changed by a maker on the live file, never carried in a kit (F-2393).
- **S810:** read our own code before calling a message another system's (F-2517); compare the working twin (the reception mobile) before naming a cause (F-2520); walk a rule on a running number over the real series shape, jumps included, before staff see it (F-2519 — the hospital's IPD numbering jumped 4442 → 6007 in 18–21 Dec); a phone step that reports success must know it (F-2518).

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
16. **The typed results (S739).** Where a result line says "Patient report" (CRP, vitamin D, HbA1c, TSH, T3 T4 TSH, B12, RA, PT, APTT, Typhidot, Dengue, HCG, cultures), the text is in the table **`Resultcomment`** (refno, code, comment in RTF): 2,153 of 2,153 on the July copy. The patient's value stands in near-fixed words; the patterns and how many each read: `S739_PATIENT_CARD_BUILD_PLAN.md` §4. **Read since S1487** into `lm_letter`, from the full copies (a value follows its report by up to 15 minutes); a test read in fewer than 90 of 100 letters stays on paper. Not yet a critical value.

## 4 · THE RULES OF RECORD — the owner's rulings (S666 §1–§8, S668)

- **Who:** reception = Shivani, Alisha, Shavez · lab = Ranjit, Sukhveer · pathologist desk = Dr Bhawna · entry from outside = DTH lab staff, collection-centre staff · the snapshot = the owner.
- **13-Dec rulings (A-D287):** **Req. No is for the booking slip only.** DTH: the slip is used only for OPD — **Ref. No = the DTH receipt number, Req. No = the slip**; DTH indoor (TPA · Ayushman · IPD cash): **Ref. No = the IPD number, Req. No empty** (a Req. No there is a wrong entry). No reception or staff login is opened until the flow is built on the full picture; **until the DTH module is live, reception carries the DTH entries** (16:54).
- **13-Dec evening rulings (A-D289, on mock-up v6 — the rules the build follows; D1397, D1398):** **reception's minimal entry comes first** — the Lab No. it gives (the same number the lab types into Labmate), the booking slip (the screen confirms the origin from the range) or the DTH kind's number (OPD: slip + receipt no., the receipt optional; IPD paid · Ayushman · TPA: IPD no. only, the slip box greyed), payment where there is one (cash + UPI + balance as three amounts; never for DTH), Urgent; the lab enters Labmate with the same Lab No.; **the server matches by machine + date + Lab No.** (slip / IPD / receipt as the second check) and fills name, tests, amount. Labmate's Req. No empty → reception's slip accepted provisionally, to confirm; a receipt no. missing → the slip or the IPD no. settles it provisionally; a slip that differs → amber to Dr Bhawna and **reception may correct its own entry** (logged); a Req. No on a DTH indoor bill → red to the owner. **The per-sample timeline is kept** (received → Labmate → printed → lab OK → lab handed → reception received → handed over to whom → balance how). **Hand-over by name** (DTH → Sandeep, Surendra; Mehta / Bhatia → Vikki, Ranjit; Anju → Alisha, Shivani; a dropdown for others), compulsory on a balance report; **a centre's balance sits on that staff's account** until paid at reception; a lab-counter balance is cash / UPI / not taken with the patient. **The lab's list runs on due time** — report times are a rough guide to the minimum internal time, the report goes out whole so the longest test decides, Urgent = half, a time is promised only to his same-visit patients, a split report is rare (ask Dr Bhawna first); "छपी नहीं" red, "छपी ✓" green, OK / Not OK only then. **Every reception row shows the report's status.** Names in English on every screen; the owner's and Dr Bhawna's pages English; no explanatory lines on staff screens. **Discount only on individual tests and the MKA sets** (RAM · A 1 · PP3 · A1 plus · VBHP), never on an NK package. **Home collection** needs mobile + address, is listed to reception, Dr Bhawna and the owner, allotted to a collector who taps seen / collected (offline-safe) and sees only his jobs. **Reports on WhatsApp** only for home-collection patients and only with no balance (balance → a polite message; Send anyway for the owner and Dr Bhawna, logged); centre reports never. PS: Approve ticks in place; the Issue alert at 20 sheets. The old mock-up pages are deleted when superseded.
- **16-Dec rulings (D1483 – D1486):** the look of mock-up v3 (text sizes kept; compact cards; "14 Dec"; Agilus, Balance, PS; the doctor on every patient card) · critical values as §1 · "not to take" by him or Dr Bhawna is final · the 7000 / 8000 sugar series is no patient of the morning list and is not checked for critical values · his three words for the lab PC's line, in Hindi.
- **16-Dec evening rulings (D1494 – D1496):** the day statement is what the staff match their drawer with; "balance" only of a patient who owes; a staff deposit stands against its patient, everywhere · a report is reception's from received to handed over, the older ones one separate list with where each is and the day expected · FNAC, PAP and biopsy booked in Labmate, reported by Dr Bhawna outside it; Agilus printed in our lab, then to reception; MDC and others by hard copy straight to reception.
- **16-Dec night rulings (D1499 – D1501):** Agilus's PDF gives the codes; cultures to MDC, sometimes Charak, some in our lab; anti-CCP, beta-HCG and the thyroid profile at NK · all test rates final; immature cells, myelocytes, "macroscopic", ultrasound-guided FNAC and catecholamines are not done at NK · a deciding page shows only what is left.
- **17-Dec rulings (D1502 – D1509):** the test master built later, on his word · FNAC, never "ultrasound guided" · Prolactin at NK; FSH, LH, E2 at Agilus; the lab of a test to be changed on screen · two LFT (6 for DTH, 11 with GGT) and two KFT (5 for DTH, 9) profiles; an MRP = the total of the single rates · costs for him and Dr Bhawna only, biochemistry on the semi-automatic analyser, the EM200 not installed · home collection: Screens free, others free above ₹1,500, else ₹100, inside an area · first the list of modules, then what he and Dr Bhawna need.
- **17-Dec evening rulings (D1510 – D1515):** nine modules, given by login · reception never sees readings, critical values or PS · cash, UPI and balances the same for reception as for him and Dr Bhawna (English; no Saran), but a part payment is approved and a balance let go by the two of them only · reception reads every price to answer a patient, changes none, sees no cost · signing is optional for Dr Bhawna, in no list and no count · PS, PSNK, PSDTH, never "sheet" · the package prices with the proper system, not now.
- **18-Dec rulings (D1519 – D1522):** the test master built · A/G ratio, VLDL and T4 only inside a panel, no rate; globulin and indirect bilirubin as they are · electricity one third of the ICICI bill, waste ₹900 a month, no replacement cost for the machines in use ("they have all paid back to us"), the DTH lab apart and on · her new pages on · next, the staff's price tools and WhatsApp as modules given to any staff, first Shivani, Alisha, Shavez.
- **18-Dec day rulings (D1532 – D1537):** a home visit's ₹100 is its own item in Labmate, never a test · his five modules on one page, the Enquiry for reception · paid, balance or DTH on every card of reception and Shavez · Urine R/M, HbA1c, Bil; LBC to Agilus; a wrongly booked test set right on our page by him or Dr Bhawna · package prices stay as they are for now · one list of card names for everyone, from our own test list, which he edits.
- **18-Dec evening rulings (D1541 – D1545):** the old tests inside Labmate's packages go to its support, the urine out of A-1 + · MACROSCOPIC = CSF R/M · at DTH every report is on PS, so the prints are the count · the patients' page with QR on hold, WhatsApp parked till these errors are gone, machine repairs in expenses later · "Write off", never "let go".
- **19-Dec rulings (D1546 – D1551), built (S1482 – S1487):** the patient's card compact, one money line (the amount, then Discount, Paid, Balance), PS Yes or No, "What happened" closed · every payment entered at reception, the collectors' too; unpaid is not full discount; a full discount authorised by Dr Bhawna or him; we go by the payment in our system · "Add slip" open to reception for every patient they enter; the photo opens in place, and goes after its days (D1566) · Labmate's differences to the lab staff the same day, and the next day till corrected · call buttons · the typed values as numbers · the staff's payment card, the slip and the correction list in English.
- **19-Dec day rulings (D1566 – D1571):** the slip's photo a week at most, with a switch · Dr Bhawna's home on one screen · **every discount from 19-Dec waits till he or Dr Bhawna marks it; reception's entry is what was paid; no page of its own for discounts** · an approved discount is on its day's statement at once, a day that is over stays as it was · every total on the one sum from 1-Jan, after his yes · the lab's WhatsApp beside the call buttons · reception ticks no tests, one Urgent button; lab alerts with the NK logo, opening in an NK app.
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
| The lab's screens v3 (16-Dec, canvas `SX6VfhWkgaZDzfodpmxVgF`) | built, live (S1408) |
| The test search, the rates, the packages (16-Dec, canvas `Cmb1vKVRycjjiimhWVumVC`) | built, live (S1427, S1429, S1431) |
| **Tests and packages**, the master (17-Dec, redrawn 18-Dec, screens 1, 1b, 1c) `https://claude.ai/artifact/QCLs37HnppmLXpRdS7Am15` | **1, 1b, 1c built, live (S1445); the rate lists, home collection, "Why NK", messages built, live (S1452, S1456); the patients' page with QR: ON HOLD (D1544); offline: later** |
| **Dr Bhawna's modules** (17-Dec, v3, 13 screens) `https://claude.ai/artifact/MRCY39XsWPzUCMk5eyy4VG` | built, live, switched on (S1443, S1444, S1446) |
| **The patient's card, payments, discounts, Correct in Labmate, call buttons** (19-Dec, ten boards) `https://claude.ai/artifact/DF2g743RQdU3KdjCo3ktHn` | built, live (S1482 – S1487) |
| **Payments, discounts, balances, the day statement from 1 January** (19-Dec) `https://claude.ai/artifact/1tAP8fhXyhVQRw4gXL7vgT` | the Balances page live (S1491); **the statement: step 3, after his yes** |
| His day page (K6) `https://claude.ai/artifact/F8QX3MEXtcGJkHV7og8tUu` | not built |
| Dr Bhawna's "Report texts" (GBP) | to be drawn (S668_INUSE_TESTS §5) |

## 6 · THE PLAN AHEAD

1. **The test-volume page: FINAL** (S1714, S1716, S1721; D1749); December freezes on 1-Jan. **The lab mobile's WhatsApp: ON HOLD (F-2518)** — at his word, regular WhatsApp on the lab mobile and a test, else SMS. Carried: the slip photo / filled slip reports, IPD …6327, the cross-login delete ON HOLD (his word, 29-Dec), the first TEST run and kit 3 (D1654), Dr Bhawna's OKs.
   **Still on the list (S747):** DTH's statements read from their scans (D1590); then the "What if" page on his yes, receipts, the staff screens left, the DTH phone.
   **The money (D1568):** till 31-Dec the one sum beside the old, a list to him; live on 1-Jan after his yes. Then **the website** (nkpathology.com), once its admin address is known: single-test prices come off, packages stay (D1758; the list `claude_code_briefs/WEBSITE_PRICE_CHANGES_S818.md`). Labmate's support: the 10 packages from 21-Dec.
2. **The DTH laptop** (F-2263): its Drive opened, then the quick update; a warning by the age of the data.
3. **Dr Bhawna's report texts** (D1435) — mock-up first; her FNAC / PAP / biopsy texts could join.
4. **WhatsApp from the lab phone: LIVE since S756 (S1554): two messages, no reports or results to a patient.** **PARKED (D1544):** **Kits 10 · 11** — reports on WhatsApp from Labmate's PDF export (the parent's `/root/wa/`, a PLANNED line; the agent job on his word) · the reminder store.
5. **The master's other parts:** offline, changing a test's lab on screen everywhere, the second list for Labmate's team and the website vendor's. The first: rates `https://claude.ai/artifact/WS92QEjCLsYCMJX3KnmoiW` · packages, duplicates and names `https://claude.ai/artifact/C9bYhYGwPrsAHv58qo7MbY`. · the machines' repairs and AMC from the assets app into Monthly expenses (his "later"). **ON HOLD (D1544):** the patients' page with QR.
6. **The clean-up (D1573):** done on 20-Dec, five of five (S1503, S1504, S1506, S1508, S1507).

**Needed from him, when it comes:** where Labmate writes its PDF export on the lab PC, and his word for that agent job (kit 10).

## 7 · OPEN WITH THE OWNER (deferred by him)

Overhead percentages · the recurring ₹550 TPA line · UHID on DTH's statement · the discount-flag limit · the consumables register · the names of PanelRates C1–C9 · own Labmate logins per staff (not now) · who at DTH gets a login, and whether the PDF report reaches the DTH app (later kit).

## 8 · THE PAPERS — where the detail is

| Paper | Holds |
|---|---|
| `S744_TECHNICAL_REVIEW.md` · `S744_CLEANUP_BUILD_PLANS.md` | the lab's code reviewed end to end; the clean-up's recipe, each file's kit, the proof |
| `S740_DR_BHAWNA_ALERTS_PLAN.md` | **on hold:** every alert's text, the rules, her on/off page, the NK app, the icon |
| `S739_PATIENT_CARD_BUILD_PLAN.md` | the plan of S1482 – S1487: what was found on 60 cards, his rulings, the typed values' patterns |
| `S731_MODULES_LIST.md` | **the modules:** every page, who may open it and who has a button; the nine modules; her drawing and his corrections |
| `S730_TESTS_PACKAGES_MODULE_LIST.md` | **the test master (its first part live, S1445):** every ask, every ruling, the costs' sources, the drawing's rounds |
| Drive: SHAVEZ / NK PATHOLOGY RATES AND PACKAGES · My Drive / NK COSTS PRIVATE | the lab's rate, package and camp files; the cost sheets (owner only) |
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
| `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S728\agilus\` | Agilus's rate lists (2025, 2024) and the outsource list as read for the test search |
| Jobs: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S668\study\` | the read-only job templates and their July-copy logs |

*NK_PATHOLOGY_BOOK v38 · S818 · 30-Dec-2026 · the NK Pathology chat. Nothing DECLARED-PENDING: every file moved at S810, S814 and S818 is confirmed by the 30-Dec bundle.*
