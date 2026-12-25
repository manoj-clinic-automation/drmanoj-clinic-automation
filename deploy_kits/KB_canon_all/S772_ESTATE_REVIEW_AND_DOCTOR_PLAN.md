# THE CLINIC DOCTOR — THE ESTATE REVIEW AND THE PLAN (S772, the parent, FABLE, 25-Dec-2026)

*Read-only. Built from the 25-Dec code bundle (653 files, crontab and unit state captured 01:35 IST), the canon at the S767 close, the live pages read from his login this afternoon, and the Monday audit of 21-Dec. Nothing was built or changed in this session (D1659, his order of 13:10).*

## 1 · The finding in one paragraph

The estate already has most of a doctor — it is just not one doctor. Eleven separate watchers were built one fault at a time over four months (§3): the 5-minute self-repair of the web services (`clinic-doctor --auto`, S578), the certificates doctor (S983), the attendance doctor and silence watch, the 55 freshness legs, the job pulse, the data doctor, the phone check, the self-heal, the escalations, and now the error watch (S1616). Each is sound on its own; none sees the others; four write their own status files that no page reads; and the gaps between them are exactly where the last three hidden faults lived (the petrol 405 for six days, the two lab 500s for ten days, the slip-book audit blind since 15-Dec). The plan (§6) does not add a twelfth watcher. It puts ONE findings table and ONE card over the eleven, fills the four gaps that are blind today (§4), and only then widens.

## 2 · The map — every running part

### 2.1 The server (`followup.dr-manoj.in`, srv1746119, AlmaLinux + CyberPanel/LiteSpeed)

| part | what runs | how it is served | owner |
|---|---|---|---|
| **finance app** | `/root/finance/finance_app.py` + 74 mounted modules; **976 routes** (`/finance/*`, `/api/*`, `/page/*`) — slips, day check, money, packs, GST, tax, console, aaj kaam, OT, physio, the pharmacy pages (Darpan, Amir, orders, stock), the lab pages (`/finance/lab/*`, NK's) | `clinic-finance.service`, gunicorn 2 workers :8106, access log `/root/finance/access.log` | parent (clinic), Sanjeevni (pharmacy modules), NK (lab_*) |
| **portal** | `/root/portal/portal.py` + modules; **195 routes** — tiles, grants, inbox, call console, phones, homes | `clinic-portal.service`, gunicorn :8099 | parent |
| **asset app** | `/root/assetapp/asset_register.py` + modules; **78 routes** — `/scanapp/*`, `/rm/*`, `/bills`, `/assets`, OT store, renewals | `assetapp.service`, gunicorn :8030 | Scan App |
| **staff register / ledger** | `staff_register.py` 65 routes; `staff_ledger.py` 33 routes | `staff-register.service`, `staff-ledger.service` | parent |
| **attendance** | `attlistener_v2.py` (:8041, the biometric machine's door), `att_dashboard.py` (:8042) | two services | parent |
| **WhatsApp / calls** | `wa_receiver` :8095, `wa_send_api` :8096, `followup_receiver` :8100, `call_api` :8097, `call_hook_capture` :8098, `ring_hook`, `call-pipeline` worker | seven services | parent |
| **timers (systemd)** | watchman every 5 min (`clinic-watchdog`, with `clinic-doctor --auto` as its ExecStartPre), health mail 08:00, follow-up push, cert watch, call recording archive, call transcription | 6 timers | parent |
| **cron** | **~150 lines** (the bundle's 01:35 capture; S1606's 10:20/19:20 and S1616's 06:40 lines came later today): the Marg feeds every 5 min, Docterz pickup, the spine, the order jobs, the lab reader every 2 min, the lab journey tick, backups 01:05–02:50, drills Sun 02:10–02:35, the day pushes | root's crontab | all four |
| **not ours, same box** | CyberPanel's own 17 cron lines; `rxguard`, `gutlog`, `fitlog`, `family-*` (his other sites: rx, health) | enabled units not carried by the bundle | parent (knows of them; the doctor restarts only ours) |

**Switches:** `/root/finance/_off/ALL_OFF` (most clinic jobs), `/root/marg_ingest/OFF`, `/root/followup_tracker/OFF`, `/root/labdata/_off/{READER,K2,STATE,PUSH,STAFF_FAST}_OFF`, `/root/deploy/_off/DOCTOR_AUTO_OFF`, `/root/finance/_off/S1404_PUSH`.

### 2.2 Off the server

| part | what | how it is watched today |
|---|---|---|
| **manojz** (his PC) | the nightly at 03:10 (`D:\Downloads\_kbtools`: rebuild, maintenance, canon sums, unread lists, PC state backup, VM disk check, kit archive); the Docterz exports road (`docterz_direct.py`, S1550) | the day page (first open of the day); freshness leg "clinic PC still sending" (1 h) |
| **reception PC** | its agent (jobs signed through the server door, S961/S1030; the X-ray register, scans) | freshness leg "follow-up files arriving from the clinic PC" (50 h); reader_watch every 5 min |
| **medical PC** | Marg capture + `D:\SendToClinic` agent + margsync pushers (Task Scheduler) | freshness legs "Marg stock feed / purchase feed" (30 h), "Sale bills from Marg" (50 h); export_watch 10:45 |
| **lab PC** | agent S655, Drive `FromLab`, Labmate reader | lab_reader every 2 min; legs "lab journey tick" (0.5 h); the 08:00 health mail's lab lines (S1560) |
| **DTH laptop** | heartbeat | leg "DTH laptop heartbeat" (50 h) |
| **the two reception phones** (MacroDroid) | bank SMS, the supplier/patient WhatsApp road, the 10:00 check message, nightly set-up copy (S1551–S1555) | phone_check daily; `/finance/pcs` page; leg "WhatsApp from patients arriving" (30 h) |
| **the lab mobile, his Fold** | lab pushes; his own publish from Termius | the lab staff push (keys msgdead) |
| **Apps Scripts** (his Google account) | Inbox Janitor `Code.gs` (renewal nag, monthly digest), the SMS log, `Clinic_Portal_Watcher.gs`, the weekly comparison | legs "Apps Script weekly comparison" (200 h), "Google monthly mail" (50 h); mails read by `google_mail_read` 10:23 |
| **the other sites** | attendance.dr-manoj.in, assets.dr-manoj.in, health / rx (his), drmanojagarwal.com (WordPress) | the watchman (nine services), cert_doctor hourly (every LiteSpeed vhost) |
| **backups** | finance.db local 01:05 + Drive 01:40; state bundle 01:50; code bundle 01:35; sheets pull 01:45; assetapp 02:30; petty 02:40; payment records 02:20; health mirror 02:30 | 10 freshness legs (26 h); the health mail's BACKUP COPIES line |
| **drills** | restore drills Sunday 02:10 (db), 02:20 (code), 02:35 (state) | 3 legs (200 h) |

## 3 · The watchers that already exist (the doctor's eleven limbs)

| # | watcher | cadence | looks at | repairs by itself | tells whom | where its result goes |
|---|---|---|---|---|---|---|
| 1 | **`clinic-doctor --auto`** (S578, D734) | every 5 min, before the watchman | the machine, every clinic web service, LiteSpeed, end to end | restarts a down part, **at most once per part per hour**; leaves a deliberately stopped part alone; off-switch `DOCTOR_AUTO_OFF` | his phone only when it fixed / could not fix | `/root/deploy/clinic_doctor_status.json` (read by phone_check only) |
| 2 | **the watchman** (`clinic_watchdog`) | every 5 min | the nine always-on services | none (read-only) | ntfy / mail on a failure | `/root/wa/watchdog.log` → the 08:00 health mail |
| 3 | **the health mail** | 08:00 daily | services, heartbeats, disk, backup copies, the lab lines, the 55 legs' summary | none | him (ntfy one line + Gmail) | mail only |
| 4 | **freshness** (S230; 55 legs, 1 parked) | hourly 09–23 + 08:05 shout | the age of every feed, backup, drill, device road | none | shouts on a STALE leg | `/finance/freshness`, `freshness.json` (in the bundle → the day page) |
| 5 | **job pulse** (S279) | hourly :17 | 135 cron/timer jobs: when was each last alive (log mtime) | none | **nobody** — no page or mail reads `job_pulse.json` | the file only |
| 6 | **cert doctor** (S983) | hourly :41 | every LiteSpeed vhost's served certificate | renews / re-lands / restarts, each once a night | the doctor's status file | `cert_doctor.log` |
| 7 | **attendance**: `att_doctor --cron` 14:00, `att_silence_watch` every 5 min | daily / 5 min | listener, firewall, punch freshness, the machine's last contact | `att_doctor --fix` only by hand | mail / ntfy | own logs |
| 8 | **data doctor** (S1085) | nightly 00:20 | the pharmacy estate agrees with itself (spine, stock, names, orders) | none | **nobody by page** — "its report reaches Claude with the nightly copy" | two tables in finance.db |
| 9 | **phone check** (S909) | daily 10:00 | the reception phone's WhatsApp road end to end | runs clinic-doctor once, re-queues once | the owner's card | `phone_check.log`, the Clinic PCs & phones page |
| 10 | **self-heal** (S218) + **escalate** (S1264) + **owner notice** (S702) | 30 min / 5 min / 5 min | stuck money records; staff cards unanswered; Marg work done or missing | re-runs the original rule; pushes | him and staff | finance.db tables, his console |
| 11 | **error watch** (S1616, installed 12:42 today) | nightly 06:40 | the access logs: 405 / POST 404 / 400 / 413 / 5xx by page | none | ntfy on a NEW page+code | `/finance/packs/errors`, `logs/error_watch.json` |

Plus the day page on manojz (the nightly's five reports, the canon gate, the pins, the bundle, the SSD, the loose files) and the Monday auditor (read-only, weekly, AF numbers).

**What this list shows.** Repair exists for exactly three things: a down web service (1), a certificate (6), a failed phone road (9). Everything else only reports. Three witnesses (5, 8, and 1's status) are written to files that no page and no mail reads. Nothing joins them: a 500 seen by (11), a stale leg in (4) and a restart by (1) are three unrelated lines in three places, and none of them becomes a finding with a state.

## 4 · What proves each part is alive today — and what is blind

**Read live at 13:35 IST from his login (whoami manoj):** `/finance/healthz` ok (242 days) · `/scanapp/healthz` ok · the portal home (13 tile groups) · freshness **55 legs, 55 OK, 0 stale** (collector 13:35) · attendance.dr-manoj.in up (9 present, 2 not punched) · assets.dr-manoj.in ok · health / rx reach their sign-in · the website up · the plan card 17 of 20 (p16 waiting on his eye, p15 and p17 next).

| part | proof of life today | blind today |
|---|---|---|
| the web services | watchman + self-repair every 5 min; healthz doors | a page that **answers** but wrongly (a 500 on one route, a form posting to a dead address) was invisible until S1616; S1616 sees it the **next morning**, not when staff hit it |
| the finance app's own errors | S1616 counts 5xx by address from the access log | **the cause**: nothing reads the gunicorn error log (the journal). The two lab 500s have been counted ten days; their tracebacks have never been read by anyone |
| staff refusals (400) | S1616 counts them | a designed Hindi refusal and a crash caught by `except Exception` look the same (the app does not log which message a 400 carried) |
| cron and timer jobs | freshness (55 legs, the feeds) · job pulse (135 jobs) | **job pulse is read by nobody** — at 01:17 today it held 27 of 135 jobs not ALIVE (15 SILENT, 6 LATE, 5 EMPTY, 1 NO TRACE), most of them jobs that only write when something happens, so the witness cannot tell quiet from dead (`cert_doctor.cron.log` empty since 29-Nov; `pack_edit`, `pack_newname`, `wa_ladder*` logs empty for weeks) |
| the pharmacy data | data doctor nightly (G1–G…, order agree, names) | **read by nobody by page** — its two tables are read "with the nightly copy" |
| the self-repair's own record | `clinic_doctor_status.json` | read only by phone_check; not on any page; its restarts reach his phone only |
| the PC agents (reception, medical, lab) | the feeds they carry (legs 30–50 h); reader_watch 5 min; the lab reader 2 min | the agent itself: a PC that is on but whose agent died looks like a quiet day for up to 50 h; the DTH laptop has a heartbeat (S1560), the three PCs do not |
| the two reception phones, the lab mobile | phone_check 10:00 (one message, one phone); `lab_msg` writes `seen` on each poll; nightly set-up copy (S1551) | the second phone's road; MacroDroid itself (a macro off = silence until 10:00 next day); nobody turns `lab_msg`'s `seen` into a leg |
| manojz's nightly | the day page, when a session opens | the server knows nothing of manojz; a night the PC slept is found by the next open, not told |
| the Apps Scripts | legs "weekly comparison" (200 h), "Google monthly mail" (50 h); `google_mail_read` daily | the Janitor's other mails (renewal nag, the monthly digest, the portal watcher) have no expected-arrival check |
| the other sites | the watchman (nine services), cert doctor hourly | content: health / rx / the website answer 200 from LiteSpeed even if the app behind is wrong |
| backups and drills | 10 legs + 3 drill legs; the health mail's BACKUP COPIES line | the six `s1479.conf` drop-ins (F-2331) and `/etc/systemd/system/*.d/` are in no backup; the six money-road files are in no repository (AF-51) |

## 5 · The faults known today

### 5.1 The S1616 look-back (30 days to 25-Dec 12:42; 77 lines, 39 addresses) — read whole and triaged

| kind | lines | reading |
|---|---|---|
| **500 — real code errors** | 7 addresses, 18 hits | **still live:** `POST /finance/lab/subah/api` ×5 (15–21 Dec, `lab_staff.py` — NK's; tracebacks unread) · `GET /finance/api/lab/msg/next` ×2 (23–24 Dec, `lab_msg.py`, the lab mobile's poll). **Not seen since 18-Dec (likely fixed by later kits, to be confirmed in D3):** `POST /finance/slips/api/lab-noid` ×4 (15–18 Dec, the parent's), `POST /finance/lab/j/api` ×3 (17–18 Dec, NK), `GET /finance/darpan/kal/api/order` ×1 (18-Dec, Sanjeevni), `GET /finance/packs/api/checklist` ×2 and `GET /finance/porders/api/reception_card` ×1 (16-Dec 13:30, inside a restart burst). |
| **503 — service down for seconds** | 24 addresses, 65 hits | three bursts — 16-Dec 13:30 and 17:00, 18-Dec 14:05 (installs / restarts: 8–12 pages at once for a few seconds) — plus `marg-file` 503 ×12 = "database busy, PC retries" (designed), `supplier-msg/next` 503 ×4 (same design), one `healthz` 503 at 05:34 20-Dec. Not faults; the doctor should **know a restart happened** and not count its 503s as faults. |
| **405 on a staff save** | 1 address, 41 hits | the petrol page (F-2428) — fixed by S1613 at 11:45 today. |
| **405 — GET on a POST-only address** | 23 addresses, ~35 hits | two batches: 19-Dec 00:08–01:56 and 20-Dec 04:53 (eleven `/scanapp/*` addresses in 8 seconds) — a crawler or a walk, not staff. Also `lab/jobs/result`, `lab/snap/status`, `ot/store/count/one` ×3, `users/passwd`: all POST-only in the code; a probe or a re-opened address. Split by the next kit (S1616's own note). |
| **400 — designed refusals** | 11 addresses, 98 hits | `lab/j/api` ×25, `lab/c/api` ×31, `api/lab/phone/put` ×16, `lab/register/do`, `checks/api/answer` ×11, `phone/copy/put` ×4 … — Hindi refusals the page shows (`_bad()`); not faults, but **unprovable** until the app logs the message it carried. `packs/tax/api/upload` ×3 at 09:40 today = his first zip tries before S1610 was installed (10:09). |
| **404 on a save** | 1 address | `supplier-msg/done` ×2 = `no_such_message` (designed). |

### 5.2 Carried faults that the doctor plan absorbs

- **F-2427** (the two lab 500s) — the parent's now; D3.
- **F-2365 / AF-50** (the slip-book gap check blind since the OPD book recycled its numbers on 15-Dec) — the clinic's one witness for a missing slip is silent for the whole new book. **This is the most serious open fault in the estate** and it is not a crash: no watcher can see it. D3b.
- **AF-51** (six money-road files + `finance_app.py` in no repository) and **F-2331** (systemd drop-ins in no backup) — the doctor's own backup check must cover both. D8.
- **F-2227 / F-2354** (the finance app's ten-minute stall; worst 7.9 s) — a slowness leg (p12 watched to 27-Dec). D8.
- **F-2340** (`staff_ledger --selftest` fails from December by its own date arithmetic) — a self-test nobody runs is the pattern the doctor exists for. D8.
- **F-2387 / F-2379** (the reception phone's one-phone rule; the surgery pages' Call button) — feature faults, the parent's own backlog, not the doctor's.
- **F-2426** (`lab_critical.far()` cannot flag a value with no printed range) — NK's feature; NK's S771.
- The Monday audit's open asks: AF-42's `return_flagged` 19 (no reader), AF-40 (owner-parked), AF-41 (approvals 3 days, cadence) — folded into the deep reviews.

## 6 · THE PLAN — dated, stepwise, each step FABLE or OPUS

**The principle (his words):** a loop of automatic resolution as far as possible; detection and escalation only when needed; one place; comprehensive. **The decision:** no new watcher engine. ONE findings table in `finance.db` (`doctor_finding`: id · check · first seen · last seen · severity S1/S2/S3 · state open / treated / fixed / accepted · evidence without patient data · kit), fed by the eleven watchers through small adapters, shown on ONE "Doctor" card on his Command console (the plan card's machinery: `cleanup_plan.py`'s tables, a second card drawn by the same `plan.js` with its own project rows), with the escalation ladder from NK's proposal. The card's lines are what he sees; the rest never reaches him unless staff are blocked.

| step | date | model | what | done when |
|---|---|---|---|---|
| **D0** | 25-Dec | **F** | this review; the other projects told; his copy block | this paper in the project; board messages posted |
| **D1** | 26-Dec | **F** | **the Doctor card's mock-up** (one canvas: open findings newest first with severity and state; "treated by itself" folded; "needs you" on top; the plan's steps below, as the clean-up card) — for his FINAL | his FINAL on the canvas |
| **D2** | 26-Dec | **O** | **the cause reader + the refusal log** (stage 1d): `error_watch.py` also reads the journal of `clinic-finance`, `clinic-portal`, `assetapp`, `staff-register` (`journalctl -u … --since`) and keeps each traceback's last frame by address; the apps' `_bad()` helpers (lab_staff, lab_journey_web, lab_register, lab_pay, check_screens, phone_rec/copy) write one line `refused <addr> <message>` to a refusal log, so a 400 with a logged message is **designed**, one without is a **crash**. The page and the ntfy line say which. | the two lab 500s show their traceback on `/finance/packs/errors` |
| **D3** | 27-Dec | **O** | **fix the two lab 500s** (F-2427) from D2's tracebacks — NK's files under PLANNED lines; confirm the five older 500 addresses are gone from the code (slips lab-noid, lab/j/api, darpan kal/order, packs checklist, porders reception_card) | 0 lines of 500 in the next look-back; F-2427 CLOSED |
| **D3b** | 27-Dec | **O** | **AF-50 / F-2365**: bound `slip_lookup.book_check`'s `seen` to the book's own day-span (S1430's `_runs`); walk with a recycled range | the skipped list red on a made-up skip in the new book |
| **D4** | 28-Dec | **F** | **one standard for checks** — `CLINIC_DOCTOR_PROTOCOL_v1.md` into canon (short: the check shape, the finding shape, S1/S2/S3, the ladder, the allow-list, the rule that a kit's close names its check); OPEN_ROUTINE v1.3: "read the doctor's open findings for this project first"; CLOSE_ROUTINE v1.1: "the close names the check the kit brought" | in canon, manifest CURRENT; `doctor_v1_ready` on the board |
| **D5** | 28-Dec | **O** | **the findings table + the card** (from D1's FINAL): `doctor_finding` + `doctor_core.py` (open / touch / close / treat); adapters from the eleven: freshness STALE → finding; S1616 new line → finding; `clinic-doctor --auto` restart → finding "treated"; cert doctor DUE → finding; att silence → finding; phone_check FAILED → finding; data doctor red counts → finding (one per rule); job pulse (see D8) ; a finding that clears closes itself on the next run; the card on his console; the morning line | the card live on his console; the first findings on it |
| **D6** | 29-Dec | **O** | **the nightly crawl** (stage 1a): every staff page of every login walked read-only from the box (Flask test client with a doctor-only token, or the doctor's own session): every link answers, every form's action accepts its method (`OPTIONS`), every JS address exists — S1616's one-time static sweep made nightly, **through the page's own form or JS address** (F-2428); a break = finding S1 if a staff login reaches it today | the crawl's first night 0 findings |
| **D7** | 30-Dec | **O** | **the escalation ladder + the safe fixes** (stage 1b–c): S1 (a staff page broken today, a critical value road dead, a backup missing) → his phone once + the card; S2 → the card and the morning line; S3 → the weekly line. Self-fixes on the allow-list only: restart a part at most once an hour (exists); re-run a cron job that missed its slot once; re-send a queued message once; a refused staff save → the common frame (`home_frame.py`'s fetch) keeps the entry on the phone, shows a Hindi line, replays it when the address answers again; a too-big upload → a Hindi hint. Every self-fix writes its own "treated" finding. | a rehearsal: a part killed, a form's address broken — each found, treated or escalated as the ladder says |
| **D8** | 31-Dec – 2-Jan | **O** | **widen to every system** (stage 6): (a) job pulse made honest — every clinic job stamps a run file at its end (`/root/finance/pulse/<job>`), allowed windows from the schedule, → findings; (b) the three PC agents and the DTH laptop: a heartbeat each (reception has a door; medical and lab get one) → legs; (c) the phones: `lab_msg` `seen` and the second reception phone → legs; (d) the Apps Script mails: an expected-mail list for `google_mail_read` → a finding when one is late; (e) the other sites: one content check each (a known word on health / rx / assets / attendance / the website) in the watchman; (f) the backup check covers `/etc/systemd/system/*.d/` (F-2331) and the repository's copy of each live file (AF-51); (g) the slowness leg (F-2227); (h) manojz: the nightly's five reports' times pushed to a server door each morning → a finding when the PC's night was missed; (i) `staff_ledger --selftest` nightly (F-2340 fixed first) | each system has at least one check on the card |
| **D9** | 3–5 Jan | **F** then **O** | **deep review — NK Pathology first** (the S770 scope: the map, read-only checks of Labmate ↔ reception entries, critical value ↔ alert ↔ acknowledged, reports handed over, slip numbers continuous, the 06:00 report; the code read whole — `lab_bhawna_pages` 15 patches since read whole, `lab_activity` 7, `lab_collect` 6, `lab_master` 5; every lab login walked at 390 and 840 px; edge tests) → findings → fix batches of 3–5 (O), NK told under PLANNED lines | every finding has a state |
| **D10** | 6–8 Jan | **F** then **O** | **deep review — Sanjeevni** (Marg capture, the spine against Marg, the order rules, Darpan's and Amir's screens, the medical PC) | same |
| **D11** | 9–10 Jan | **F** then **O** | **deep review — the Scan App** (the reader, renewals, the asset register, `scanner_widget.js` on seven surfaces, the OT store) | same |
| **D12** | 11–13 Jan | **F** then **O** | **deep review — the parent** (slips and the day check, money, packs, the portal, the phones, the console; AF-42's returns) | same |
| **D13** | standing | all | **no build is finished without its check**: the close names the check line the kit brought (CLOSE_ROUTINE v1.1, D4); the Monday auditor reads the findings table; a quarterly cold read by Fable | — |

**His part, in order:** (1) his FINAL on the Doctor card's canvas (D1); (2) `publish S####` after each Opus kit; (3) nothing else — the doctor tells him only what needs him.

**Where the steps live:** in this paper until the card is built (D5); then written to the card's data (`plan_step` rows, project `doctor`) and worked from there, one at a time, on the model each names.

## 7 · Rules carried into the plan

- A walk posts through the page's own form or JS address, never straight to the route (F-2428).
- A rehearsal's red case goes red for the reason it names (F-2430).
- A 400 with a message the page shows is a designed refusal; the watch must be told which (S767 lesson 3 → D2).
- The doctor restarts only the clinic's own parts; never his personal sites' services, never LiteSpeed for the website alone (S578's rule stands).
- A check is read-only: it never writes Labmate, Marg or Docterz, and never a patient record.
- No patient name, number or ID in a finding's evidence (last-4 only), in canon or in the repository.
- Numbers from the board only; a fix in another project's file goes under a PLANNED line and is told at the close.

*S772 · the parent · Fable 5.1 · 25-Dec-2026 · read-only · the next parent session starts at D1 (Fable: the mock-up) and D2 (Opus: the cause reader) — D1 first if he is present, D2 if he is not.*
