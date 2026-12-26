# D10 — THE SANJEEVNI DEEP REVIEW: what can break silently in the pharmacy lanes

*The parent · S791 · Fable 5.1 · 26-Dec-2026, 13:0x–13:5x IST · read-only; nothing built, nothing run on the box. Under D1659 (all doctor work is the parent's). Evidence: the 26-Dec 01:35 code bundle (`/root/finance/*`, `/root/finance/spine/`, `/root/marg_ingest/`, `crontab.txt`, `freshness.json`), the 26-Dec 03:25 database copy read in the device VM (D656), manojz's own files under `D:\Downloads\margsync\` (the pull facts, the watchdog log, the medical PC's heartbeat as it reached manojz at 12:51 today), the Sanjeevni Book v1.161 (§2, §4A, §11, §15AA.2, §15AI.1), and seven of the live app's read-only doors opened from his login at 13:0x (whoami manoj).*

## 0 · The answer in six lines

1. **The Marg lanes are healthy today and watched.** Every trading day up to 25-Dec has a sale report and the server has it (manojz's picture 12:52); the medical PC's agent is up to date, alive, 2 captures today, its Marg backup 0.5 day old and complete offsite; leg B pulled at 12:52 with rc 0 on all four steps; the spine built 23:52 with its gate 13/13 green; eight freshness legs cover the feeds, the spine and Amir's exports; `export_watch`, `reports_watch` and `data_doctor` judge the day's work and the owner is told. **No S1 anywhere in the pharmacy.**
2. **What is NOT on the Doctor card is money that waits for a person.** The Sanjeevni bank card has said since **12-Nov** that the bank received **₹3,50,000** for which the books have no deposit (44 days, no reminder, no finding); and three days' counter cash (22, 23, 25-Dec, ₹37,520 expected) stand **unlogged** on the owner's own pending door. Both are shown on pages he must open; neither reaches the card or the morning line. (§3 A, B.)
3. **Two watchers of the pharmacy talk to him directly, outside the card** — `owner_notice` (the medical PC silent / back; a purchase report's hand-change) and `order_day_watch` (an order day with nothing recorded) push to his phone and write no finding. Under the protocol (§3–§4) they become checks, so a silence or a lost push is still seen. (§3 C.)
4. **The spine's own compare writes four things nobody judges:** `stock = Marg EXCEPT 35 items` (17 on 3-Nov, F-1104 open — the number has doubled and no page says so); **47 MRP facts off from Marg's MRP by more than ₹0.50, several by exactly ×10** (V FER 500 live 55.30 / Marg 553.0; LINTIDE 52.60 / 526.03) — a pack-vs-unit scaling that any page valuing stock or a loss at "live price" would carry; a day whose sale-line count differs (03-Nov); and `marg_shadow`'s verdict "differs 151 of 374" against a 03-Sep baseline, run twice a day since September, read by nobody. (§3 D, E.)
5. **The once-only key is not on the pharmacy's money doors yet** (S1659's `cover()` is in; the Sanjeevni message of S788 named a wrong example address — the real doors are listed in §3 F). A staff double-press on a day entry, a voucher, a pay-verify or a returns slip can still write twice until Sanjeevni's own small kit covers them.
6. **The order lane is in its planned state:** `order_rules.py` ticks 05:30 and every 10 min 9–20; the nightly `data_doctor` shows three clean nights (24, 25, 26-Dec: 0 red; FAMILY_ORDER amber only) → **S1603_ORDER_RULES_CLEAN's own gate opens on the 27-Dec morning run** as its installer requires. Nothing in this review asks it to wait.

**Confidence:** high on the map and on what is measured (every figure above is read from a file or a door and dated); medium on D (the MRP ×10) until the Opus session reads `spine_compare.py`'s MRP join and three of the 47 items whole; the money items (A, B) are facts on his own pages — his word decides what they mean.

## 1 · The map — every running part of the pharmacy

### 1.1 The machines and the feeds

| part | where | what it does | how often | watched by |
|---|---|---|---|---|
| **Marg** (the counter) | the medical PC | the books: bills, purchases, closing stock, exports | all day | — |
| **medical agent** `S823.1` (`S499_medical_agent.py`, `marg_watch.py` afcc3fd9, `marg_push.py` 3f5ed144) | the medical PC, `D:\SendToClinic\` | captures every Marg export at write time (md5-dedup), **pushes it direct to the one door** (leg A), beats every 5 min (`MEDICAL waiting=n` → `/root/marg_ingest/medical_seen.json`), backs Marg up hourly to the stick and Drive `MargBackups`, self-updates from Drive `ToMedical\_kit` by an md5 allow-list | continuous | its heartbeat file (manojz copies it); **`owner_notice.medical_off/back`** (his phone, not the card); **no freshness leg, no doctor check** |
| **manojz pull** (`D:\Downloads\margsync\MargPull\`: `marg_gate.py`, `marg_router.py`, `marg_report.py`, `pipeline_status.py`, `push_sale_bills.py`, `push_snapshot` / `push_expected` / `push_purchases`) | manojz, Task Scheduler | leg B: pulls the PC's spool over Tailscale SMB every 10 min → routes → `MargArchive\` + `index.csv` → the outbox → **`/finance/api/marg-push` (sale lines), `/finance/purchase/api/push` (sale bills, purchases), `/finance/stock/api/snapshot` (closing stock + the computed figure)** | every 10 min; the watchdog every 15 | `_pull_facts.txt`, `MARG_PICTURE.txt`, the watchdog log; the server legs *Sale bills from Marg*, *Marg purchase feed*, *Marg stock feed* |
| **Drive collector** `marg_ingest.py` (leg C) | server, cron `*/5` | reads manojz's Drive mirror with the service account → the one door; de-dups against leg A | every 5 min | the `jobs` check (ran / exit); `last_run.json` (660 listed, 0 new, 0 failed at 01:32) |
| **the one door** `marg_take.py` / `marg_door.py` | server | md5 → router → TAKEN / ALREADY / REFUSED / BUSY; sale reports parsed to PHI-free `mi_sale_line` and deleted; other types kept under `/root/marg_ingest/archive/`; every file a `mi_file` row; a beat writes `medical_seen.json` | per push | the `errors` check (a 503 'busy' is designed — 8 in 30 days) |
| **`marg_shadow.py`** | server, 23:20 and 06:20 | S240 phase 1b: re-runs the PC's `push_expected` arithmetic on server data from a **03-Sep baseline** → `sh_run`, `shadow_last.json` | twice a day | **nobody** (read by no page, no leg, no check) |
| **the spine** (`spine_build.py` every 10 min 8–23 behind `spine_evidence.py`; `spine_compare.py` 23:55; `spine_cadence.py` */30 + 23:50; `near_expiry.py`; `stock_figure.py witness` 23:58) | `/root/finance/spine/` | one item list from six sources (sale lines, purchase lines, stock feed, rates, salts, diffs); the gate 13/13; `spine_state.json`; `spine_compare_latest.txt` | 10 min / nightly | legs *Marg spine gate*, *Marg spine compare*, *Item spine cadence* (age only — **not the content**) |
| **the order lane** (`order_rules.py tick` 05:30 + */10 9–20; `order_today.py` */5 9–20 Mon–Sat; `order_book.py build` */10 + 00:12; `order_flow_due.py` 07:00 + */5; `order_day_watch.py` 17–19 h; `order_kc.py shadow` 09:12; `carry_close_night` 00:16; `order_rehearsal.py` 23:58) | server | the levels model, the day's proposal, Darpan's edits, the dealer's WhatsApp through `supplier_msg`, the K-C rhythm, the carry | as listed | `jobs` (ran / exit); `messages` (the queue); **`order_day_watch` → his phone, not the card**; `data_doctor` ORDER_AGREE / FAMILY_ORDER nightly |
| **the stock lane** (`stock_watch.py job` 06:30; `stock_record.py` */10; `batch_swap.py` */10 8–21; `expiry_watch.py` */5; `monthly_exports.py` 7–22; `names_learn.py` 00:05 / 18:05; `salts_refresh.py` */10 8–22) | server | the stock of record (D1043), Darpan's counts judged, the piles, expiry, the monthly exports, the names learner | as listed | `jobs`; `pharm_alert` → his console *Needs you* + Darpan / Amir / reception lists (S1185) |
| **the money lane** (`sanjeevni_cash.py`, `hub_cash.py`, `darpan_kal.py`, `darpan_app.py`, `day_resync.py` */30, `bank_sms.py`, `sanjeevni_approvals.py`) | server | Darpan's day (net sale from Marg, UPI from the bank, cash expected), the handover, the owner's receipt log, the bank card (deposits matched to the statement), approvals | per day | the pages; the morning match (the parent's); `export_watch`; **the bank card's 'bad' rows reach no check** |
| **Amir's lane** (`amir_day.py`, `amir_visit.py`, `amir_salts.py`, `export_watch.py` 23:40 / 10:45, `reports_watch.py` 10:00) | server | his steps per visit, the bills waiting, the Marg corrections, the salt list, the day's exports judged against his punch | per visit / daily | leg *Amir export watch*; `reports_watch` → `marg_report_alert` (his phone) |
| **GST** (`gst_draft.py` 10:20 / 19:20 — **the parent's file**; `packs.s1103_daily` 10:00) | server | the quarter's CMP-08 from `sale_bill`; Marg's own report read when uploaded; Hemant told | daily | `jobs`; the quarter card on `/finance/packs/gst` |
| **`data_doctor.py run`** | server, 00:20 | the nightly judge: ORDER_AGREE, FALSE_CARRY, MATCH_AGREE, BILL_NAME_UNSURE, UNSURE_RENAME, FAMILY_ORDER … → `doctor_run` / `doctor_finding` (its own table, S933-era) | nightly | the doctor's **`pharmacy-data`** check (reds) |

**Switches:** `/root/finance/_off/ALL_OFF` (most of the lane's cron lines), `/root/marg_ingest/OFF` (legs C and the shadow), `D:\Downloads\margsync\_off\ALL_OFF.txt` (manojz's senders), `D:\SendToClinic\_off\ALL_OFF.txt` (the medical PC's senders — **capture never stops**), the per-kit `_off/` files named in each kit.

### 1.2 The screens (who opens what)

Darpan: `/finance/darpan/kal/*` (yesterday's cash, the order tab, the counts); Amir: `/finance/amir/*` (his steps, the bills, the salt list); reception: the order screen, the alerts list; the owner: the Sanjeevni hub (`/finance/sanjeevni/*`: Needs you, Cash and Bank, Returns, Marg watch, Expiry), the Purchase pages (`/finance/purchase/*`), Stock (`/finance/stock/*`), the Orders page, the GST card. **Every one answers 200 from his login today** (the doors opened for this review: alerts/line, visit-summary, kal/day, kal/pending, kal/owner, api/bank, bws_line).

### 1.3 The money doors (POST; the once-only key not yet on them)

`/finance/sanjeevni/api/day-entry` and `/day-entry/remove` (`hub_cash.py`) · `/finance/darpan/kal/api/handover`, `/finance/darpan/api/handover`, `/finance/darpan/kal/api/claim-answer` (`darpan_kal.py`, `darpan_app.py`) · `/finance/stock/api/voucher`, `/finance/stock/api/pad/vouchers/<id>/make`, `…/entered`, `/finance/stock/api/pad/commit`, `/pad/decide` (`stock_app.py`) · `/finance/purchase/api/order`, `/finance/purchase/api/pay-verify` (`purchase_app.py`) · `/finance/returns/desk/api/slip`, `/slip/settle`, `/slip/void` (`returns_desk.py`). *(S788's board message gave `/finance/hub/cash/day-entry` as the example — that address does not exist; corrected on the board at this review.)*

## 2 · Step 0 — what was measured (all dated; nothing estimated)

| what | read from | value |
|---|---|---|
| sale reports on the server, business days 10-Nov → 25-Dec | manojz `MARG_PICTURE.txt` 12:52 | 143 verified · **0 days with no export · 0 not on the server** |
| leg B's last pull | `_pull_facts.txt` 12:52 | share seen, SMB, rc 0/0/0/0 |
| the medical PC | its heartbeat as copied to manojz 12:51 | agent S823.1 up to date; watcher ALIVE; 2 captures today (newest 08:26); backup on the stick 0.5 d, offsite COMPLETE (228 files); 29.5 GB free; Ethernet |
| the beat at the door | `medical_seen.json` in the bundle | 01:33 26-Dec, `waiting 0`, first beat 24-Dec 08:42 |
| leg C | `last_run.json` | 01:32: listed 660, new 0, failed 0 |
| `mi_file`, last 10 days | the 03:25 database copy | SALE_BILLWISE 9 · STOCK_CLOSING 15 · PURCHASE_BILLWISE 7 · PURCHASE_ITEMWISE 6 · ORDER_PENDING 3 · ITEM_MASTER 2 · 2 PDFs (captured, "cannot be read into the books", by design) · 4 untyped (20-Dec 12:26) |
| `sale_bill` by day | the copy | 18-Dec 20 / 19-Dec 23 / 21-Dec 26 / 22-Dec 38 / 23-Dec 27 / 24-Dec 15 (₹8,174); **no rows for Sunday 20-Dec**; six Sundays since Oct had 2–5 bills |
| `stock_snapshot` | the copy | as-on 24-12-2026, 396 items, loaded 25-Dec 22:30 by `push_snapshot` |
| the spine | `spine_state.json`, `spine_compare_latest.txt` | built 25-Dec 23:52, gate 13/13; `marg_spine_run` 373: 413 items, 496 names, 1,251 facts, 50 tasks open, 15 unresolved; **EXCEPT 35 items**; **MRP differ 47**; sale-line count differs on 03-Nov; last failure 10-Dec 12:11 |
| `marg_shadow` | `shadow_last.json` | 25-Dec 23:20: baseline 03-09-2026, as-on 24-12, 374 items, same 223, **differ 151, verdict "differs"** |
| `data_doctor` nights | `doctor_run` | 24-Dec: 0 red / 16 amber (MATCH_AGREE 14) · 25-Dec: 0 / 4 (FAMILY_ORDER 1) · 26-Dec: 0 / 4 (FAMILY_ORDER 2) |
| `export_watch` | the copy | 25-Dec Amir punched, **ok**; 22–24-Dec no punch, nothing expected; 21-Dec ok |
| `reports_watch` 'late' alerts since 12-Dec | `marg_report_alert` | 12-12 closing (Fri) · 13-12 sale of 12-12 (Sat) · 16-12 sale + closing of 15-12 (Tue) · 21-12 sale of **20-12 (Sunday)** — all told to him at 10:00 |
| `supplier_msg`, 7 days | the copy | sent: amir_visit 27 · check 9 · order 16 · renewal 1 · xray_film 2; nothing waiting; 8 'skipped' rows from Oct–Nov (terminal) |
| the Doctor card, project sanj | `/finance/console/api/doctor?project=sanj` 12:58 | S1 0 · S2 0 · S3 2 (`marg-file` 503 ×8 and `supplier-msg/next` 503 ×4 — "busy, the PC retries", designed) |
| his pharmacy alerts | `/finance/sanjeevni/alerts/api/line` | `mine_open 0` |
| Amir today | `/finance/amir/day/api/visit-summary` | no visit; left: bills, the two purchase reports, corrections, "Stage C: 1 voucher does not agree with Marg's closing of 25-12" (today's closing is in) |
| Darpan's 25-Dec | `/finance/darpan/kal/api/day` | 24 bills, gross ₹25,434, net ₹24,894, online ₹15,679 (bank, 11 UPI), **cash expected ₹9,118**, filed `submitted` |
| the owner's receipt log | `/finance/darpan/kal/api/pending` | **unlogged 3**: 22-Dec ₹15,238 · 23-Dec ₹13,164 · 25-Dec ₹9,118 (₹37,520); unreceived 0 |
| the owner's items | `/finance/darpan/kal/api/owner` | 2 owed back to Darpan (₹489 of 18-Dec, ₹63 of 08-Dec); 26 days: 24 complete, 1 explained; POS total provisional until the bank at 10:00 |
| the bank card | `/finance/sanjeevni/api/bank` | banked total ₹8,00,000 (4 pool deposits Sep–Oct confirmed); **12-Nov ₹3,50,000 source bank, status `bad`: "the bank received it; the books have no deposit for it"** |
| manojz's watchdog, December | `watchdog_2026-12.log` | `state=ok` 1,551 · `state=unknown` 780 (every :02 / :32 reading, while the :00 / :30 pull is still running) · 2 'woke' |
| the medical PC's refusals at the door, 30 days | the Doctor card | 503 ×8 on `/finance/api/marg-file` (17 → 25-Dec), designed: the database busy, the PC retries |

## 3 · What can break silently — the findings, in order of weight

**A · A bank receipt of ₹3,50,000 with no deposit in the books, 44 days on a card (money).** The Sanjeevni bank card lists it from the statement, status `bad`, since 12-Nov. No reminder, no finding, no morning line. If it was counter cash banked, the unbanked position is overstated by ₹3.5 lakh and Darpan's drawer expectation with it; if it was something else (a transfer, the HUF), the row needs his word once. **Check: `pharm-bank` — a statement deposit the books do not hold, older than 3 days → S2 (the card + the morning line); older than 14 days → S1 is NOT right (nothing is lost, it is a record), so S2 stays with a 'needs you' line.** His one tap on the card closes it.

**B · The owner's receipt log of the counter cash: three days unlogged (₹37,520).** `kal/api/pending` shows them; nothing nudges. By design he logs when he takes the cash; a gap of a week would look the same as a day. **Check: `pharm-cash` — a day `submitted` with cash expected and not logged received after 3 clinic days → S3; after 7 → S2.** Read-only on `darpan_kal`'s own tables; the parent's `doctor_core.py`.

**C · Two watchers push to him outside the card.** `owner_notice.py` (S722: the medical PC silent inside 09:00–20:00 after its first beat; not heard by 11:00; back again; a purchase report's hand-change) and `order_day_watch.py` (an order day with nothing recorded, 17–19 h) send Web Push / ntfy and write no finding. A push that fails, or a day he does not look, leaves no trace; and the lab PC's lesson (D1690) applies here too — the medical PC is off at night. **Check: `medical-pc` — the beat (`medical_seen.json`) older than `owner_notice.medical_quiet_min` inside the window → S2; not heard by 11:00 on a counter day → S2; the heartbeat's backup lines (stick > 2 d, offsite not COMPLETE) → S3; `waiting > 0` for over an hour → S3.** `order_day_watch`'s own row becomes a finding too (its `order_day_watch` table has the row; the check reads it: a recorded-nothing day → S2 the next morning). Both read-only; both the parent's `doctor_core.py`. `owner_notice` keeps pushing — the finding is in addition, as the ladder says, not instead.

**D · The spine's compare writes what nobody judges.** `spine_compare_latest.txt` (nightly) and `spine_state.json` are read only for their age (the legs) and by `marg_billwatch` / `porders` for one line each. Tonight's content: (i) **EXCEPT 35** items where Marg's closing ≠ the spine's carry — 17 on 3-Nov (F-1104 open: real differences, no voucher explains them); the count has doubled and nothing says so; (ii) **MRP: 47 items where the live median-price fact differs from Marg's MRP by more than ₹0.50**, and the examples are off by exactly a factor of ten (V FER 500 55.30 vs 553.0; LINTIDE 145 52.60 vs 526.03; REDIMARD 25 0.10 vs 339.14; CETAPHIL 1.00 vs 2561) — the "(x pack)" scaling or a per-unit fact where a per-pack one was meant. Any page that values a loss pile, a return or an order at the live price fact would carry it; **which pages read `marg_item_fact` prices is the Opus session's first read.** (iii) one day's sale-line counts differ (03-Nov). **Check: `spine-compare` — the EXCEPT count up by more than 10 in 7 days → S3; the MRP-differ count above 10 → S3 with the three worst names; a sale day whose line counts differ → S3; the gate below 13/13 → S2; `last_failure_iso` newer than `last_success_iso` → S2.** Read-only on the two files; the parent's.

**E · `marg_shadow.py` is a dead watcher.** S240 phase 1b (September): the server re-runs the PC's expected-stock arithmetic from a 03-Sep baseline and writes "differs 151 of 374" twice a day; no page, leg or check reads `shadow_last.json` or `sh_run`; the PC's `push_expected` was long ago superseded by the spine and the stock of record (D1043). It costs two runs a day and a stale number that could one day be mistaken for a live one. **Retire it: remove its two cron lines (23:20, 06:20) and leave the module in place (Book §12 residue).** Sanjeevni's cron lines — a PLANNED line, or the Sanjeevni chat's own one-line kit.

**F · The once-only key is not on the pharmacy's money doors.** S1659 (26-Dec) gives `once_save.cover(pattern, marks, owner)`; the doors are listed in §1.3. The parent's S788 message to Sanjeevni named `/finance/hub/cash/day-entry` as the example, which does not exist — the real day-entry door is `/finance/sanjeevni/api/day-entry`. **Sanjeevni's own small kit** (one `cover()` line per door group in each module's mount; the parent builds nothing in its files): `hub_cash` (day-entry, remove), `darpan_kal` (handover, claim-answer), `stock_app` (voucher, pad make / entered / commit / decide), `purchase_app` (order, pay-verify), `returns_desk` (slip, settle, void). The doctor's `once` check then watches them.

**G · The Sunday question.** Six Sundays since October had 2–5 bills; **Sunday 20-Dec has no sale rows at all**, and `reports_watch` told him at 10:00 on Monday that the 20-12 sale report had not come. Either the counter was shut (then the alert was noise) or a Sunday's export never came (then a day's bills are not on the server — the one thing the lane must never let pass). Not decidable from the code or the copy: **one question to Darpan**. Rule for the check (already `reports_watch`'s): a Sunday's missing report stays S3 'ask', never S2, unless the day has bills in a later report's range.

**H · manojz's watchdog cannot see at :02 and :32.** 780 of 2,331 December readings are `state=unknown` — the watchdog runs 2 minutes after the pull starts and reads an unfinished log. Harmless today (the next reading is `ok`), but a stall that begins at :00 is seen 15 minutes later than it could be, and a third of the watchdog's own history is blank. **One line in `MargPull`'s watchdog: when the current pull is running, judge the previous pull's end time.** Sanjeevni's file (manojz tooling under `D:\Downloads\margsync\`); S3.

**I · What the `jobs` check does not see in the order lane.** It sees ran / exit code for every line. It does not see `order_rules.py tick`'s refusals (409 off, 'locked', a row refused) — they go to `order_rules.log` only — nor whether `order_today` pushed on an order day (that is `order_day_watch`, C above). **Measure before building (Opus, on the box, read-only): `grep -c 'locked\|refused' /root/finance/order_rules.log` for the last 14 days; if more than a handful a day, a check `order-tick` (S3) reads the log's last day.** Not built on this review's word alone.

**J · The sale_bill feed has one road.** `sale_bill` rows (Darpan's day, the GST draft, the spine's sale source) come **only from manojz's `push_sale_bills.py`** (leg B); leg A brings the file and its PHI-free lines, not the bills. The freshness leg *Sale bills from Marg* covers a dead manojz — provided its `max_age_h` is under 26 h (the 14.8 h reading today is normal: last night's report). **Read the leg's `max_age_h` in `freshness_legs.json` (Opus, one look); if it is 48 h, set it to 26.** Beyond that, the door already holds the sale lines (`mi_sale_line`): a server-side `sale_bill` builder from them is the real second road — Sanjeevni's, later, not a doctor item.

**K · Designed noise the card already carries.** `marg-file` 503 ×8 and `supplier-msg/next` 503 ×4 are "database busy — the PC retries"; both read as S3 on the card for project sanj. **Accept by rule** (the error watch's DESIGNED class covers a 5xx with the app's words since S1620; these predate it). One line in the parent's rules, no Sanjeevni file.

## 4 · The checks, in the protocol's shape (all read-only; no patient data; red only for a named reason)

| check | reads | S1 | S2 | S3 | owner of the code |
|---|---|---|---|---|---|
| `pharm-bank` | the statement's deposits vs the books' `cash_movement`/deposit rows (as `sanjeevni_cash` matches them) | — | a statement deposit with no book deposit > 3 days (needs you: record or name it) | — | parent (`doctor_core.py`) |
| `pharm-cash` | `darpan_kal`'s day rows: `submitted`, cash expected, the owner's receipt log | — | unlogged > 7 clinic days | unlogged > 3 clinic days | parent |
| `medical-pc` | `/root/marg_ingest/medical_seen.json`; the heartbeat text manojz keeps (or its Drive copy) | — | silent > quiet_min inside 09–20 after the first beat; not heard by 11:00 on a counter day | backup on the stick > 2 d; offsite not COMPLETE; `waiting > 0` for an hour; the agent not up to date | parent |
| `order-day` | `order_day_watch`'s own table | — | an order day recorded nothing (the morning after) | — | parent |
| `spine-compare` | `spine_state.json`, `spine_compare_latest.txt` | — | gate < 13/13; last failure after last success | EXCEPT +10 in 7 d; MRP-differ > 10; a sale day's line counts differ | parent |
| `order-tick` (only if I's measure says so) | `order_rules.log`, last day | — | — | repeated 'locked' / refused lines | parent |
| `reports` (already `reports_watch`; fitted) | `marg_report_alert` | the day's sale report not in by 10:00 **twice** (two days) | a counter day's report late | a Sunday's report missing (ask) | parent (adapter only) |

Every row above writes through `doctor_core.reconcile()` with `project='sanj'`, as the lab checks do; the card filters by project; nothing new rings his phone (no S1 is added — the lane's S1, "the day's bills not reaching the server", is `reports`' two-days rule).

## 5 · THE FIX LIST FOR THE NEXT OPUS SESSION — in this order

**Step 0 — read and measure first (read-only, on the box, counts only):**
```
grep -c "locked\|refused\|409" /root/finance/order_rules.log
python3 - <<'EOF'
import json; L=json.load(open('/root/finance/freshness_legs.json'))
print([ (l.get('name'), l.get('max_age_h')) for l in (L if isinstance(L,list) else L.get('legs',[])) if 'Sale bills' in str(l.get('name'))])
EOF
grep -n "MRP\|x pack\|median" /root/finance/spine/spine_compare.py | head -20
grep -ln "marg_item_fact" /root/finance/*.py
```
Expected: the leg's max age (J); which pages read price facts (D); the order log's refusal count (I).

1. **Kit PARENT `DOCTOR_PHARMACY_1`** — `doctor_core.py` (read whole first: it is at the drift line, 5 patches) + checks `pharm-bank`, `pharm-cash`, `medical-pc`, `order-day`, `spine-compare`; the two designed 503 rows accepted by rule (K). Walk on a copy of `finance.db` with made-up rows for each red; the control = today's copy (A and B go red on it — the real state). **check: pharm-bank, pharm-cash, medical-pc, order-day, spine-compare.** No Sanjeevni file touched.
2. **Sanjeevni's own: `ONCE_COVER_PHARMACY`** — one `cover()` line per module (§3 F), the real addresses; told on the board with the corrected list (done at this review). The parent proves it on the card's `once` check after the install.
3. **Sanjeevni's own (or a PLANNED line): retire `marg_shadow`** — its two cron lines out, the module kept; `shadow_last.json` left as the last record. (E.)
4. **Sanjeevni's own: the watchdog's `unknown` line** (H) — `D:\Downloads\margsync\MargPull\` — one condition; placed through the file tools, proven by the next day's log.
5. **D's cause** — after step 0 shows who reads the price facts: if any page values money by them, a Sanjeevni kit fixes the fact's pack scaling (its file, PLANNED line if the parent builds it); if none does, the compare's MRP line is relabelled "information" and the check's threshold set from it.
6. **The Sunday question** (G) — his or Darpan's one word; no kit. If 20-Dec had bills, the missing export is found on the PC's `_captured\` by manojz's next pull (leg B lists it) — nothing to build.
7. **`reports_watch` fitted to the card** (the `reports` row of §4) — an adapter in `doctor_core.py`, after 1 — so the 10:00 'late' message and the card agree.

**Order and clubbing:** step 0 → kit 1 (one install, the parent's file) → 2 and 3 handed to the Sanjeevni chat (its backlog) → 4 → 5 by what step 0 shows → 7. Two installs a day at most; the pharmacy's installs in a quiet half hour (before 09:00 or after 21:00 — the counter shut, `order_rules` idle).

## 6 · What this review did NOT do

Nothing was run on the box; the live `finance.db` was not opened (the 03:25 copy in the device VM stood in; the doors opened from his login were GET only); no file changed; no board counter moved. The order rules' three clean nights were read from `doctor_run`, not judged again — S1603's own installer judges them at its install. The 47 MRP facts were read from the compare file's six examples, not from the tables — hence "medium" on D until Opus reads the join.

*D10_SANJEEVNI_REVIEW · the parent · S791 · 26-Dec-2026. The lane is healthy; what is blind is money that waits for a person, two watchers outside the card, and a compare nobody reads. The next paper is the login walk's calibration plan, after its first run (27-Dec 05:45).*
