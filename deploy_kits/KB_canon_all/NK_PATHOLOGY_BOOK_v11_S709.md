# NK PATHOLOGY — THE BOOK, v11 (S709, 15-Dec-2026)

*The one place for the lab's digital system: what is live, what the data is, the owner's rules, the latest mock-ups, the plan ahead, the papers. Written at S668 from the Runbook §2N (S666 close), the live 10-Dec code bundle, the build plan FINAL v1.2, the S664–S668 papers and his rulings up to 10-Dec 09:51. v2 superseded v1 (S672: the two Labmate machines, the agents S655.4 / S655.7, his rulings of 13-Dec morning, the new data); v3 superseded v2 (S691: the lab journey as the owner settled it on mock-up v6, 13-Dec evening — D1397, D1398, A-D289 — and the journey build plan for the Opus sessions); **v4 supersedes v3 (S698: §1 rewritten — install 1 of the journey, the rates page, the Estimate; D1406, D1407); §2–§8 stand as v3 wrote them**; the papers it cites stay the detail. No patient name, number or ID in this book. Next version at the next close that changes it.* **v5 supersedes v4 (S699: §1 — the packages screen, the MKA sets from Labmate, "बुक करें" into Samples and "आने वाले", the outsource list's SRL marks; D1409).** **v6 supersedes v5 (S701: §1.0 — the journey LIVE with the Lab tile, the collection and DTH apps, Labmate leads, the 2-minute update, the DTH laptop apart, Dr Bhawna's feed; D1410–D1412); §1's table below stands for the pages it lists.**

---

## 1.0 · WHAT CHANGED AT S709 (15-Dec-2026, evening) — read before S708's section below

- **The Labmate activity watch** (S1363 → S1387 → S1390 → S1391 → S1393 → S1395, D1463; NEW `lab_activity.py` 8dec318a): reads Labmate's log (`lm_activity`, bills) read only. The 15 codes named (M money changed after print · BR booking amount reduced · CR receipt amount changed · D bill deleted · DR receipt deleted · CP password changed · … — the table's legend carries all with full forms). **Red** = D, DR, receipt cancelled, CP, money cut after print (M), and BR / CR only when money really goes down against the **previous BILL line** (never a report or print line). Pages: `/finance/lab/activity` (his phone card: pink band, login · PC · time, patient once, doctor without degrees, amber change box with its stage, 'Same tests', 'Labmate now' only if it differs, the bill's day; still-waiting lines back 90 days folded by month) and `/finance/lab/activity/table` (login buttons first — AAR · BHA · MGR —, codes with full forms + counts, search q, from / to, status, one-line timeline, 'OK all shown' two-tap). Marks: POST `/finance/lab/api/activity_mark`, `activity_mark_many` (≤500, `may()` only) → `lab_act_mark`. Push: cron `# S1363_LAB_ACTIVITY_PUSH` */2 from `/root/wa/venv` — red lines to manoj + bhawna, the 20:30 evening list; `lab_act_sent`; switch `_off/ACTIVITY_PUSH_OFF`. Pages ~4.5–4.8 s (719 target < 2 s).
- **His console line** (S1387; NEW `lab_due.py` 0cf3e0fb): `read()` → `{ok, sources:[{key:'lab',…}], items:[…'Labmate changes to check today — N'… url /finance/lab/activity]}`; the parent's owner_console.py 6b2334de reads it (S1389). Saran is not on the console.
- **The lab staff card** (S1368 / S1376; NEW `lab_staff_fast.py` 9e28a85a): `/finance/lab/api/staff_home` from a lean core in `/root/labdata/cache/staff` built every 2 min 07–22 (`# S1368_LAB_STAFF_FAST`, switch `_off/STAFF_FAST_OFF`); off-time rows live; `counts.to_ok` + `to_ok_url` (printed reports waiting for the lab's OK). ~72 ms (was ~10.8 s).
- **Lab staff phone alerts** (S1376, D1464; NEW `lab_staff_push.py` dd2bee0f): home collection allotted → its collector; urgent sample → `lab.urgent.logins` (sukhveer, ranjit; Hindi) + `lab.desk.logins` (bhawna; English); 07–22; `lab_staff_sent`; `# S1376_LAB_STAFF_PUSH`; switch `_off/STAFF_PUSH_OFF`.
- **The buttons** (S1377, F-2209; NEW `lab_html_fix.py` 563f8aac): an after_request on the lab blueprint writes the inner `"` of every `on…="…"` handler outside `<script>` as `&quot;` (the cause: `json.dumps` in `lab_journey_web._tid`, `lab_collect._give_btn`). Switch `_off/HTML_FIX_OFF`.
- **Saran** (S1381, D1462): `lab_centre.py` 3b25b5d3 — START from `lab.saran.start` = 2026-09.
- **Settings:** `lab.staff.logins` = ranjit,sukhveer,sandeep,surendra,vikky · `lab.offtime.logins` = sukhveer · `lab.dth.logins` = sandeep,surendra,ranjit,vikky. **`lab_door.py` 35489ace — drift 7; `lab_activity.py` drift 6.**
- **Next (719): consolidation only, Opus (D1465, F-2221)** — read whole, fold, < 2 s, retire S1392 and superseded walks, the map and Book v12.

## 1.0 · WHAT CHANGED AT S708 (15-Dec-2026, early morning) — read before S707's section below

- **The reception card** (S1345, D1432): `GET /finance/lab/api/reception_card` (may_rec; 60 s): samples today · reports to give · part payments waiting + page links. Module list **v4 → v6**: lab.reception_card · lab.centre_entry (/finance/lab/c) · lab.dth_entry (/finance/lab/dth) · lab.subah · lab.home_bookings (/finance/lab/r/home) · lab.alerts (live) · lab.centre_statement (live). `lab.balance.readers` = shavez,shivani,alisha. Sandeep / Surendra / Vikky stay on their own apps; off-time stays Sukhveer's.
- **Dr Bhawna's alerts** (S1348, D1433; NEW `lab_alerts.py`): `/finance/lab/alerts` + Seen (`api/alerts`); the off-time result `/finance/lab/offtime?e=` — values, out-of-range red, **OK / Change (her words) / Retest (ticked tests)** → `lab_offtime_review`; Sukhveer's Hindi `/finance/lab/offtime/do?e=`; her answer and a tone on his off-time box (amber on server — keep the laptop open · green OK · blue Change · red Retest or laptop closed early); her tile's `alerts {n, red_n, items, url}`. Push: cron `# S1348_LAB_ALERTS_PUSH` */2 from `/root/wa/venv`, `ring_common.push_user` read only, `data.url` always, `lab_push_sent` once per event; switch `/root/labdata/_off/PUSH_OFF`.
- **Saran Hospital** (S1350, D1434; NEW `lab_centre.py`): referrer or company KHANDUJ|SARAN (Labmate: 'G.S. KHANDUJA, M.B.B.S., D.C.H.', 425 bills), never a DTH/AYUSH/TPA company → its own centre (`centre_of_ref`), balances where='centre' off reception's lists, hand-over without the balance check; `/finance/lab/centre/saran?m=` A4 statement; `/finance/lab/centre/saran/pay` **cash only** → `lab_centre_pay`; a month paid in full closes its rows; the balances page's account. **`START = "2026-01"` — his word pending (Rs 12,900 Jan–Nov carried); then a setting (F-2181).**
- **The cold first load** (S1351; NEW `lab_fast.py`): `bk_day_items` also on disk `/root/labdata/cache/bk/<day>.pkl` (700/600, 6 h, S1341's signature decides) — 6.1 s once after a restart, then ~1 s for every worker. 'Back' in English on her pages.
- **Layers:** lab_alerts / lab_centre / lab_fast rebind functions of `lab_bhawna`, `lab_journey`, `lab_journey_web` inside the finance service only. `lab_door.py` drift 4 — read whole before its next block.
- **Next (709):** Saran's start month → the rates where different rates exist (his decision) → the Labmate support list (corrections of rates, packages, tests; the full forms of the log codes) → the DTH laptop's feed → Dr Bhawna's report texts (D1435).

## 1.0 · WHAT CHANGED AT S707 (14-Dec-2026, evening) — read before S705's section below

- **Consolidated** (his 17:28, D1429): the system map `03_WORKING_PAPERS\S707\S707_NK_SYSTEM_MAP.md` — the road, pages by person, the JSON doors, 29 settings, tables, crons, every file's pin / layers / drift, dead pieces, gaps. `lab_door.py` read whole; its dead pieces out (S1341, F-2184).
- **The old-balances page fast** (S1341 18:4x, F-2179): taps answer in place; the 7 days before the cut kept per day (`bk_day_items`, signature: the day's bills, prints, samples, matches, events; TTL 10 min); warm 1.0 s, a worker's first load ~4–5 s.
- **NK's module list** `GET /finance/lab/api/modules` (any login; v3, 10 modules: lab.balance · lab.adhoore · lab.staff_card · lab.offtime · lab.bhawna_tile · lab.reception_entry · lab.approvals (live S1342) · lab.day_statement (S1343) · lab.alerts · lab.centre_statement (coming)). The parent places modules by id; a message only when one changes.
- **Payment received** (S1342 21:1x, D1430): one box (Received from · Cash ₹ · UPI ₹ · Date paid) on the old-balances page (now English: Date · Lab No. · Patient · Due · Report · When paid; Still due / Not to take kept), reception's **Balance** tab (renamed) and the Reports card. `lab_bal` + `paid_on` · `ref` · `from_who`. Part paid leaves the rest due; a staff part payment → `part_wait` → Dr Bhawna's `/finance/lab/payments` (Approve all / one by one: `part_ok` + a release on her word, or `part_no`); his / hers and old-balance entries final. `report_where`: held · with staff · given on a doctor's word (stays due, tracked) · given. `/finance/lab/api/payments` {part_n, old_n, totals}.
- **The day statement** (S1343 21:1x, D1430): `/finance/lab/statement[?d=]` made when opened (reception, Dr Bhawna, him; one `lab_event` 'statement'): A4 black and white — summary (patients · cash · UPI · total · new balance · old balances received · DTH credit · to check) · PS used / in hand / spoilt · sugar counts per PC (lab PC; DTH laptop from `dth/lab.db`) · Labmate's day register (`bills` + `lm_receipt_user` modes; reception's entry matched ✓ / CHECK; DTH OPD · DTH IPD · AYUSHMAN · TPA tagged, Ayushman / TPA = DTH credit) · previous balances received (by Date paid) · carried-over due · signatures. `/finance/lab/sugar` — names per PC, on screen only. The DTH laptop is sending (41 sugar bills 14-Dec).
- **Next (708):** Dr Bhawna's alerts + OK / Change / Retest + phone push; Saran Hospital (F-2181) — mock-ups first; the cold first load.

## 1.0 · WHAT CHANGED AT S705 (14-Dec-2026, afternoon) — read before S702's section below

- **The balance ledger LIVE** (S1334 14:44, D1426): from Labmate's own bill balance (`bills.bal`) — 1 NKP bills of the lab PC, the daily series, 60 days (`lab.balance.days`); DTH and the sugar bulk never. `/finance/lab/balances` (his and Dr Bhawna's, English; 'Let go' with a reason — both of them only) · reception's 'बाकी पैसा' `/finance/lab/r/balance` ('बैलेंस लें' cash / UPI per patient; staff money ticked per patient, a 'paid' row per patient into `staff_balance`) · `/finance/lab/api/balance_line` (his console, her tile, Shavez). Table `lab_bal` (taken · release · letgo · bk_paid · bk_owed · bk_waive). **Hand-over guard:** a report whose bill still owes is refused to the patient (`lab.balance.block` 1) unless the balance is taken or released — reception taps Dr Bhawna / Dr Manoj ('बैलेंस पर रिपोर्ट देनी है'), a `lab_alert` to that doctor (bhawna / owner); to a centre's staff allowed (the balance sits on that staff).
- **Balances are cleared OUTSIDE Labmate** (his 14:50, D1427): a balance taken here CLOSES the line (S1336); no 'not in Labmate' wait.
- **The old-balances page** (S1336 15:47): `/finance/lab/backlog`, a table on a PC, cards on a phone; one decision per bill before `lab.backlog.cut` (14-Dec): paid · still owed (+ who holds it) · not to take (both doctors told; they confirm Let go); changeable the same day; open till `lab.backlog.until` (21-Dec); `lab.backlog.logins` = shavez. Every PRINTED report before the cut counts as given (a hand-over the server shows, not stored); 'नहीं दी' (`kept`) brings one back to reception's Reports.
- **The staff feed** (S1338 16:52): `/finance/lab/api/staff_home` (lab staff; owner `?as=`) — counts, carried (since), urgent, pending (2) + more, desk_url, subah{n}, offtime{on, rows}; `POST /finance/lab/api/offtime {ipd}` — Sukhveer's off time line amber (open the laptop) → blue (bill on the server, `dth/lab.db` read only) → green (printed — close the laptop) / red (heartbeat > 15 min before the final). `/finance/lab/api/adhoore` {n, url, parts{backlog, kept}} for Shavez's row; `balance_line` for `lab.balance.readers` (shavez) + `url_staff`. NK's lab pages draw no fixed bar (the parent's hook draws '← Portal' + 'Upar').
- **Next (his 16:59, D1428):** the backlog page fast (F-2179); part payment — staff's waits for Dr Bhawna's approval, his or hers final; Dr G.S. Khanduja's Saran Hospital lab as its own centre with a monthly statement (F-2181); Dr Bhawna's OK / Change / Retest + phone alerts (`ring_common.push_user`, venv cron); NK's pieces as MODULES the parent places without a message round.

## 1.0 · WHAT CHANGED AT S702 (14-Dec-2026, midday) — read before S701's section below

- **Dr Bhawna's lab tile LIVE** (S1329 13:30 · S1330 13:40, `lab_bhawna.py` fc9a4e48; F-2162 closed): `/finance/lab/api/bhawna_home` in the parent's shape — counts, critical values to call (`called_url` POST `{id}`), URGENT and pending (2 shown + `pending_more`; `pending_all` the whole list) with `due` and step, to sign, Agilus, PS, yesterday's money. Her portal home (the parent's S1321) draws it; the one Portal bar on her lab pages is the parent's (NK's removed).
- **Carried samples** (D1422): not printed / handed over / sent out → stays on the next days' lists, first; ordinary tests 3 days (`lab.carry.short`), tests over a day (culture) or variable (FNAC, Pap smear, biopsy, cytology — `lab.variable.tat`) up to 30 days (`lab.carry.days`): `due` "yday 21:40" / "due 16-12" / "variable · day 4", `late_min` 0 on those; read-only from `lab_match` for past days.
- **Critical limits** (S1330, F-2174): the unit rules read Labmate's "/cu mm"; ionised calcium its own limits (3.2–6.2 mg/dL, 0.8–1.55 mmol/L); `lab.critical.rules` (Dr Bhawna's own) replaces all.
- **The lab staff homes FINAL** (D1421, 12:49, canvas `M2RCeCApPEmLUaUe96GUxZ` rev 10): Sukhveer's **DTH off time sample** (IPD no. + one Save; open the DTH laptop on arrival, close it only after the final report is on the server; an early close alerts him, Dr Bhawna, the owner; Dr Bhawna's alert with values and OK / Change / Retest); Ranjit's Dr Bhatia (S1305) and DTH (S1306) pages; "Kal raat se baaki" on the morning lab card. To build: `GET /finance/lab/api/staff_home`, `POST /finance/lab/api/offtime`; the parent builds the homes' shell.
- **Next (his 13:01):** the balance ledger — mock-up first.

## 1.0 · WHAT CHANGED AT S701 (14-Dec-2026, morning) — read before §1

- **LIVE since 08:46** (his "PORTAL TILES ?", S1320, D1412): `lab.journey.on` = `lab.collect.on` = 1. One **Lab** tile (the parent's `tile_grants.json` v58) routes each login — shivani · alisha · shavez → reception's pages · bhawna → her desk · vikky · surendra → the collection app `/finance/lab/c` (Surendra also "DTH लैब") · sandeep → the DTH app `/finance/lab/dth` · ranjit · sukhveer → the morning list · manoj → all.
- **The collection apps** (S1304 · S1305 · S1306, `lab_collect.py`): reception's **Home** tab (allot home bookings), the collector/centre app (सैंपल / रिपोर्ट / हिसाब / Home; offline taps queued), the DTH app (four kinds, batch send with a carrier, वार्ड को दी). Collectors ranjit · vikky · shavez · surendra · shivani · alisha; centres vikky · ranjit · surendra · alisha · shivani; DTH sandeep · surendra (his word 06:11).
- **Labmate leads** (S1308, D1410): a Labmate bill with no reception entry is grey "Labmate" (normal); a sample taken with no bill after 3 h is flagged to him; the centre from the referrer (Bhatia · Mehta · Anju · Renuka); his check page "Labmate, with what reception and the staff added".
- **Pages refresh themselves** (S1311): `/finance/lab/c/stamp`; 11 pages ask every 20 s and reload in place, a bar while someone types; never the Estimate or the rates page.
- **The 2-minute update** (S1312 server · S1313 lab PC agent S655.5): `lab_delta.py` builds DELTA.json (bills of 2 days, their receipts and tests, new log lines) ~20 s after Labmate goes still (~69 s on the lab PC, ~8 KB); the server applies it at once; the full copies go on (they are the backup).
- **The DTH laptop apart** (S1317, D1411): its key sends dthpc_ names only, its heartbeat to `lab_heartbeat_dth.json`, no server jobs; its copies read into `/root/labdata/dth/lab.db` (`LAB_SOURCES=dthpc`), never NK's `lab.db`. Its agent S655.8 + sending on wait in `NK DTH Link\ToDTH\jobs` (S1318).
- **Dr Bhawna's feed** (S1322, `lab_bhawna.py`): `/finance/lab/api/bhawna_home` (counts, critical values not yet called, urgent and pending lists with step, to sign, Agilus, PS, yesterday's cash) · `bhawna_called` · the report check page `/finance/lab/report?k=` (readings, out of range red, CRITICAL, five steps, Looks right / Ask to correct → a card on the lab page). Critical limits: conservative defaults (`lab.critical.rules` replaces them). **F-2162 open:** the parent's home reads another shape (`parent_S697_bhawna_home_nkpath_2`) and draws her bar itself.

## 1 · WHAT IS LIVE — the pages (S699, 14-Dec-2026: the kits' own pins; the journey switch `lab.journey.on` OFF at S699 — ON since S701, see §1.0)

| Page | Who | What it does | File · kits |
|---|---|---|---|
| **Reception — Samples** `/finance/lab/r` | reception (shivani · alisha · shavez) when ON; the owner | Lab / Centre \| DTH (OPD · IPD paid · Ayushman · TPA); Lab No. suggested; the slip's origin on screen; cash + UPI + balance; Urgent with an indicative time; every row the report's status; "सही करें"; **"आने वाले"** — the Estimate's bookings for the day (and any left open in 7 days), one tap to the card pre-filled, रद्द two taps; later days folded | `lab_journey_web.py` · S1282 (install 1), S1302 |
| **Reception — Reports / Slip books** | reception; the owner | hand-over by name, balance rules, the staff's running balance · slip books: the first number names the book, find a slip | `lab_journey_web.py` · install 1 |
| **Reception — Estimate** `/finance/lab/r/estimate` | reception; the owner | the MKA sets row (discount applies), often together (90 days), search, the package accordion (Full body · Fever · Diabetic · Thyroid · other; MRP struck, offer, % saved), discount 10/20/30 %, any % or rupees — tests and MKA sets only, never a package — fasting (10–12 h), report time, when (now · tomorrow 7–9 · a date · home collection), Print A5; **"बुक करें"** — priced again on the server into lab.db's `lab_booking` (Name · Mobile for a later day): अभी → the Samples card pre-filled (tests, amount in Cash), a later day → "आने वाले"; the MKA row from the answers (the camp-sheet five, Labmate's profiles, any he adds); SRL marks from the outsource list (S1303) | `lab_journey_web.py` · S1297, S1298, S1299, S1302; `lab_journey.py` S1303 |
| **The lab's list** `/finance/lab/pending` | the lab staff when ON; the owner | by due time; छपी नहीं / छपी ✓; OK / Not OK; the SRL section (the masters' flag or the "SRL को भेजा" tap); "रिसेप्शन को दी" (+ PS) | `lab_journey_web.py` · S1283, S1291 |
| **Dr Bhawna's desk** `/finance/lab/desk` (+ `/ps`) | Dr Bhawna; the owner | alerts on the timeline, differences, optional sign · the pre-signed sheets (Issue at 20, spoilt to approve) | `lab_journey_web.py` · S1284 |
| **The owner's check** `/finance/lab/check` | the owner | the day's patients, machine, Labmate's boxes, reception's entry, the finding (red / amber / green); replaces `/finance/lab/slips` when ON | `lab_journey_web.py` · S1284 |
| **Rates — finalise** `/finance/lab/masters` | the owner · Dr Bhawna | Rates (the in-use list only: Labmate · walk-in card · website side by side; Pick or type; a one-source rate LEFT TO VERIFY, printable, one tap b3; bulk b1 · b2; duplicates) · Packages (S1300 + S1301: each NK package with group, price in force, website and Labmate — ✓ Correct / Master right / Website right, change with group, add a package; the MKA sets — the camp-sheet five "verify", Labmate's G00S06 profiles "from Labmate — verify" priced at Labmate's charge meanwhile, add a set — Labmate's table beside them; A1 plus ₹3,200 = Labmate's A-1 +, BHP ≠ VBHP, D1409) · Report times (+ the Labmate test column) · Outputs (the Estimate table, the website vendor's list, the engineer's list) | `lab_masters_page.py` · S1201, S1202, S1293, S1295, S1297, S1299, S1300, S1301 |
| **Discharge register** | the owner | Ayushman / TPA admissions: FY or any period, scheme, not-yet-paid, find; Excel download | `lab_discharge.py` · S1194, S1202 |
| **Fix · Subah (the staff app) · Subah → Discharge** | the owner · Ranjit, Sukhveer | as v3 (company notes, records, stamp numbers; the morning list; the discharge stamp); when ON, Subah sends reception to Samples and Dr Bhawna to the desk, and shows the lab staff the tab bar | `lab_staff.py` · S1198; `lab_journey_web.py` |
| **Aaya · Slips** (old) | as v3 | stand while the switch is OFF; ON, they lead to Samples and the check page | `lab_reception.py` · S1208 |
| **The doors (no page)** | the lab PC agent | heartbeat · snapshot parts · the job relay | `lab_door.py` · S655 |

The addresses, one per block:

```
https://followup.dr-manoj.in/finance/lab/r
```
```
https://followup.dr-manoj.in/finance/lab/r/estimate
```
```
https://followup.dr-manoj.in/finance/lab/pending
```
```
https://followup.dr-manoj.in/finance/lab/desk
```
```
https://followup.dr-manoj.in/finance/lab/check
```
```
https://followup.dr-manoj.in/finance/lab/masters
```
```
https://followup.dr-manoj.in/finance/lab/discharge
```
```
https://followup.dr-manoj.in/finance/lab/subah
```

**Go-live (his word only):** `bash /root/deploy/repo/deploy_kits/S1281_LAB_JOURNEY_INSTALL1/golive_s1281.sh on`; the parent grants the Lab tile (shivani · alisha · shavez · bhawna).

## 2 · WHAT IS LIVE — the machinery

- **The server's lab record:** `/root/labdata/lab.db` (mode 600), fed every 15 minutes by `lab_reader.py` from each lab PC copy: bills (with `req_no` = the booking-slip box, `clinic_id` read from the name), `bill_tests` (the package booked), `lm_results`, `lm_report`, `lm_activity` (append-only — the server's own copy of Labmate's log), `lm_receipt_user`, `lm_master` (TEST, PanelRates — `lab_masters.py`), `admissions` + `admission_bill` (`lab_k2.py`), `lab_answer` + `lab_discharge` (the staff app's two tables). In the encrypted nightly state bundle (S1199; drill PASS 09-Dec). `reader_health.json` carries today's counts.
- **The lab PC** (LABPC, Labmate 9.08, `E:\Labmate982\Lab.mdb`): agent `C:\ClinicLabAgent\lab_agent.py` **S655.4** (S1250) — heartbeat every 5 min; **a copy about a minute after Labmate goes still** (look 30 s, settle 60 s, never two within 5 min, any hour) plus the 15-minute turn 07:30–21:30 (3 h outside) when the bytes changed; zipped and sent in signed parts; Drive restarted when closed; fast startup off. 79 of 79 copies kept 08 → 13 Dec; the server's tables equal the lab PC's. **Labmate is never written** (A-D264).
- **Jobs to the lab PC:** signed on manojz, two files into Drive `ToLab\jobs`, the result in `FromLab\results` ~1 min later; a read-only job needs no word; a job that replaces the agent needs his. The S668 jobs (`j_study`, `j_logins`, `j_groups`, `j_inuse2`) are the templates — counts and master data only, never a patient value.
- **The DTH laptop** (DESKTOP-LV0QQNU, user Dell; Labmate **9.5.0**, `D:\Labmate_982\lab.mdb` 72 MB): agent **S655.7** (S1258 → S1271) on site `dth` — its own Drive folder **`NK DTH Link`** (drmka.ortho's, shared Editor to **nkpathology@gmail.com only**; on the laptop the shortcut's target `H:\.shortcut-targets-by-id\<id>\NK DTH Link`); jobs to `NK DTH Link\ToDTH\jobs`, heartbeat and results in `NK DTH Link\FromDTH`. The clinic Drive is NOT on this laptop. Labmate copies, server upload and server jobs **OFF** until the server keeps its copies apart (`dthpc_`). On mains it never sleeps or hibernates.

## 3 · LABMATE AS IT IS — proven on the live data (S664–S668)

1. **A test code** is group + subgroup + test (`G01S01T29`); a package is a G00 TEST row with `profile.Test1..30` members; `resultvalue1.BookingTestCode` = the package billed. Group / subgroup names: `Group`, `subgroup` tables (S668_LABMATE_MASTERS). The item's own `Charge` is the rate of record; PanelRates' nine categories are unnamed.
2. **The Lab No. restarts at 1 every day**; the 8000-series restarts at 8001 each month; the 7000-series is rare. Labmate's `type` column marks the series (Type1 daily · Type9 8000s · Type8 7000s). **The key is date + series + number.** No gaps, no repeats in 60 days.
3. **The 7000 / 8000 series = the Ayushman sugar-testing bulk entries** (his word 07:14): Labmate-only, no screen entry, anomalies read from the copies. Ordinary Ayushman admissions sit in the daily series with an IPD number (84 % carry one).
4. **Company ≠ origin:** collection-centre patients are "1 NKP" with the centre doctor as referrer; the booking-slip number (his ranges) is the origin.
5. **DTH "balance" is never money due** (Rs 35.6 lakh "open" all-time; Rs 730 collected in 60 days). Payment check = 1 NKP only. Receipts in Labmate are day totals, not per patient; the bill's own receipt / balance columns are the per-patient money.
6. **Ref. No (`Oth_refno`)** carries the IPD number for Ayushman / IPD cash / TPA in a dozen spellings (IPD-, IPD NO, IPDN …), and for **DTH OPD the DTH receipt number** (R-, RNO — unique per visit, 4 digits). 5 IPD numbers in 60 days sat under two companies (cash → scheme mid-stay). Stays are short (median 5 days).
7. **Req. No** = the booking-slip box (typed since 08-Dec). **The clinic ID** rides in the name, in brackets or bare at the end (463 patients).
8. **The activity log (`Lab_moniter`)** holds ~4.5 months (today from 28-Jul); 13 action codes (A new bill · M modified · P printed · DP reprint, to be confirmed · D deleted · RA/DR receipt added/deleted · SR, MR, BR, RM, RD, RC unconfirmed). "Money changed after entry" is normal (A then M); the signal is an **edit after the first print** (79 in 60 days). Reporting = printing (0 min apart).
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

| Screen | Latest | State |
|---|---|---|
| **The journey** — one page, 18 frames: the journey, the keys / checks / report times card, reception (Samples · DTH → OPD · DTH → Ayushman · Reports · Slip books · Estimate), the lab by due time, Dr Bhawna's desk + PS, the owner's check page, the next-steps board (home collection · WhatsApp reports · reminders), the DTH staff, the centre staff, the collector's job, Rates — finalise | **v6 (v6.12), 13-Dec 20:41 — his word "all seems sorted out now"** | **the specification for the build** (the plan §2, kits 1–11); the sticky note n3 = every ruling with its time |
| The lab staff app (Subah + discharge) | v3.1 | **built, live** (S1198) — the pending list is rebuilt by kit 3 |
| The discharge register | v1 | **built, live** (S1194) |
| The masters page | v2 | **built, live** (S1201) — reworked by kit 5 (Rates — finalise, on the v6 page) |
| His day page (K6) | v1 | not built; his check page (v6) comes first |
| Dr Bhawna's "Report texts" (GBP) | — | to be drawn (S668_INUSE_TESTS §5) |
| The monitor (logins) | — | to be drawn after the 2-minute push |

```
https://claude.ai/artifact/46e4jNkwzZgwp2d2vVcKPW
```
*(the journey — one page "v6 — the journey (13-Dec rulings)"; the v1 and v5 pages were deleted at S691 on his word, the version history keeps them)*
```
https://claude.ai/artifact/YCjGkuJFwXMnkjqmbk9Wdx
```
*(the staff app v3.1 — built)*
```
https://claude.ai/artifact/9sDniSV5KBFLSwdNs7QqeJ
```
*(the discharge register — built)*
```
https://claude.ai/artifact/YZL5vc8bP1K15BTm2Gbmut
```
*(the masters page v2 — built)*
```
https://claude.ai/artifact/F8QX3MEXtcGJkHV7og8tUu
```
*(his day page — K6, not built)*

## 6 · THE PLAN AHEAD — `S691_NK_JOURNEY_BUILD_PLAN_v1.md` (Opus sessions; kit numbers from the board at each session)

1. **Install 1 = kits 1–4 (session 692):** `LAB_JOURNEY_SERVER` (tables `lab_sample` · `lab_event` · `lab_match` · `staff_balance`; the matcher after each copy; due times from `tat_master`; alerts) → `LAB_JOURNEY_RECEPTION` (Samples · Reports · Slip books; replaces `/finance/lab/aaya`; logins shivani · alisha · shavez; the portal tile — the parent's, a PLANNED line) → `LAB_JOURNEY_LAB` (the pending list by due time) → `LAB_JOURNEY_DESK` (Dr Bhawna's desk & alerts, PS, his check page replacing `/finance/lab/slips`). Live on his word (A-D265).
2. **Kit 5 `LAB_RATES_FINALISE`** — the masters page reworked to the in-use list (232 · 15 · the 4 duplicate families): Labmate · walk-in card · website, Pick or type, bulk rules; outputs re-made on every decision — the Estimate rate table (card = DTH), the website vendor's list, the engineer's list for Labmate; the NK packages and the MKA sets on their tab. **His picks make the Estimate operational.**
3. **Kit 6 `LAB_ESTIMATE`** — MKA sets · often together · search · the package accordion · fasting · report time · when (now · tomorrow · a date · home collection) · Print A5 · into booking.
4. **Kits 7 · 9 · 8** — home collection (the collector's job screen) · the centre staff's app (balance account, Home tab) · the DTH lab staff's app.
5. **Kits 10 · 11** — reports on WhatsApp from Labmate's PDF export (the parent's `/root/wa/`, a PLANNED line; the lab PC agent job on his word) · the reminder store (schema only).
6. **Alongside:** the DTH server door + the laptop's 15-minute copies (A-D288) · the 2-minute push + the curated monitor (D1356) · the parent's and the Scan App's door asks (one read-only door in kit 1) · Dr Bhawna's Report texts · K6 · K7 · K9 · retire `Clinic Data Archive\ToDTH` / `\FromDTH`.

**Needed from him, one line each when the kit comes:** the rates picks (5) · the contents of RAM · PP3 · A1 plus · VBHP and the missing package rates (6) · who gets a login at DTH and the centres, the collectors' names (7–9) · where Labmate writes its PDF export, his word for the agent job (10). **Waiting on others:** Labmate's reply on the 13 log codes · his authority-checklist screenshot.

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
| Runbook §2N · the History Archive §S657–S666 · the Fault Register §7.400–7.407 | the live state, the closes, the faults |
| Jobs: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S668\study\` | the read-only job templates and their July-copy logs |

*NK_PATHOLOGY_BOOK v3 · S691 · 13-Dec-2026 ~20:5x IST · the NK Pathology chat (v2: S672, 13-Dec; v1: S668, 10-Dec).*
