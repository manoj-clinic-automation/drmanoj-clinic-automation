# SCAN APP SYSTEM BOOK — v27 — what the scan app is, where it lives, how it is changed — brought current at the S631 close (the project's thirty-third session, 06-Dec-2026)

*v27 supersedes v26 in full. §34 below is S631 (Renewals Done ✓; the vehicle papers linked); v26's text (its §33 and the older text after it) stands after it, read with §34.*

## §34 · S631 — Renewals Done ✓ (V4a + V4b-1 of `S624_VEHICLES_RENEWALS_PLAN.md`), 06-Dec-2026

**Where it lives.** `/root/assetapp/renewals_one.py` — THIS project's file (F-2019), mounted from the foot of `asset_register.py`; read whole at S631 (a0b155f1, 948 lines). S1130's block sits before the file's `# --- CLI` line; `_s1130_mount(app, lr)` is called from `init()`. The vehicle side is in `rm.py` (S1131).

**What a person sees.** The Renewals page (`https://followup.dr-manoj.in/scanapp/renewals`) — every open row has **Done ✓**, opening a small form: *Renewed* (the new expiry pre-filled from the row's every-months; refused unless after the old), *Paper to come*, *Not renewing*. The paper: **Scan** (the scan app's own scanner page — `AR.SCAN_TPL` with `scanner_widget.js`, read only), **File** (pdf / image, 20 MB), **Pick** (the last 200 bills, by stamp — datalist `s1130bills`), or **Later**. Rows with a paper to come sit in the "Paper to come" box (`id=s1130come`) above the list. A vehicle page (`/rm/vehicles/<v>`) shows, on each paper, **Open** (or "not on file") and **Done ✓** → `/renewals?all=1#s1130x<id>`; the Renewals page unhides that row's form and scrolls to it (a DOMContentLoaded listener).

**The data.** `renewal_done(id, item_id, how, new_item_id, new_expiry, paid, paper_wanted, by_whom, at)` — one line per Done ✓ (how: renewed / paper_to_come / not_renewing). `renewal_paper(id, item_id, file, bill_id, bill_created_at, added_by, added_at, voided_at)` + index `renewal_paper_item` — a paper kept beside a row: a stored file under `uploads/renewals/<uuid>.ext`, or a bill's id with its `created_at` (the link follows the bill only while that still matches; otherwise the paper is "not on file"). *Renewed* goes through `renew_item(source="done")` — the old row closed, the new one opened, `replaced_by` set, the nag deleted — so every reader of `renewal_item` sees one truth: the vehicle pages (S1120, words + kind), R&M upkeep (S1068 follows `replaced_by`), `write_state` (the parent's health page reads its file), `api/due` (the Janitor's 08:42 mail).

**Doors.** POST `/renewals/one/done/<id>` (`s1130_done`) · GET `/renewals/one/paper/<id>/scan` (`s1130_scan`) · POST `/renewals/one/paper/<id>/add` (`s1130_paper_add`) · GET `/renewals/one/paperfile/<pid>` (`s1130_paper_file`). The scan app's own login; a staff role sees the page as before.

**Rules (A-D234).** A Renewals row is closed only by a person's Done ✓ — no hint, door or machine closes one. *Not renewing* is refused on a row a repeating R&M job keeps (source `rm`). A paper is kept beside a row, never moved off its own lane. The mail's words: "tap Done ✓ on the row — that is what silences this."

**Not built yet.** V4b-2 — the sorting desk's "this looks like the X renewal — Yes, mark it done / Not this" (`sorting_desk.py` read whole first; the Yes opens the form with the paper picked). V5 — `api/due`'s html and the Janitor's `htmlBody`.

**Kits.** `deploy_kits/S1130_RENEWAL_DONE` (a0b155f1 → ff3a02f1; walk 20/20, control 17 red) · `deploy_kits/S1131_VEHICLE_PAPERS` (`rm.py` e3e22ff5 → fabfa286, `renewals_one.py` ff3a02f1 → 146fb889; walk 5/5, control 2 red). Undo: each kit's `undo_*.sh` (the `.bak_` files and the database copy), then `systemctl restart assetapp`.

## §33 · S629 — the vehicles (V1 – V3 of `S624_VEHICLES_RENEWALS_PLAN.md`), 06-Dec-2026

**Where it lives.** All in `/root/assetapp/rm.py` (the R&M section, mounted by `asset_register.py`'s S1059 block through `rm.init(ar)`), three appended blocks: S1120 (the vehicles core), S1124 (the staff phone screen), S1126 (the tracker door). Each block wraps the module's `init` (and `_vctx` / `menu_items` where it adds to a page) — the callers look the names up at call time.

**The vehicles (S1120).** Five rows in `rm_vehicle` — scooty (Honda Aviator, two-wheeler, km from the **tracker**), bike (TVS Star City, the **meter**), Wagon R, VW Vento, Kia Carnival (cars, the **odometer at a refuel**, his own). Each is also a machine record in the asset register, category **Other** (never "Vehicle": `batteries.auto_places` makes a battery place for every Vehicle-category asset and would double the existing places `vehicles.*`). Pages: `/rm/vehicles` (the five cards + the month side by side; "Add for a car" — owner: fuel, or service / repair → an ordinary R&M job, trade machine, place Vehicle, service repeat 6 months) and `/rm/vehicles/<vkey>` (Papers · Battery · Running & fuel · Service & repairs). **Papers are read, never copied:** `renewal_item` rows by the vehicle's words + kind (RC / Insurance / PUC); a missing paper is his entry on the Renewals page. **Battery** via `batteries.place_view`. Tables `rm_vreading` (vehicle, day, meter, km, source tracker / meter / odometer; one LIVE row per vehicle, day and source — a replaced one kept voided) and `rm_vfuel` (rupees, litres, odometer, slip). Data from 01-12-2026 only (`VEH_FROM`), no back-fill. Km: tracker = the days' km summed; meter / odometer = last reading less the one before (a reading that goes down gives no km and a quiet word).

**The staff phone screen (S1124).** `/rm/vehicles/log` — the bike's morning meter (one a day; a second replaces it; lower than an earlier day's, or 2,000 km past it, refused) and scooty / bike petrol in rupees, with "Save, then scan the slip" through the scan app's own scanner (`scanner_widget.js` used as the fuel page uses it — never changed). Roman Hinglish for Shavez, English for him. **OFF** until `rm.vehicles_staff_on` = on — one button on his Vehicles page; while on, Shavez's bar shows "Bike reading aur petrol". Cars never on this screen.

**The tracker door (S1126).** POST `/rm/vehicles/api/tracker`, no login — the gate is the renewals door's own token (`renewals_one._tok_ok`; header `X-Finance-Renewals` or `X-Renewals-Token`; 503 when no token is set, 401 on a wrong one). Body `{"rows": [{"dev", "day", "km"}]}`: `dev` cut to its last four; the vehicle whose `tracker_dev` (or, while that is empty, its own `last4`) matches AND whose km come from the tracker; another device is counted "not tracked" (the bike's tracker), an unknown one "unknown". Same km → nothing; a different km → replaced, the old voided; a day before 01-12-2026, a future day, or km outside 0–1,500 refused per row. The last call's counts in `rm.tracker_last`. The vehicle page shows "no tracker mail that day" (quiet amber) for a day with no row after the first.

**The feeder — in his Google account, not on the box.** The Janitor project (`drmanojkragarwal@gmail.com`, Apps Script, LEGACY runtime — ES5): `Tracker_Feed.gs` — `trackerFeed()` searches `subject:"find me report" filename:Summary.csv newer_than:10d`, reads each `Summary.csv` (Device Name · Distance (Kms) · Start Time; the day from Start Time, else the mail's date less one), posts the rows with the token from the Script Property `RENEWALS_PUSH_TOKEN` (`s890Token_` in `Renewal_Nag.gs`); `trackerPreview()` posts nothing; `setupTrackerTrigger()` (not run — the trigger was made on the Triggers page: trackerFeed, day timer, 13:00–14:00, notify daily). First run 06-Dec 12:44: 10 rows → saved 4 (02–05 Dec), not tracked 4, refused 2. The tracker company's mail does not come every day.

**Undo.** Each kit's `undo_s11NN.sh` puts `rm.py` back from its `.bak_S11NN_<from8>`; the rows entered stay. The feeder: delete the trigger (and the file) in the Janitor — the door then simply gets no calls.

*(v25 H1, retained:)* SCAN APP SYSTEM BOOK — v25 — what the scan app is, where it lives, how it is changed — brought current at the S623 close (the project's thirtieth session, 06-Dec-2026)

*v25 supersedes v24 in full. §32 below is S623 (a number is never an item; the 29-Sep readings; assets.db in the nightly); v24's text (its §31 and the older text after it) stands after it, read with §32.*

## 32 · S623 (06-Dec-2026) — a number is never an item; the 29-Sep readings; the database alone in the nightly (D1267, D1268, A-D227)

**Why.** The first day's scans (29-Sep, B-0060 – B-0101) carried readings no later rule repaired (F-1999): B-0086's two lines named "3096065" (Marg: BIO D3 MAX) and a 2023 electrical bill (B-0100) on the pharmacy lane. And `assets.db` reached Drive only inside the 365 MB nightly archive with its uploads, so the PC's nightly copy never held it (F-1974).

**K3 — S1109_SEP29_READINGS (live 09:34).** One appended block on `asset_register.py` (de3707e7).
- **The reader guard:** `s1109_number_name(name)` — a name of digits with `. , / -` or spaces is never an item. Taken out of the reader's answer before the fill (`_s550_claude` wrapped; a `_reading` handed to `_bg_extract` filtered), and out of `bill_items` and the stored `claude_reading.data` after ANY fill (Sarvam's road too). Audited `s1109_number_line` (who `S1109 (plan K3)`; a 10-digit-or-longer name masked to its last four). A paper left with no items: its reading `ok=0` with an error, so `claude_reread` fills it again — at most twice (`s1109_read_again`). Only that shape: 249 compared scans of the 06-Dec copy hold no other number-only line, and every short real name (MEG QCS, Q2-7 CAP, BIO D3 MAX, D.F.O 4X GEL …) stays.
- **The pass:** `s1109_pass(mode, reread, fin_db)` over the batch B-0060 – B-0101 by stamp — 'check' writes nothing; 'apply' takes junk (number-only, or a lone code like "33BRC-06") out of both stores, sets B-0086's supplier to Marg's spelling (only while it reads like Gunina), moves B-0100 to the Clinic lane as a draft by `_lane_kind_status('clinic')` (the desk's `_relane` refuses any pharmacy paper) with 'relane' audited `via` his word — refused if B-0100 is paired with a Marg bill — and reads B-0086 again through the app's own reader when its lines were taken out. Every row before it is changed goes to `s1109_before.json` beside the database, one run per apply; `s1109_undo()` puts the runs back newest first. A second apply changes nothing.
- **Live:** the batch 42 papers, junk 2 (B-0086, qty 30 each), none in the readings. Pass 09:36; the re-read named both lines "unreadable" — `fix_s1109_b0086.sh` (exactly those, B-0086 only, a run of the same undo file) 09:41: B-0086 has no item lines; supplier GUNINA PHARMACEUTICALS PVT LTD; B-0100 a clinic draft on his desk.
- **Open (F-2011):** a reader's placeholder ("unreadable") is not caught by the guard — widen when it recurs.

**K4 — S1113_ASSETS_DB_NIGHTLY (live 09:41).** Nine exact edits on `/root/state_backup/assetapp_backup.py` (d25a6e37; run by the 02:30 job on `/root/wa/venv/bin/python3`).
- On a GOOD night only, `_s1113_dbgz` gzips the integrity-checked snapshot with no clock in its bytes (`mtime=0` — an unchanged database gives the same file) to `/root/backups/assets_nightly.db.gz`, reading it back whole against the snapshot's md5 first; a failed night never replaces the last good copy.
- `_s1113_ship` puts it on the Drive slot `assets_nightly.db.gz` (FinanceDB_Backups; made from the owner's account through the Drive connector 06-Dec 09:33 — the service account cannot create) only when the md5 changed (the description's and Drive's own both), reads Drive's md5 back, records `assets db copy (S1113) · md5 · bytes · shipped`. Any trouble is a WARN on the night's line — never the night's verdict.
- The PC copy (manojz STEP A beside `finance_nightly.db.gz`; `day_open.py`'s line) is the parent's; read in the device VM only (D656).

## 31 · S619 (06-Dec-2026) — one duplicate rule; the paper's kind from the reading (D1265, D1266, A-D225, A-D226)

**Why.** S605's fault list and S616's correction plan (v1.3 FINAL): the duplicate checks were five layers in two files (S409 image + triple, S441 pass + staff question, S651 clearer, S826 amounts, S1091 kinds), each added beside the last; and the paper's kind was never taken from the reading — an estimate was a bill to every reader (B-0402), a dealer's month summary scanned on the Clinic lane stayed a bill (B-0403), and the desk hinted an estimate as a covering bill.

**K1 — S1101_ONE_DUP_RULE (live 07:25).**
- **The rule:** `same_paper(db, a, b, image=False) -> ('one'|'ask'|'two', why)` in `/root/shared/scan_checks_s441.py`. ONE only when both dealers, the WHOLE bill number (`_s1101_norm_no` equal — a shared year or a run of digits is not enough) and the amount are read and agree. Two kinds (statement, stock voucher, bill) or two months → two (S1091 kept). Same number, a different total, different known images → two (a dealer's re-issue). The same or an unknown image with nothing to tell → ask. Evidence is needed for 'ask' (a 2+ digit run, an equal amount with both dealers, or the image).
- **Its readers:** S441's check 2/3; `s1091_apart` = the rule's 'two'; `_dup_by_triple` (S409's scope: both dealers and amounts read; a person's 'different' passed over); `settle_differing_s826` once the pass is applied. A person's answer (`answer()`) and S1091's start pass are judged only by S1091's narrow rule (a thread-local switch) — a person is never overruled by the broad rule.
- **The image look-alike at capture** is HELD in `dup_why 'held: …'` with the flag empty until the paper is read, then the rule decides (`_s1101_settle_held`, a sweep at most once a minute). Chosen over a new flag value: the desk's hold and the month sums read an empty flag.
- **The one-time pass** `s1101_pass(check|apply)` / `s1101_undo`; CLI `python3 /root/shared/scan_checks_s441.py s1101 check|apply|undo <db>`; state in table `s1101_state`; audit `server (S1101 pass)`. It only puts back and answers; it never sets aside and never touches `purchase_scan_state`. Run 08:38: B-0046, B-0183 put back; B-0403's open twin question answered 'different'; B-0271 kept (a person's); 13 server set-asides stand.

**K2 — S1106_PAPER_KIND (live 08:34).**
- **Rule 4 — the estimate:** a reading that says estimate / quotation writes `doc_kind 'estimate'`, and on the pharmacy lane the kind 'Estimate' (Sanjeevni's `kind='Pharmacy'` readers drop it). Never on an approved / rejected paper, one in `purchase_scan_link`, or one a person decided. The edit form keeps 'Estimate'.
- **Rule 6 — a summary on the Clinic lane:** a draft with a Marg dealer's name (≥ LANE_SIM), no bill number, not a supplier he already accepts on the clinic lane, no personal / resume / patient subgroup, the reader available and not already asked → S754's recogniser once; a statement moves to Pharmacy as 'Summary' by itself; a 'no' recorded (`s1106_not_summary`). NK Pathology and Personal lanes are left to a person (their suppliers are his choice). Switch: `read.summary_every_lane` (absent = on). `s1106_heal(apply, recognise, budget=20)` for old papers; `s1106_undo` respects a later person's action. Heal 08:36: B-0403 moved.
- **The desk (`sorting_desk.py`):** a paper nothing was read from (or a pharmacy dealer's name with no number, date or lines) comes FIRST, says "not read — look at the paper", gets no suggestion, has *Read it again* and the fallback door *Dealer's month summary → Pharmacy*; an estimate says "estimate slip — not a bill" and has no covers box. The lane question (`scan_checks_s441`) is asked only of a bill.

**Readers (Rule 0):** Sanjeevni's (`purchase_app`, `order_book`, `scan_register`) read `kind='Pharmacy'` — an 'Estimate' or a moved 'Summary' falls out or into row 7 as they agreed; `scan_question`'s row shape unchanged; the parent's `packs.py` reads the same meanings.

**Walks:** S1101 56/56, control 39 red, 14 mutants killed; S1106 37/37 (jsdom) / 34/34, control 16 / 14 red, 17 mutants (16 killed, 1 equivalent); both cold-reviewed NOT SAFE and every MUST built in before placing. Walks stub the reader (`CLAUDE._post`, `read_summary`, `check_scan`) — a real call hangs them.

**Undo:** each kit's README (`deploy_kits\S1101_ONE_DUP_RULE\`, `deploy_kits\S1106_PAPER_KIND\`): the `.bak_` files beside each replaced file, then `systemctl restart assetapp`; the passes' own undo lines (`s1101 undo`, `s1106_undo`).

## 30 · S605 (04 → 05-Dec-2026) — a statement is never a bill; the scan app is the hub (D1251, D1252, A-D219)

**What went wrong (03-Dec, found by Sanjeevni's S612).** Thirteen November statements scanned together. In a one-bill month a dealer's statement shows that bill's dealer and total and has no bill number of its own. S441's near rule therefore asked reception "same paper?", and the answer "same" set B-0391 and B-0392 aside. S409's vendor+amount near-miss had ambered B-0303 the same way since 08-Nov. S409's image look-alike flags never cleared, because they clear only when both sides read a bill number.

**The rule (S1091_STATEMENT_NOT_BILL, live 12:23 04-Dec).** A statement, a stock voucher (return slip) and a bill are three kinds of paper; two papers of different kinds are never one paper. Two statements of two months are two papers. An image look-alike is two papers when both read dealers differ or both read amounts differ by more than 2%. A dealer name made only of trade words, "dealer" words and the city is not a dealer's name and reads "not read".
- **Where it lives:** `shared/scan_checks_s441.py` (`s1091_class`, `s1091_apart`, `s1091_no_name`, `s1091_settle`; `_refused_pair` and `answer()` re-bound), `asset_register.py` (`_dup_by_triple` and `_dup_after_ocr` re-bound; the start pass), `claude_reader.py` (`clean_summary` re-bound).
- **The start pass:** open questions about two kinds are answered "different"; ambers of two papers are cleared; a server-recorded set-aside on the pharmacy lane against another kind is put back (as S826). A checker's own Duplicate tap is never undone. Audit rows are `restore_s1091` / `not_duplicate` under `server (S1091 …)`.
- **Proof:** walk 23/23, control 17 red, 3 mutants killed, rehearsal 11/11. The installer's copy pass equalled the live pass: put back B-0391 and B-0392, 12 ambers cleared. B-0397's dealer was set by hand on his word.

**Rule 0 (his word 17:54 05-Dec).** The scan app is the hub for every lane that uses a scanned paper. A change is judged by its readers: about 45 files over the scan app, shared, Sanjeevni's pharmacy pages, the parent's clinic / X-ray / money / pack pages and the backups. The list is in `S605_SCANAPP_FAULT_LIST.md`. Each kit names the readers of what it changes and walks them before the install.

**Known, not built (→ 616, Fable's plan).** F-1985: the duplicate checks in five layers (S409, S441, S651, S826, S1091). F-1986: the desk's paper kind — a pharmacy dealer's summary has no path (B-0403), and an estimate is read as a bill and hinted as a covering bill (B-0402). A statement read as a bill escapes S1091's guard. The look-alike flag shows until the reading. `assets.db` is not in the nightly copy.

## 29 · S597 (02-Dec-2026) — the Repair & Maintenance section (D1217, D1219, D1233, D1234)

**What it is.** ONE section for every fix and upkeep of the clinic, Dr MK's home and NK Pathology — Construction work stays its own section, Clinic equipment stays an asset purchase. A **job** = one problem attended: trade · where · date · who attended · its paper(s) (estimate / bill / receipt) · the **final amount beside the printed total** (never overwritten) · paid / unpaid · for whom (Clinic / Dr MK personal / NK Pathology) · an optional machine · a note · "repeat every N months". Numbered RM-0001 on (RM-0001 = B-0368, the genset service, Agarwal Associates, final Rs 5,200). No back-fill before it.

**Where it lives.** `/root/assetapp/rm.py` (NEW, S1059; S1068, S1072, S1077 on it), mounted by the guarded-import block at the foot of `asset_register.py` (`init(ar)`, `MOUNTED`, `ensure()`, `menu_items()`). Tables in `assets.db`: `rm_job` · `rm_job_paper` (job ↔ bill, a live link unique per bill) · `rm_person` · `rm_contact` (several per person) · `rm_msg` (Call / WhatsApp taps) · `rm_audit` · `rm_renewal` (one live link per job → `renewal_item`) · `rm_fuel` (the diesel refills, with the machine's `created_at`). Slips under `uploads/rm_fuel/`.

**Pages (under `/scanapp`).** `/rm` (jobs by trade, filters, the month's tiles — open, unpaid, this month, upkeep due, Genset diesel apart) · `/rm/job/<id>` and `/rm/job/new` (?again=<id> = "Done again") · `/rm/join` · `/rm/people`, `/rm/people/<id>` (contacts, ready messages; `/rm/tap` records the tap then opens tel: or wa.me — nothing sent from the server) · `/rm/view` (his, owner-only: spend by month / trade / contractor / machine / place, unpaid, upkeep overdue, diesel apart) · `/rm/job/<id>/void` (owner) · `/rm/fuel` (the refill screen) · `/rm/fuel/<id>/scan` and `/rm/fuel/<id>/slip` (the slip by the scan app's own scanner) · `/rm/fuel/slip/<id>` · `/rm/fuel/<id>/void` (owner). The machine page (`/assets/<id>`) carries "Service & repairs" and, for the genset or any machine with a refill, "Fuel — by month" — through ONE hook at the foot of `asset_machine.sections()`.

**Who sees what.** The owner — everything. Shavez (manager) — the section without Dr MK personal rows while `rm.on` is ON; the refill screen while `rm.diesel_on` is ON; never a void, never his view. Reception — nothing of R&M (his word 10:51 02-Dec). Both switches are his taps on the switch card (the front page); absent = OFF. The refill screen is in English for the owner, Roman Hinglish for others.

**The desk.** "Where does it go?" gains ONE choice under Clinic expense: **Repair & maintenance**, with a short form (kind of paper, trade, where, who attended, machine, final amount, for whom, paid?, joins an open job?). The job is made at the desk's own Save; a receipt or credit note for an R&M bill is saved as that job's paper; a paper that leaves R&M leaves its job (`left_rm`). `clinic_papers.py` never counts a paper a person placed on R&M under Construction.

**Upkeep.** A job with "repeat every N months" is ONE item on the Renewals list through `renewals_one`'s own `add_item` / `renew_item` (the parent's file, never changed here): "Done again" renews it; a person's Mark renewed on the Renewals page is followed and the item becomes theirs; repeat removed or the job voided closes only an item R&M made. Group by for-whom (Clinic / Personal / NK Pathology).

**Diesel.** A refill: date, litres, rupees, tank before → after in %, where from, the slip (a file, or "Save, then scan the slip" → the scanner → that refill's slip; never replaced; "no slip" kept). The genset is the setting `rm.genset_asset` (52, laid from the first entries). Diesel is fuel: counted by `fuel_total`, shown apart, never in `jobs()` or any repairs total. Not in the accountants' pack "for now" (D1234).

**The parent's console** reads `rm.console_line(db)` (its S1079): "R&M: N open · Rs X unpaid · next upkeep …" — keep `rm.py` free of import-time side effects.

**Kits.** S1059_RM_CORE (10:05) · S1068_RM_UPKEEP (10:36) · S1072_RM_DIESEL (12:03) · S1077_FUEL_PAGE (12:42) — each README carries its undo line; backups `.bak_S10NN_<old pin>` beside each file.

**Known, not built.** F-1956: an R&M job's "Paid?" does not write the desk's `paper_payment` for its bill. The machine list shows every row the asset records file as equipment (odd rows re-filed only on his word).

**Other chats' changes to this project's files since v21 (recorded here):** `procroom.py` (the parent's S913), `xray_costs.py` (S988), `asset_register.py` (Sanjeevni's S973 heal, S1052 return-slip filing), `claude_reader.py` (Sanjeevni's S1017) — each as its own close recorded.

*(v21's H1, retained:)* SCAN APP SYSTEM BOOK — v21 — what the scan app is, where it lives, how it is changed — brought current at the S466 close (the project's twenty-third session, 14 → 17-Nov-2026)

*v21 supersedes v20 in full. §28 below is what changed on the evening of 14-Nov (S466); v20's text (its §27 and the older text after it) stands after it, read with §28's corrections.*

## 28 · S466 (14-Nov-2026, evening) — a credit note scanned on the pharmacy lane

**Kit S841_PHARMACY_CREDIT_NOTE (live 21:17 IST 14-Nov; F-1419, F-1422; A-D64).** *The reader* (`claude_reader.py`): an S841 block at the end re-binds `PHARMACY_PROMPT` and `_S783_PROMPT_BEFORE` (the long-bill fallback, so S783's `_post` still recognises the prompt) with S835's kind list (`credit_note`) and `S841_PH_CN_RULE`: a paper under the heading "Credit Note" (or a "Credit Memo" that returns money) is answered in the bill shape with `doc_kind` credit_note, its own no., date, the amount back, the lines and `against_no`; "Credit Invoice", "Credit Bill", "Cash / Credit", "Credit Sale", "Mode: Credit", a "Credit Memo" listing goods sold, and a bill with "Less CN" / "CN adj." are BILLS; a statement listing credit notes is a statement. If S835's kind list is not found once in both prompts, both are left unchanged and `S841_READY` is False. `clean_pharmacy` → `clean()` (S835) keeps `credit_note` and `against_no`. `PROMPT` (the desk's `read()`) is unchanged. *The intake* (`asset_register.py`, an S841 block after S754's): `_s550_claude` is re-bound — after S754's call returns a reading, `_s841_heal(only=bid, tries=3)` marks the paper kind **`Pharmacy credit note`**, doc_kind `credit_note` (compare-and-set: lane pharmacy, kind 'Pharmacy', not rejected, doc_kind '' or credit_note), audited `kind` {"from": "Pharmacy", "to": "Pharmacy credit note"} by `server (S841 read)` — before `_bg_extract` fills the row and runs its checks. `_s841_heal` finds two sets: rows with doc_kind credit_note on the pharmacy lane still 'Pharmacy' (a re-lane back, a 'Galat lane' and back, a desk-made credit note re-laned), and rows whose `claude_reading` says credit_note while the row's doc_kind is empty (the database was busy; a clinic credit note a person moved onto the lane). It skips a row a person re-laned AFTER this kit's mark (`_s841_person_said`: a `relane` audit row after the last `kind` row by `server (S841…)`) — the way back from a wrong recognition, as S754's. It runs after every POST (`after_request`, one try, no sleep), after every reading (`_bg_extract` re-bound) and at start. The papers page's history rule (`clinic_papers.auto_home`) returns `[]` for a pharmacy-lane paper of kind 'Pharmacy credit note' or doc_kind credit_note. The bill edit page (`bill_edit`) keeps `Pharmacy credit note` in its kept-kind lists (template and POST) — before, an edit fell through to Consumable / the form's Pharmacy (F-1422). *The switch* `read.pharmacy_cn` — absent = ON; 'off' = no paper is marked (the reading still says credit note). *Sanjeevni:* every reader of the scan app selects `kind='Pharmacy'` (`scan_register.py`: `WHERE kind='Pharmacy' AND status='captured'`), so a pharmacy credit note is never paired as a bill; pairing it with Marg's purchase return is theirs. *The desk:* such a paper opens with S835's credit-note box (the owner; Shavez while `desk.cn` is on); no list of its own yet.

**Open:** F-1418 (the parent's `month_read.py`).

---

# SCAN APP SYSTEM BOOK — v20 — what the scan app is, where it lives, how it is changed — brought current at the S464 close (the project's twenty-second session, 14-Nov-2026)

*v20 supersedes v19 in full. §27 below is what changed on the evening of 14-Nov (S464); v19's text (its §26 and the older text after it) stands after it, read with §27's corrections.*

## 27 · S464 (14-Nov-2026, evening) — credit notes on the sorting desk; Go to ▾ on the bar

**Credit notes (kit S835, live 20:10; D986; A-D52).** A paper kind `credit_note` (bills.doc_kind). *The reader:* `claude_reader.read()`'s prompt asks for it — its own no. (bill_no), the amount back (total_amount), the lines, and `against_no` (the invoice it names); `clean()` keeps both; the pharmacy prompt is unchanged. *The desk:* the reader's line (`_s835_fix`, S560's put-right pattern) and a sixth kind chip; the credit-note box (`#cn835`): no., date, amount back (mirroring What was read), **Against which bill?** — `_s835_cands`: this dealer's (supplier key) clinic-lane bills, estimates and paid-on-challan papers, and pharmacy scans (kind 'Pharmacy'), of the 90 days before its date (a week after allowed), never Personal / Resumes / Misc / a patient's paper / an expense-file / NK / Documents paper; the reader's pick by the invoice no. (equal, or a run of 3+ digits in common, never a year). Each opens its scan (lazy) and — for a pharmacy scan — Marg's purchase entry: `finance.db` `purchase_scan_link` → `purchase_bill` → `purchase_line` (EFF_LINE; item_check's one-copy rule), first seen; the spine's `sp_purchase_bill` RETURN of the same supkey within ₹1 = "entered", else "not entered yet" (all read only; `FINANCE_DB_FOR_SCANS`, `SPINE_DB_FOR_SCANS`). The list follows a supplier / date typed but not saved (`?cn_vendor=&cn_day=`). *After Save* (`_s835_pre` before S560's, `_s835_post` last): against a pharmacy bill → the pharmacy lane, kind **`Pharmacy credit note`** (every Sanjeevni reader selects `kind='Pharmacy'`: never paired as a bill); against a clinic bill → that bill's place; on the dealer's account → a clinic group or Sanjeevni only. Status `captured` — never accepted; `clinic_papers` never counts it live or in a section; its stationery / procedure-room lines are voided; never kind Asset. Table **`credit_note`** — one live link per credit note (cn and bill fingerprints; a change voids the old row, kept). *Money:* `_s566_total` counts a credit-note row negative; `_s835_cn_rows` gives a section's credit notes by the CREDIT NOTE's own month (MONTH_OF); The month shows bought · Credit notes (−) · Spent; `month_total` (the home card) and `xray_costs` read the same; `paid_state` / `paid_map` / the receipt allocations / the implant ledger count it ("Still owed"; "Credit note −₹Y of ₹X"). *His view:* a bill on the desk shows Bill · Credit note (its paper) · Still owed; a pharmacy credit note opens on the desk (the owner; a manager while the switch is on), a pharmacy bill does not (its refusal names the credit note). *The switch* `desk.cn` "Credit notes on the desk" — absent = OFF for managers; the owner always.

**Go to ▾ (kit S838, live 20:40; D987; A-D53).** The bar (`asset_register._s559_bar`, drawn after the desk mounts) is taken over by the desk once, at a worker's first request (`before_request`): the module global and the Jinja global `s559_bar` become `_s838_bar`. The bar keeps Sorting desk · The month · Bills awaited, the account and Logout; the button opens every page in five groups built from the bar's OWN list (`_s559_items`) — 1 Papers coming in (+ Add a paper from a file) · 2 Clinic purchases & stock · 3 Dealers (+ Sanjeevni Hub ↗, the owner) · 4 Machines & renewals · 5 Yours only (Admin, the switches); any page not placed → "Other pages". Shut by a click outside, Escape or close. Any error → the old bar. *The switch* `bar.goto` "Go to menu for Shavez" — absent = OFF for managers.

**Open:** F-1419 (a credit note scanned straight on the pharmacy lane) · F-1418 (the parent's `month_read.py` counts receipts / statements / credit notes positive).

---

# SCAN APP SYSTEM BOOK — v19 — what the scan app is, where it lives, how it is changed — brought current at the S461 close (the project's twenty-first session, 14-Nov-2026)

*v19 supersedes v18 in full. §26 below is what changed on 14-Nov (S461); v18's text (its §25 and the older text after it) stands after it, read with §26's corrections.*

## 26 · Added at v19 — 14-Nov-2026: his Procedure room page (S831, D985); a stopped reader told (S833, F-1404); a summary never moved at start (F-1194); credit notes designed (D986)

**26.1 · The Procedure room page (kit S831_PROCROOM_SIMPLE, live 17:59 IST; `procroom.py` 38c5bbaa).** `GET /procroom` (owner only) renders `page_model(db, ym)`: the tiles (spent — counted Procedure-room lines of the month; revenue and procedures — `fin_span`; Fibrecast in stock — `stock_view` of the active products whose name starts "Fibrecast"; waiting — `waiting_papers` (papers that count in Procedure room with no saved lines, never orders) + unchecked month photos; the morning screen — `open_days`); Start here (count / purchases / the morning screen with its switch, `#s637card`); the FY's months (`fy_months`), each a `<details id=m<ym>>`: Bought (place proc), Procedures, ILI revenue, Other procedures, Revenue less bought; a month before the floor (`proc.morning_from`) shows "—". `fin_span(lo, hi)` reads the slip book READ ONLY: series xp, state ok, `kind='proc'` items, fee = `max(0, price_p − discount_p)` with a discount whose latest non-replaced `slip_adjust` row is rejected not taken off; a slip with an approved `cancel` out; 'nahi hua' (Docterz's day come, the ID not in its proc lines) out. Each month's procedures: `fin_day` per day for the kit, `_fill` for the pre-fill (saved, else `_usual`); a saved slip's `refs` is a hidden checkbox the page ticks when a field in its row changes; a not-filled slip's tick is visible ("save these items"); POST `/procroom/used` → `save_month` → `save_morning(db, day, _DayForm)` per day (no commit inside; `used_post` commits or rolls back; English words from `SAVE_WORDS`). Stock now: `count_post` saves counts (`c<id>`) and reorder levels (`o<id>`, skipped when equal to the shown `w<id>`); gloves (`_is_gloves`: unit box, "glove" in the name) typed in whole pairs and kept in boxes (`/ proc.gloves_box`), shown by `gloves_word` ("2 boxes + 14 pairs"). The folded: Month-end match · Dealer challans and their rates · Your orders and deliveries · + Add a dealer challan from a photo by hand · Your product list and allowances. The add-an-item lists are filled in the browser from one JSON list. Staff screens (MORNING_TPL, `save_morning`, `morning_view`, `fin_day`, `open_days`, the door) byte-identical to S656.

**26.2 · A stopped reader told (kit S833_READER_TOLD, live 18:25 IST).** NEW `/root/assetapp/reader_watch.py` (5ba95fce), cron `*/5 … # S833_READER_WATCH` with the venv python, `ASSETS_DB` the live path: reads `claude_reader.state()` read-only; a stop (`stopped:*` or `no key`) not yet told → "Scan app · paper reader STOPPED" + the reason (`WHY`) to `reader_watch.to` (manoj) by `ring_common.push_user`, else ntfy (`/root/finance/freshness.conf`); "reading again" once after a told stop; his own `off` never announced; told only after a send succeeds; state in `reader_watch_state.json`; sends only on the live database or to `READER_WATCH_STUB`; off: `/root/finance/_off/ALL_OFF`, `reader_watch.on = off`. `claude_reader.py` (a7df99bb): `_refused_words(low)` — "the key has expired" when the refusal says so, else "the key was refused (expired or revoked)" (read, read_summary, S754's one call). `clinic_papers.py` (b8f551c4): `auto_home` returns at once for a summary (kind Summary / doc_kind summary) — the start-up `heal_auto` included.

**26.3 · Credit notes (D986, built at 464).** The mock-up v2 (`https://claude.ai/artifact/D8jjGw4t8TjhvZSJWWwRnv`) and `S461_CREDITNOTE_SPEC.md` are the specification: a sixth kind on the desk; each candidate bill opens its scan and Marg's entry lines; never spend; the same screen his.

## 25 · Added at v18 — 14-Nov-2026: two amounts are two papers (S826, D981); the reader's key (D983); the Procedure room page's design (D982)

**25.1 · The twin question and two amounts (kit S826_TWIN_AMOUNT_RESTORE, live 09:07 IST).** In `/root/shared/scan_checks_s441.py` (5c934bdb): `_amounts_differ(a, b)` is true only when both amounts are read, both lie in (0, 1e12), and they are more than 2% apart (the negation of `_amount_close`). `run_pass` skips such a pair before the sure / near rules — no twin question, ever. `settle_differing_s826(db)` runs at the start of every pass: an open twin question whose two scans carry such amounts, neither set aside, is answered 'different' by "server (S826)", `dup_flag='no'` on the asking scan, a `not_duplicate` audit row. `answer()`: a 'same' answer on such a pair sets nothing aside and records the question 'different' ("<who> -- S826: the amounts differ, both kept"). The sure-double rule (supplier + bill-number tail + amount within 2%) and the forgotten-page rule are unchanged. Accepted: a true double whose total the reader misread by more than 2% is kept twice.

**25.2 · The owner's Restore.** In `asset_register.py` (63eba920): POST `/bills/<id>/restore_s826` (owner only). Only a scan on the pharmacy lane, status `rejected`, `dup_of` set, not a page. It becomes `captured`, `dup_of` NULL, `dup_flag 'no'`, `dup_why` / `reject_reason` / `approved_by` / `approved_at` cleared; the stamp kept; `bill_audit` `restore_s826` (was_dup_of + its stamp, was_reason, was_why, who set it aside and when). The partner (the old `dup_of`) gets `dup_flag='no'` and a `not_duplicate` row; the pair is written as a 'different' twin row both ways (or inserted), so no pass, re-read or intake guard sets either aside again. The button "Restore — not a duplicate" sits beside the red "duplicate of" badge on the owner's bill page. The pharmacy side reads a restored scan as any captured scan (it keys on status and dup_of).

**25.3 · The reader's key (D983).** The key file `/root/.scanapp_secrets/anthropic.key` (root only) holds the "scan app" key made 14-Nov with no expiry; the old `scanapp-reader` key had expired 13-Nov and the reader stopped itself (`read.claude = stopped:the key was refused`) with nothing told (F-1404, open). Switch ON on the Admin card after a new key. `claude_reread.py --ids a,b,c` re-reads given papers (pharmacy papers have no Re-read button).

**25.4 · The Procedure room page's design (D982; built at 461).** Mock-up v4 is the specification: tiles (spent, procedure revenue ILI / others, procedures done, Fibrecast stock by size, waiting, morning screen) each a link; the Start-here strip; the financial year's expenses and revenue in the X-ray page's way with each month opening to what was bought (dealer challans) and the procedures done (patient slips, fees, per-patient items editable); Stock now with reorder levels; gloves in pairs (`proc.gloves_box` = 50, a box of 100 gloves; per ILI 0); "dealer challan" for a supplier's paper; a fixed back-to-top. Spec: `03_WORKING_PAPERS\S410\S410_PROCROOM_SPEC.md`.

**25.5 · Pins at S410:** `scan_checks_s441.py` 5c934bdb · `asset_register.py` 63eba920 (both DECLARED-PENDING) · `claude_reader.py` 1c9e952e · `procroom.py` e51c00a1.

*v17 supersedes v16 in full. §24 below is what changed on 08-Nov — the Sanjeevni chat's S750 on this project's files (the Summary tick) and S409's S754 (a summary recognised by its content); v16's text (its §23 and the older text after it) stands after it, read with §24's corrections — above all §24.3 on the pins. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 24 · Added at v17 — 08-Nov-2026: the dealer's month summary — the tick (S750, the Sanjeevni chat's) and recognition by content (S754, D871)

### 24.1 · The tick (S750, kit S750_MONTH_END, the Sanjeevni chat's, PLANNED on this project's files)

The intake's pharmacy lane has a second button beside the challan's: *DEALER KA MAHINE KA HISAAB (SUMMARY) HAI?* A ticked scan lands as kind **Summary**, doc_kind **summary** (the challan's own road: the Sanjeevni register reads kind *Pharmacy* only), audited `summary`; the slip says *SUMMARY — dealer ka mahine ka hisaab liya*. Both ticks: the challan wins; the clinic lane ignores the tick. The reader reads a Summary with `claude_reader.read_summary` (claude_reading doc_kind *summary*: is_summary, dealer, period_from, period_to, lines[kind, no, date, amount], total_bills, opening, closing); `summary_to_bill` lends the bills row only the dealer, the period's last day and the figure — no items, no bill number; Sarvam never reads a summary. The edit form keeps the kind *Summary* (as *Challan*). The Sanjeevni side reads these rows by `scan_register.s750_summary_scans` (row 7 of its purchase check).

### 24.2 · Recognition by content (S754, D871 — the owner, 17:27 IST 08-Nov, superseding D870's "staff rescan it")

- **One call.** A pharmacy-lane paper scanned WITHOUT a tick (kind *Pharmacy*, doc_kind neither challan nor summary) is read by `claude_reader.read_pharmacy`: the bill prompt plus one paragraph that decides first whether the paper is a dealer's statement (a heading such as statement / due list / sales book / ledger / transaction register / outstanding; a period or an "as on" date; several bill numbers each with a date and an amount; a total). A statement is answered in the summary shape; a bill in the bill shape. A statement lands exactly as a ticked summary (24.1), audited `summary` via *recognised (S754)*, BEFORE `_bg_extract` fills the row and runs its after-checks. The tick still wins; every other lane is untouched; switch `read.summary_recognise` = off reads every pharmacy paper as a bill again.
- **The seller only.** The summary reader (ticked or recognised): the dealer is the seller on the letterhead; the buyer (Sanjeevni Medicos, any spelling) is dropped by the S439 rule (copied in from `scan_checks_s441.is_buyer`) → dealer null, `dealer_was_buyer` true; the Sanjeevni side then finds the dealer from the bills listed.
- **The period.** When the read period is missing, one day, or the "as on" date, it is the month most of the listed bills fall in (first to last day), `period_by` *bills*, the read period kept as `period_*_as_read`; a printed period is kept (`period_by` *paper*). `summary_to_bill` lends its last day as bill_date.
- **Keys added** (none renamed or dropped): continued, as_on, period_by, period_from_as_read, period_to_as_read, dealer_was_buyer, recognised.
- **The kind kept.** A summary (doc_kind *summary*) on the pharmacy lane is kind *Summary* whichever road put it there — healed after every POST, after every reading, at start, and from a recognised reading whose row was never flipped; a reading that starts before the heal (S731's after a lane move) takes the summary road. Exception, the way back: a *recognised* paper that a person moved after the recognition is left as the person left it. Moved off the pharmacy lane a summary takes that lane's kind, but **Approve refuses doc_kind summary**; `clinic_papers.auto_home` never moves a summary — except at the app's start, where `heal_auto` runs before S754's guard (F-1194, open).
- **The page rule (S441 check 1).** A complete statement — a Summary whose reading is not a continued page, or any reading with two or more numbered bill lines and a total — is never joined to the scan before it; a continued page (no heading, no seller, no buyer block) joins a Summary head only; everything else as before.
- **What a Summary looks like:** All papers — Kind *Summary* (the Kind filter has no entry: *Kind: all*), lane Pharmacy, *Filed*, dated the period's last day (October's carry the *late* badge); the desk never opens it.

### 24.3 · Pins and kits

| file | S750 (11:39 IST, never bundled) | S754 (20:03 IST) |
|---|---|---|
| `/root/assetapp/asset_register.py` | 16a2abea → dfa0955c | dfa0955c → **74043cdb** |
| `/root/assetapp/claude_reader.py` | 1277e80d → 8e1ae6bf | 8e1ae6bf → **ce3868ed** |
| `/root/shared/scan_checks_s441.py` | — | 10787cbf → **59d5cb1c** |

Kits: `deploy_kits\S750_MONTH_END\` (the Sanjeevni chat's) · `deploy_kits\S754_SUMMARY_RECOGNISE\` (its README carries the undo, the switch and what a Summary looks like). The data on 08-Nov: S751 removed sixteen mis-kinded summary scans (B-0274 .. B-0289); S754's data step put today's eight right (backup `/root/assetapp/assets.db.bak_S754_20261108_200708`).

### 24.4 · Open

F-1194 (the start-up `heal_auto` before the guard) · F-1174 (no credit-note kind) · `claude_reread.py` still reads with the bill prompt · an untick paper's slip cannot say *summary* (it is recognised seconds after the Save).

## 23 · Added at v16 — S398 (07-Nov-2026): the desk and a listed challan, Yuvika's two places (S739, F-1159, D857), the product box (S741, S743, F-1160, F-1169), two bills on the statement (S746, D858)

### 23.1 · The sorting desk (S739; closes §22.2's F-1159)

- **A listed supplier's challan on the flow** — `_s739_flow`: listed supplier, a goods kind, not pharmacy, not a duplicate, not a page of another paper, not rejected, created on or after `stationery.suppliers_from`, not in the desk's left list, and not placed elsewhere by a person. Opened on the desk, `paper_json` gives it `s739.flow`; the page shows the card *sorted on the Stationery page* (`#s739`) with the link — his Stationery page (*To sort*, or *Change* once sorted), the staff sort page for Shavez. The destination buttons and Save are off (`s739gate`).
- **The server (`_s739_save`, before any write):** a Save of such a paper is refused whatever kind is posted. A second-scan question answered (keep / restore) is saved as the answer alone, and `save()` returns at once — the paper is not moved. A misread supplier changed on the desk **to** a listed one sends the paper to Stationery & packaging with no lines (`st_lines` dropped), so the Stationery page sorts it.
- **Yuvika (D857; switch `desk.yuvika`, absent = OFF, the owner's Switches card *Yuvika slips on the desk*, `_s739_on`):** `_s739_yuv` — a bill number read and the kind not an estimate or challan → *bill* → **Pharmacy**; no item read → *unread* → two buttons (*Procedure room* / *Pharmacy*); else → *slip* → **Procedure room** with its lines ready (the S634 panel). The words: `S739_YUV_DEST`, `S739_YUV_LINE`, `S739_YUV_HINT`. A suggestion only: the person's Save decides; a place a person already gave is kept.
- Backup `sorting_desk.py.bak_S739_52e959da`. No data step.

### 23.2 · The Stationery page's product box (S741, S743; closes F-1160)

- **S741:** the sorting form's (`form.s674`) product and unit boxes (`input[list=s674items]`, `input[list=s568units]`) become a searchable list — CSS and a script appended to `SORT_CSS` (`.pk741` the box, `.dd741` the list, `.o741` an option; chosen by mousedown so the box's blur does not lose it). The datalists stay in the page for the server's own use; a name not on the list is still added on Save (`resolve_product`, §22.2).
- **S743 (F-1169):** a box already holding a name not on the list (most lines arrive with the reader's name filled) used to list nothing. Now the note comes first (*"— or pick one below"* / *"ya neeche se chunein"*), then every product, the nearest by shared words first.

### 23.3 · Two bills on the statement (S746, D858; the plan `S398_NK_SHARE_PLAN.md`, the mock-up `TnmxQxuSGQ48ggNVrPgBfQ`)

- **Columns** (`ADD_COLS_S674`, added at the app's start): `stationery_stmt.nk_bill_id`, `nk_bill_created_at`, `nk_billed_at`, `nk_paid_at`, `nk_paid_ref`. The clinic's side keeps the old columns. The installer adds them before placing and carries a statement billed under the old code over (`nk_*` = the clinic's values, one bill having covered both) after a database backup; none existed on 07-Nov.
- **`stmt_rows`** gives each statement `sides` (the sides its lines hold), `clinic_state`, `nk_state`, `nk_bill_stamp`, `nk_bill_dk`; the statement is *paid* only when every side it holds is paid, *part billed* between, *billed* when every side is billed.
- **`stmt_join(db, sid, bill_id, rates, who, side)`:** rates go only to that side's lines. For `side="nk"` the paper is moved to `lab_purchase` (an audited `relane`) — refused if it is approved; for the clinic's side a paper on the NK lane is refused; one paper is never joined as both. **`stmt_paid(db, sid, ref, side)`**; the posts carry `side`. `their_papers` leaves out both joined bills.
- **The NK ledger and the account (`account_rows`, `account_view`):** each line reads its own side's bill and payment (`s_bill_stamp`, `s_bill_dk`, `s_paid_at`); the totals per side.
- **Section 5:** a box per side the statement holds (`.s746box`, `#s746clinic`, `#s746nk`): join, rates, *Mark paid* / *Mark paid by NK*.
- **Into NK's accounts:** NK's bill on the NK lane reaches the parent's pack 8.1 (`packs.py`, NK-lane papers with `doc_kind='bill'`) by itself. An estimate is joined and paid the same way and stays out of the packs (D730 item 5, kept). The parent's and the NK Pathology chat's parts are checks, not builds.
- Backup `stationery.py.bak_S746_d76a808d` and the database backup beside it.

### 23.4 · Pins and kits

- `/root/assetapp/sorting_desk.py` **baa7c6aa** (S739, from 52e959da) and `/root/assetapp/stationery.py` **cfb3d8b5** (S746, over S741's 8f85815d and S743's d76a808d, from S735's 2abbc10a) — DECLARED-PENDING until a bundle newer than 07-Nov 08:19 IST holds them. `asset_register.py` 16a2abea CONFIRMED by the 07-Nov bundle.
- Kits: `deploy_kits/S739_DESK_YUVIKA_LISTED/` (app walk 20/20, control 13 red; page walk 17/17) · `S741_STATIONERY_PRODUCT_PICK/` (page walk 18/18, control 9 red) · `S743_STATIONERY_PICK_ALL/` (page walk 20/20, control 3 red) · `S746_STMT_TWO_BILLS/` (app walk 15/15, control 11 red; page walk 7/7; the carry-over on a made-up database). Each rehearsed 7/7, cold-reviewed SAFE; each README carries its undo line.
- **Drift:** `sorting_desk.py` 5 — over the line: the next kit on it reads it whole first; `stationery.py` 4; `asset_register.py` 4.

### 23.5 · Open

What he does on the Stationery page and the two switches, read live; B-0176's lines (his); the review notes of the Runbook §2C item 8, folded into the next kit on each file.

## 22 · Added at v15 — S395 (06-Nov-2026): the month just ended first (S735, F-1157), the start day moved (F-1158), Recent scans by scan date (S737, D852)

### 22.1 · The statement's month (S735; corrects §19.4)

- Section 5 of the owner's Stationery page used to offer only `_ym()` — today's month — so a month that ended without a statement could never get its own (F-1157). `flow_view` now also gives `prev` (`_prev_ym`), `prev_pending` (`stmt_lines_for(db, prev, key)`, only while **no statement stands for `prev` and none for this month**), `prev_pending_papers`, `prev_first`.
- While `prev_first`: the header names that month; the only button is *Make <last month>'s statement* (`id=s735prev`, `ym=prev`) with *N lines on M papers up to its end ready · <this month>'s comes after it.* Once it stands (or the month had nothing), the page is as before. `stmt_make`, its door and the statement's words are unchanged — older lines come too, named *earlier, not billed yet*.

### 22.2 · The start day and the papers just before it (F-1158)

- `to_sort` offers a listed supplier's challan only when it was created on or after `stationery.suppliers_from`; the desk's `waiting()` skips every listed supplier's paper (`_s674_listed`, no floor). So a listed challan scanned before the start day and never sorted sits on **neither** page. B-0235 (challan 2727 of 26-Oct, scanned 27-Oct) did; his guarded line of 21:07 IST 06-Nov moved the start day **28-Oct → 26-Oct**, which offered B-0235 alone; he sorted it NK.
- **The desk and an all-NK listed challan (F-1159, open):** `_s715_sides` refuses it and `st_lines` go only with the Stationery destination, so a desk save to NK Pathology relanes the paper and records no line. Sort such a challan on the Stationery page.
- **The product box (F-1160, open):** an `<input list=s674items>` datalist; on some devices no list opens. Typing works: `resolve_product` matches the normalised name (capitals and spaces do not matter) and adds a new item only when none matches.

### 22.3 · Recent scans by scan date (S737, D852; the mock-up `KfzGHJFyPdnMsgqEmC8EdD`)

- **Switch:** settings `recent.on` (absent = OFF), the owner's card *Recent scans by scan date* on `/admin` (`set_recent_s737`). OFF: the home page and All papers render byte-identically to before (proved by md5 in the walk).
- **The scan time:** `datetime(created_at,'+330 minutes')` — SQLite UTC to IST, `clinic_papers.MONTH_OF`'s rule; never `submitted_at`.
- **The home page (`dashboard`, `_s737_home`), owner and manager only:** three counts (*On the desk* = the desk's own list when it is his to open · *Scanned today* · *Read failed — scan again* in the range) and *Recent scans* — `_s737_recent`: the last 7 / 14 / 30 IST days (`?rs=`), newest first, grouped by IST day (*Today ·*, *Yesterday ·*), filters `?rf=` All · need (*Needs someone*: desk and read failed) · clinic · lab_purchase (NK) · owner_expense (Dr MK) · pharmacy; pages of a paper left out; a manager never sees `subgroup='personal'`; each row links to `s559_href`.
- **Where it sits (`_s737_where_fn`, one desk list per request via `_s737_wait`):** on the desk's own list → *On the desk — waiting* (or *Read failed* when unread) · *Second scan* · *Set aside* · *Read failed — scan again* · *Filed (pharmacy)* / *Pharmacy — not filed yet* · *Stationery page* (a listed supplier, the supplier list read once) · the section's own name (`DEST_NAME`; a patient's paper *Surgical case pack*) · *Accepted* / *Filed* / *Not accepted yet*.
- **All papers (`bills_list`):** ON → `ORDER BY created_at DESC, id DESC`, a *Scanned* column (IST) first, *Bill date* heading, *Where it sits* after Lane, the Order switch (`?order=bill` today's order, kept through a search). The reception login's own list is untouched.

### 22.4 · Pins and kits

- `/root/assetapp/stationery.py` **2abbc10a** (S735, from 3a22c6bb) and `/root/assetapp/asset_register.py` **16a2abea** (S737, from S731's 5f44f65e) — DECLARED-PENDING until a bundle holds them, with `sorting_desk.py` 52e959da (S732). Backups: `stationery.py.bak_S735_3a22c6bb`, `asset_register.py.bak_S737_5f44f65e`.
- Kits: `deploy_kits/S735_STMT_LAST_MONTH/` (app walk 10/10, control 4 red / 5 keep; rehearsal 7/7) · `deploy_kits/S737_RECENT_SCANS/` (app walk 14/14, control 11 red / 3 keep; OFF byte-identical; cold review SAFE; rehearsal 7/7). Each README carries its undo line.
- **Drift:** `asset_register.py` 4 (S731, S737), `sorting_desk.py` 4 — the next kit on either reads it whole first; `stationery.py` 1.

### 22.5 · Open

What he did on the Stationery page read live; F-1159 with Yuvika's goods to the Procedure room panel (one kit on `sorting_desk.py`, a mock-up first); F-1160; the NK share into NK Pathology's accounts (a plan).

## 21 · Added at v14 — S392 (06-Nov-2026): a challan read on any lane (S731, F-1136) and the Other lines on the desk (S732, D838 / D844)

### 21.1 · Which papers Claude reads (S731, corrects §20 and older text where they say "every lane but Other document")

- `_s601_asked(bid)` — the ONE test (`_s550_claude`, `_s601_retry`, `_s618_lie` read the name when called) — is now S601's test **or** a paper on the Other-document lane whose `doc_kind` is `challan` and whose section is not `personal`, `resume` or `patient_paper`. Every other paper on Other document (a letter, a form) stays unread; a person's paper is never read.
- **Why (F-1136):** reception's Challan button keeps the lane they press, and the Other-document button says *bill nahi* — a challan is "not a bill", so it landed there; with Sarvam off it was marked *failed* at once, with no `claude_reading` row and no retry. A paper with no reading and no retry was never put to Claude.
- **After a sort (`_s731_read_if_never_asked`):** after the desk's Save commits (`sorting_desk.api_save`) and after the lane button (`bill_lane`, wrapped), a paper Claude is asked to read now, with its scan on disk, `ocr_status = failed` and **no `claude_reading` row at all**, is read once in the background through `_bg_extract` (only what is empty; then the after-checks) — audited `read_after_move`. A paper Claude already tried (a row, good or failed — a photo too large) is never re-read this way; *Read it again* stays for that. Reader off: nothing.
- The batch re-reader `claude_reread.py` still skips Other document (unchanged).

### 21.2 · The Other lines on the desk (S732)

- A paper going to **Others** shows the panel `fo732`: one line per thing on the paper — what it is, quantity, unit, rate; *+ Add a line*; × to remove; each line's amount (qty × rate) and *Lines total … · the paper …*. It starts from the paper's `bill_items` (`_s732_paper`; none for a pharmacy paper or a person's paper); *No items read — fill the lines by hand.* when there are none.
- **The store is the paper's own `bill_items`** — no table is added. The Save sends `fo_lines` only when the panel was changed; `_s732_post` then, in the Save's transaction, replaces the paper's `bill_items` (a blank line dropped; a line needs what it is and a quantity — *Line n: what is it?* / *the quantity?* / *not a number* refuse the whole Save; amount = qty × rate; unit in `pack_size`), audited `desk_lines` {kind, lines, was}. The first reading stays in `claude_reading`. Lines sent with any other group never touch `bill_items`.
- `NOTES['others']`: *Kept as a clinic consumable bill. One line per thing on the paper: what it is, quantity and rate.*

### 21.3 · X-ray films — no desk lines (D844)

A film bill's size and boxes are read from its item lines (*DHL 8*10 150SH*, quantity) by the parent's `xray_film.py` (`sync_purchases`, read-only on `assets.db`) and by `xray_costs.py` (`size_of`). Checked live 06-Nov: 11 film bills since April, all with size and boxes; none *size unknown*, held or *size not read*. Should one ever come unread, the desk's lines are not the way — the film log's own *8x10 / 11x14 / not film* choice is.

### 21.4 · Pins and kits

- `/root/assetapp/asset_register.py` **5f44f65e** (S731, from 63a8b15b) and `/root/assetapp/sorting_desk.py` **52e959da** (S732, from S731's d2742ded, from S715's 4990350b) — DECLARED-PENDING until a bundle holds them. Backups: `asset_register.py.bak_S731_63a8b15b`, `sorting_desk.py.bak_S731_4990350b`, `sorting_desk.py.bak_S732_d2742ded`.
- Kits: `deploy_kits/S731_CHALLAN_READ/` (app walk 13/13, control 6 red / 7 keep, rehearsal 7/7) · `deploy_kits/S732_DESK_OTHER_LINES/` (app walk 11/11, control 7 red / 4 keep; page walk 16/16, control 10 red / 6 keep; rehearsal 7/7). Each README carries its undo line.
- **Drift:** `sorting_desk.py` 4 since its last whole read (S674) — the next kit on it reads it whole first; `asset_register.py` 3.

### 21.5 · Open (D845, the next session, in order)

The Variety flow's first month checked end to end; recent scans by scan date (a mock-up); Yuvika's goods to the Procedure room panel (a kit); the NK share into NK Pathology's accounts (a plan with the parent and the NK Pathology chat).

*v13 supersedes v12 in full. §20 below is what S363 changed; v12's text (its §19 and the older text after it) stands after it, read with §20's corrections — above all §20.2 on the desk's stationery lines and §20.5's pins. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 20 · Added at v13 — S363 (04 → 06-Nov-2026): the sorting desk's supplier list, calendar and item lines (S715, D838)

**20.1 · The supplier and the date.** `/desk/api/suppliers` (`supplier_list`, `api_suppliers`) gives the known suppliers, one per supplier key (clinic_papers' first-two-words rule, the desk's `_key`), named as most often written (spellings grouped whatever their capitals), most used first: from SORTED papers only — accepted, filed, or a draft a person has put in a section (a challan waiting for its bill); never the pharmacy lane or Other documents, a second scan or a set-aside paper, Personal, Resumes or a patient's paper, the owner's own name, and the owner's expense lane for anyone but the owner; the suppliers in `challan_supplier` with no paper join; a listed stationery supplier (S674) always, marked. The desk's Supplier box searches it as you type; a name typed but not picked blocks Save (*Pick the supplier from the list*); *+ New supplier* takes a new one, warned when its first word matches a known supplier. The Date box is `type=date` with *Scan day* and *Today*; a stored date the calendar cannot show is sent back as it was, never wiped; the Read line shows dd-mm-yyyy.

**20.2 · The stationery lines (`s715stk`, replacing `s568paint`).** One row per line: the item box searches `stk.items` (a tick when chosen; *+ Add "<name>" to the list* opens a small form on the line — name, unit, and, on the owner's screen, the rate — the item is made at Save by `stationery.add_item`); the quantity; the rate (owner only, optional); × (a hand line is dropped; a line read from the paper is kept as *not a stock item*, so it never comes back counted); *+ Add a line*. The lines total against the paper's amount, naming the lines without a rate (owner only). A chosen item needs its quantity before Save. A non-owner sees no rate anywhere: no rate box, no rate note (`s568flag`), no total, and `stk.items[].rate` blanked in the JSON; the lines' own rates still ride the JSON so a manager's re-save keeps the owner's rates.

**20.3 · A listed supplier's challan on the desk.** Before S715 the desk refused such a challan's lines (they were sorted only on the Stationery page). Now: when the paper is a challan and its supplier is listed (`s715listed()` follows the supplier box and the paper type; the panel redraws when either changes), each line asks *Clinic* or *NK Pathology*; `_s715_sides` refuses a chosen line with no side, and a challan whose every line is NK (*sort it on the Stationery page*, which places it on the NK lane); Clinic and NK together mark the paper mixed (audited). `_s715_lines` keeps the sides only on that flow — any other paper's lines are the clinic's — and refuses a paper that holds saved NK lines and would leave the flow (re-typed a bill, a supplier re-spelled or taken off the list). `_s715_day` gives the lines the challan's own date (the statement's month), as `sort_save` does. Saved lines come back with their sides (`_s715_stk`). The Stationery page's own sort is unchanged; the desk's list still leaves a listed supplier's read challan to that page.

**20.4 · The procedure room lines and Read it again.** The procedure room product box is the same search (`pk715('pr', …)`), with *— no product —*, *Not on the list — for Dr Manoj*, *Not a list item*, and *+ Add to the list* on the owner's screen; typing clears the product. Under *Nothing could be read*, *Read it again* posts to the app's own `/bills/<id>/reread` (non-clobber, the same as the bill page's button; an opaque redirect = asked) and polls the paper three times over a minute, filling only the EMPTY boxes and saying what it filled.

**20.5 · The pins at this close.** `sorting_desk.py` `4990350b` (S715; DECLARED-PENDING until the 07-Nov bundle; backup `.bak_S715_35fdd6c5`). Unchanged and read only: `asset_register.py` 63a8b15b · `clinic_papers.py` 89a3cd0a · `stationery.py` 3a22c6bb · `procroom.py` e51c00a1 · `batteries.py` bb082b4c · `xray_costs.py` 5823bae2 · `asset_machine.py` 7dbd5e0c · `claude_reader.py` 1277e80d · `claude_reread.py` ed7023d2 · `scanner_widget.js` b936f0f3.

**20.6 · How the kit was proved.** Built in the cloud while manojz was off the link, on the live bytes the repository held whole (`deploy_kits/S674_VARIETY_FLOW/sorting_desk.py` = 35fdd6c5): `walk_s715_page.py` drives the desk's own template and script in Chromium against a stand-in server with made-up data (33 green; the live file 27 new red, 6 keep green); `walk_s715_app.py` the REAL app on a scratch database with made-up rows (16 green on manojz; the live file 14 red, 2 keep green); `rehearse_s715.sh` R1–R7 green; an independent cold review three rounds (R1: make refused its own --expect, lines dated the sorting day — F-1138; R2: no Clinic/NK box after a type change — F-1139; R3 SAFE).

**20.7 · The battery's payment and scrap.** A battery bill's payment goes on the bill's *Paid?* on the desk (date, amount, cheque no., Cheque); the money for the old batteries goes in *Old battery ₹* on the fitting (*Correct a battery entry*, the owner's), and the place's cost reads price − old battery (B-0105, place 9 *Clinic inverter*, 04/05-Nov).

**20.8 · Open.** F-1136 (B-0250 never read; the box's own record first); the desk read live in use; D838's second part (X-ray film and Others lines — new storage, the parent's `xray_film.py` reads `assets.db`); S715's review notes (moving a mixed Variety challan voids its NK lines; a delisted supplier strands NK lines; rates in a manager's JSON).

*(v12's header, retained:)* SCAN APP SYSTEM BOOK — v12 — what the scan app is, where it lives, how it is changed — brought current at the S355 close (the project's thirteenth session, 26 → 28-Oct-2026)

*v12 supersedes v11 in full. §19 below is what S355 changed; v11's text (its §18 and the older text after it) stands after it, read with §19's corrections — above all §19.6's pins and §19.3's doors on the desk. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 19 · Added at v12 — S355 (26 → 28-Oct-2026): the month end's small points (S670), the Variety flow on the Stationery page (S674, D797)

**19.1 · The month end's small points (S670_PROCROOM_SMALL_POINTS_R2; S656 the same bytes, frozen, never installed).** `procroom.py` VERSION S670. One pre-match rule, `photo_lines_for(rd, items, slines)`, decides which product lines a month-end photo is matched against — the active and rare products, and a retired product only when that very scan already holds a line for it — and is used in the same breath by `match_paper`, `month_view`, `photo_editor` and `check_photo`, so the four screens never disagree. The month view says a quantity in words beside each matched line and marks whether the scan's lines fit the products it was read against (`fits`); a rate typed into *Its scan* is kept across the page in the browser's `sessionStorage` (key `s656rates<paper id>`, a `{t, s, r}` record restored only when the URL's `scan=` is the stored scan and within two minutes), so a wrong tap loses nothing. `ensure()` adds `proc_use.lkey` to a table built before it. A slip Shavez sent twice is counted once. F-1032: S656's own walk refused its install on the box because one check (N6) counted every `proc_use_slip` row — Shavez's real saved slips — instead of the walk's own; S670 counts rows dated in its own made-up year and first clears `proc_use`, `proc_use_slip` and `proc_count` in the scratch copy. **A walk on a live copy assumes nothing about the live rows.**

**19.2 · The Variety flow (S674_VARIETY_FLOW, D797) — his ruling of 28-Oct on the mock-up `S355_STATIONERY_FLOW_MOCKUP`.** Variety Stationers supplies the clinic and NK Pathology on one random run of challans; their bills and estimates come about once a year; the rates are theirs. From the start day (`stationery.suppliers_from`, set at install to the install's day in IST) **every challan from a listed supplier** (`stationery.suppliers`, supplier keys through `clinic_papers._supplier_key`, `|` apart; Variety seeded by the install's data step `seed_suppliers_step`, which calls `ensure_path` first) **lands on his Stationery page** whichever lane the scanner chose, and is sorted there **line by line**: the product typed, picked from the list or added on the spot (`resolve_product`); *For* Clinic or NK (`stationery_line.side`); the quantity and unit; a rate when the paper carries one. A clinic line feeds the clinic's stock exactly as before (`_counted_sql` counts clinic lines only); an NK line goes to the NK ledger, kept apart from the stock and never counted into it. A supplier's bill or estimate is never offered to sort (`listed_papers(goods=True)`; `sort_save` refuses a non-goods paper) — it is **joined** to a statement instead. A paper a person already sorted elsewhere is skipped; `_place` raises rather than overwrite a group a person set on the desk; *Leave as it is* (`/stationery/leave`) is the door out for a paper that is not Variety's after all.

**19.3 · The desk and the staff screen.** While Shavez's sorting desk is on, a listed supplier's challan is not his to group: `sorting_desk.waiting()` skips a listed challan (`_s674_listed()`), `_s568_post` refuses `st_lines` for it (a Hinglish refusal), and the desk's void is wrapped in `DeskError`. Shavez sorts Variety's lines on his own screen `/stationery/sort` (`staff_sort_page`, STAFF_WORDS, Roman Hinglish, **no rate shown**); the rate stays the owner's. `void_lines` raises on a line that is already on a statement (`stmt_id` set), so a re-save on the desk can never void a line that is on a statement or paid — the first review's finding, closed before the publish.

**19.4 · The account and the statement.** The supplier account (`account_view`, `account_rows`, `nk_rows`) shows every sorted line in four states — **unbilled → on statement → billed → paid** — Clinic and NK apart, with the lines still without a rate counted on their own. **The monthly statement is made by the clinic, automatically** (`stmt_make` for a month `ym`; table `stationery_stmt`): challan by challan in Variety's own challan numbers, each with *bill to: Clinic* or *bill to: NK Pathology*; a mixed challan is marked and names which products bill where, with the closing line asking Variety to bill the two separately (`stmt_text`, `_group_by_paper`, `stmt_lines_for`). The statement is *sent* (`stmt_sent`; the WhatsApp button needs Variety's phone on the parent's Vendors table — `supplier_phone` reads it read only), *their bill joined* (`stmt_join` — their estimate or bill scanned and read; the rates filled in from it), *paid* once (`stmt_paid`), or *voided* before it is sent (`stmt_void`, its lines back to unbilled). A line is never on two statements. Routes: `/stationery/sort`, `/stationery/sort/save`, `/stationery/supplier`, `/stationery/statement/make|sent|void|join|paid|<sid>`, `/stationery/leave`; all in `s674_block.py`'s text inserted into `stationery.py` before the mount (`ensure_s674` builds the table and columns on first run; `menu_items_s674` adds the page's entries).

**19.5 · What the scan app does NOT do here.** It does not reconcile Variety's bill against the statement — he settles with Variety; it does not carry a pharmacy supplier (the pharmacy lane stays the Sanjeevni side's, D689 item 2); NK's own scans do not go through the clinic's Stationery page (his 07:48 ruling) — only a listed supplier's goods do, and the NK side of them. The Stationery tab stays under clinic consumables (D730).

**19.6 · The pins at this close (DECLARED-PENDING until the 29-Oct bundle).** `procroom.py` `e51c00a1` · `stationery.py` `3a22c6bb` · `sorting_desk.py` `35fdd6c5`. Unchanged: `asset_register.py` 63a8b15b · `clinic_papers.py` 89a3cd0a · `claude_reader.py` 1277e80d · `claude_reread.py` ed7023d2 · `asset_machine.py` 7dbd5e0c · `batteries.py` bb082b4c · `xray_costs.py` 5823bae2 · `scanner_widget.js` b936f0f3 · `/root/shared/scan_checks_s441.py` 10787cbf. F-1040: S674's read pin for `procroom.py` was hashed from the chat's copy after S670 had moved the file; the server line refused at its pins before anything moved. **After a kit of the same session moves a file, every later kit re-hashes its read pins from the newest bytes.**

**19.7 · How the kits were proved.** Each walked on the REAL app in the cloud workspace (every part it mounts, Flask's test client, a fresh database with made-up rows dated in a made-up year, a negative control that must go red — S670 N1–N6 + S1; S674 V1–V23 + K1–K2, MUST_RED on every V) and again inside its installer on the box on a copy of the live database; S674's pages rendered in a real Chromium (`kit/browser_s674.py`) at desktop and phone widths for the owner and for Shavez. Each read cold by an independent review until SAFE before its publish was named (S674 two rounds: the first found three ways a line could be counted or voided twice — all closed and walked).

**19.8 · Open.** The flow's first live use with him (the first challan sorted, October's statement made and sent, their estimate joined); Variety's phone on Vendors (his); the procedure goods flow on the same pattern when he says; recent scans by scan date (a mock-up when he asks); S651's and S633's minor points when a kit touches those files; F-1013 (orthotics on clinic slips, flagged).

*(v11's header, retained:)* SCAN APP SYSTEM BOOK — v11 — what the scan app is, where it lives, how it is changed — brought current at the S352 close (the project's twelfth session, 25-Oct-2026)

*v11 supersedes v10 in full. §18 below is what S352 changed; v10's text (its §17 and the older text after it) stands after it, read with §18's corrections — above all §18.5's pins. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 18 · Added at v11 — S352 (25-Oct-2026): the count door, the reader's photo size, the clearer duplicate (parent_S349_1, F-1003, D761)

**18.1 · The count door (S648).** `GET /scanapp/procroom/morning/api/open` (the app's own route `/procroom/morning/api/open`, registered by `procroom.py`): read only, GET only, `Cache-Control: no-store`. The signed-in login (the scan app's session or the portal's `clinic_sso` cookie, `asset_register.current_user`): the owner always; a manager only while *Kal ke procedures* is switched on (`proc.morning`). It answers `{ok: true, open: <days still to fill>, slips: <slips>, text: 'Kal ke procedures: <n> din baaki (<m> parchi)', from: <floor>}`; nothing waiting → `open` 0 and *Kal ke procedures: koi din baaki nahi*. Signed out (401), refused (403), switched off for the staff (200) and the slip book unreadable (503) answer `{ok: false, why}` with **no `open` field** — the parent's *Aaj ka kaam* line (its S652, `aaj_duties.json`) reads a missing field as *the door did not answer*. No cross-origin headers: it is called from the browser on the same origin.

**18.2 · *Baaki din* from the floor.** `open_days(db)` reads the parent's slip book once (read only) from the floor — the setting `proc.morning_from`, unset = **2026-10-01** — to yesterday: X-ray / Proc slips, state ok, at least one procedure; a slip Docterz's report does not have (*nahi hua*) left out once that day's report has come; a slip with a live saved record left out. One computation for the door, *Baaki din* on *Kal ke procedures* (oldest first; each day a link — `_day_arg` opens any day back to the floor, past the 60-day window) and his page's *Worth a look* line (*<n> procedure slips since 01-10-2026 not filled on Shavez's morning screen yet (<d> days)*, fail-soft). Proved equal day by day to the old per-day rule (`fin_day` + `saved_use`). `not_done_refs` is left whole on purpose (a slip saved before the floor that Docterz later did not have must still leave the counts).

**18.3 · The reader's photo size (S649, F-1003).** `claude_reader._block` sends a photo over `IMAGE_MAX` (3.7 MB) through `_smaller`: Pillow in this process when it imports, else the venv python `TURN_PY` (`/root/wa/venv/bin/python3`; `-I`, the photo on stdin, a JPEG of at most `IMAGE_MAX` back — longest side 2400 px, quality 85 → 70 → 55), exactly as `turn_file` already turned scans. The service runs the system `python3`, which has no Pillow (F-53) — that was F-1003's cause. The stored scan is never changed; a photo under the limit and every PDF go byte for byte; when neither python can shrink it, the old answer stands (*photo too large to send*). Such a photo now also reaches the S618 *how does each page lie* check, so a sideways one in the pharmacy lane is turned upright as a new stored file. HEIC is not read (the reader takes JPG, PNG, WEBP, PDF).

**18.4 · The clearer scan of a duplicate (S651, D761).** `scan_checks_s441.clearer(db, keep, drop)` (S441.2) decides, wherever two scans are one paper — `asset_register._mark_dup` (the checker's Duplicate tap, the after-reading triple guard, the image guard at intake — which never swaps, the new scan not yet read — and the desk's held-paper *same*), `scan_checks_s441.answer()` (the owner's *same* on Scan ka kaam) and the sure double-scan rule: **the scan with item lines is kept over one with none**, and only when: the clinic's own lanes (not pharmacy — its copies are the Sanjeevni side's); both read; the same lane, kind, doc_kind, person (`pe_who`) and month; the scan given up untouched — not approved or set aside, no joined page, not a rescan and none of its own, no other copy pointing at it, no record of the scan app on it (any `bill_id` / `*_bill_id` column; an X-ray mark), no person's step after the scan (desk saves, joins, challans, payments, group / kind / lane / month changed, a rescan, *not a duplicate*, a Scan ka kaam answer), no link in the finance database by `asset_bill_id`, `scan_bill_id`, `scan_id`, `done_bill_id` or by stamp in `scan_ref` / `stamp` (read from the live schema at S352; an unreadable finance database or an unknown `*scan*` column → no swap; the installer refuses on one). After a swap `settle_swap()` closes the kept scan's amber, its open question and its verdict about the scan set aside; no door sets a scan aside onto one already set aside onto it; `_mark_dup`'s swap runs in a SAVEPOINT. The words: *"<kept> kept; <other> is set aside as its second scan."* Papers already set aside stay as they are.

**18.5 · The pins at this close (DECLARED-PENDING until the 26-Oct bundle).** `procroom.py` `f6578535` · `claude_reader.py` `1277e80d` · `/root/shared/scan_checks_s441.py` `10787cbf` · `asset_register.py` `63a8b15b` · `sorting_desk.py` `bb206e5d`. Unchanged: `clinic_papers.py` 89a3cd0a · `claude_reread.py` ed7023d2 · `asset_machine.py` 7dbd5e0c · `stationery.py` b6ce217a · `batteries.py` bb082b4c · `xray_costs.py` 5823bae2 · `scanner_widget.js` b936f0f3.

**18.6 · How the kits were proved.** The device shell has no Flask; each walk ran in the cloud workspace on the bundle's code (code only, never a patient file) with made-up rows and a made-up finance database, and runs again inside its installer on the box on a copy of the live database. S651's first review found the rule dead because the walk's made-up scans lacked the reading's `filled` mark — **made-up rows carry every mark the live flow writes.**

**18.7 · Open.** The reviews' small points on `procroom.py` (Runbook v270 §2C item 3); S651's minor points (§2C item 4); F-1013 (orthotics on clinic slips, flagged).

*(v10's header, retained:)* SCAN APP SYSTEM BOOK — v10 — what the scan app is, where it lives, how it is changed — brought current at the S346 close (the project's eleventh session, 24 → 25-Oct-2026)

*v10 supersedes v9 in full. §17 below is what S346 changed; v9's text (its §16 and the older text after it) stands after it, read with §17's corrections — above all §17.6's pins. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 17 · Added at v10 — S346 (24 → 25-Oct-2026): the procedure room's orders, month end and morning screen (D773 Kits 2 and 3, D774, D782, D783)

**17.1 · Orders on the desk (S635).** `procroom.py` gives a Procedure-room paper a role, kept in `proc_paper` (`role` slip / order, the order it is against, the book page): *Dr Manoj's order* counts nothing and keeps its lines; a slip's *Against order* is pre-chosen — his newest order at most 14 days before it with no slip yet —, and *Fill the lines from this order* copies the order's lines as suggestions (nothing saved until Save; a slip nothing could be read from is filled from its pre-chosen order by itself). `sorting_desk.py`'s panel carries the role, the order select, the book page and the fill link; `_s634_post` hands its body to `procroom.save_lines(…, extra=)`. A paper re-sorted out of Procedure room loses its role with its lines (voided, kept). No rupee and no rate on the desk.

**17.2 · Orders and deliveries on his page.** `order_state()`: *ordered n days ago* · **awaiting — n days** (no slip after his days, 3 to start, under *Your list and allowances*) · **part came** with each difference · *delivered*; **no order** for a slip of Yuvika's (or with no supplier read) scanned from the floor `procroom.orders_from` (the S635 install moment, UTC) — older slips are never called "no order". *Worth a look* names both.

**17.3 · The month end (S635, his only)** `/procroom/month?ym=YYYY-MM`. *Add photos* (JPG, PNG, WEBP or PDF; the same photo twice refused), kept in the uploads folder's `procroom_month/` (never deleted; a photo taken off the month stays, struck through) and listed in `proc_photo`. Each is read in a background thread by `claude_reader.read` (unchanged); a waiting photo is called stopped only when nothing of its month was read for 10 minutes; *Read again* per photo. Matching (`match_paper`): the slip's day and supplier, then `fits()` — a photo folds into a scan another photo was checked onto only when every product of the photo is on the scan and none in a greater quantity; a photo that does not fit is always counted. The table: day · its scan (or *not scanned*, or *scanned later as B-xxxx*) · that scan's order · quantities (*same* or each difference) · rates against the last for that product and brand · the amount; **To pay Yuvika for the month**; the month's scanned slips no photo shows. *Save* puts his rates on the scan's lines, or his changed lines replace the scan's (the old kept, voided); *not scanned* is kept as a photo slip, voided if the paper is scanned later and chosen — counted once.

**17.4 · Kal ke procedures (S637; D774)** `/procroom/morning[?day=YYYY-MM-DD]` — Roman Hinglish, a manager or the owner; for the staff only while `proc.morning` is on (**on since 07:0x IST 25-Oct, the owner's switch on his page**). It reads the parent's finance database **read only** (`sqlite3 … mode=ro`, env `FINANCE_DB_FOR_SCANS`): `slip`, `slip_item`, `owner_service`, `owner_service_item`, `clinic_day_line`, `clinic_day_revenue`, `patient_ref` — yesterday's X-ray/Proc slips with a procedure; those with a Docterz procedure line that day are to fill, the rest greyed *nahi hua* (before Docterz's report, all shown). Each procedure's kit is his rate page's items (size × count, a tick, one of two), pre-filled from the last time that procedure was entered; the gloves by his allowance per procedure (`proc.gloves_cast`, `proc.gloves_ili`; the clavicle bandage is neither). Field keys `p<idx>_<k>`, so R and L of one procedure keep their own lines (`proc_use.lkey`). **One Save** writes only the slips the page showed (`refs`, hidden); a slip written after the page opened is told back (*page dobara kholein*); an unchanged slip is not rewritten; an earlier record voided, kept. *Baaki din*: the last 7 days still to fill (`CATCHUP_DAYS`) — **to be widened to October from 01-10 (S352, the parent's ask)**. `?day=` opens any of the last 60 days. Tables `proc_use_slip` (one per slip: the slip book's own id and number, `grp` the procedure groups), `proc_use` (lines with `kitkey`, `lkey`), `proc_count` (his shelf counts). No patient detail is stored.

**17.5 · Used, stock, Order now, the match (S637).** On his page: used in the period (from the morning screen), his last shelf count, the stock now (count + bought after it − used after it; gloves in pairs, bought in boxes of `proc.gloves_box`), **Order now** under the reorder level on his list, a count to type per product; the **month-end match** — casts and slabs, injections and other procedures done, and each month-end product bought per ten procedures against the year. A slip saved before Docterz's report that Docterz then does not have is left out of every count and named in *Worth a look*.

**17.6 · The ILI rule (S643; D782).** `ili_kit()`: a procedure that reads as an injection (ILI) by its group or name and has no items of its own on his rate page takes the items of the first item-bearing procedure of his injection group — the injection, one of two, and the D600 drape tick; his rate page is untouched and an item he later adds there wins. **D782:** gloves are not compulsory on an ILI — `proc.gloves_ili` is **0** (his setting); Shavez adds gloves on a slip when used. The ILI injections are bought and billed at the Sanjeevni pharmacy, billed to the procedure — here they are a count of use by name, never a procedure-room purchase.

**17.7 · Reaching it (D783).** Today: Shavez through his portal's *Asset Register* tile → the scan app's menu → *Kal ke procedures*; the owner through *Assets & papers* → *Asset Register* → the menu (*Procedure room*). The parent's **S646_PROCROOM_TILES** (`portal.py`, `tile_grants.json`) adds a direct tile for each; its FETCH line in Shavez's *Aaj ka kaam* will read this app's count door `GET /scanapp/procroom/morning/api/open` (`{ok, open, text}`; no `open` when refused or signed out) — **to be built at S352.**

**17.8 · Pins at v10.** `procroom.py` `7b936d6f` (S643; DECLARED-PENDING until the 26-Oct bundle; S637's `ad0815e1` confirmed by the 25-Oct bundle) · `sorting_desk.py` `ca9fda74` (S635, confirmed) · unchanged: `asset_register.py` 068440f7 · `clinic_papers.py` 89a3cd0a · `claude_reader.py` 10118909 · `claude_reread.py` ed7023d2 · `asset_machine.py` 7dbd5e0c · `stationery.py` b6ce217a · `batteries.py` bb082b4c · `xray_costs.py` 5823bae2. Undo lines: each kit's README (`deploy_kits/S635_PROCROOM_ORDERS/`, `S637_PROCROOM_MORNING/`, `S643_ILI_KIT/`).

**17.9 · Open.** The count door and October's *Baaki din* (S352, first); F-1003 (the reader's size limit — the month end's photos too); D761's clearer duplicate; the reviews' small points (Runbook v267 §2C item 5); F-1013 (orthotics on clinic slips, flagged).

# SCAN APP SYSTEM BOOK — v9 — what the scan app is, where it lives, how it is changed — brought current at the S345 close (the project's tenth session, 23 → 24-Oct-2026)

*v9 supersedes v8 in full. §16 below is what S345 changed; v8's text (its §15 and the older text after it) stands after it, read with §16's corrections — above all §16.5's pins. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 16 · Added at v9 — S345 (23 → 24-Oct-2026): the procedure-room goods, Kit 1 (D773)

**16.1 · The part.** `/root/assetapp/procroom.py` (S634), mounted by one guarded hook at the foot of `asset_register.py` after `sorting_desk`; absent or broken, the app runs as before (no menu item, no desk panel). Its tables (additive, its own `ensure()` at mount): `proc_item` (name, unit, how counted — per patient / month-end match / allowance —, state — in use / rarely used / retired —, brands, other spellings, reorder level, order), `proc_slip` (a slip known only from his photo: day, supplier, note; voided, never deleted), `proc_line` (a paper's line — keyed on the bill's id and `created_at`, never on `bill_items.id` — or a photo slip's: name, brand, quantity, unit, product or none, *ask*, **place**, the rate read from the paper `rate_read`, **his rate** `rate`; a re-save voids the old lines and writes new ones). His list was seeded once by the installer (30 products, the key `procroom.seed_s634`); he added *Disposable needle 18 No* (31).

**16.2 · The desk.** With *Procedure room* chosen, the box **Procedure room lines** (in English, as the desk is): each line read from the paper, pre-chosen by its words or other spellings (a suggestion; an orthotic word pre-places the line at Sanjeevni), its quantity, brand and place — Procedure room · Home use (Dr MK) · Clinic equipment · OT (surgery cases) · Sanjeevni (orthotics, flagged on his page). A Procedure room line needs a product or *Not on the list — for Dr Manoj*; a line kept elsewhere may carry its name only; *+ Add to the list* is the owner's alone. An untouched suggestion with no quantity read is left out and said so (never blocks the Save). **No rupee and no rate** in the box or in the JSON a manager receives for a paper in Procedure room, suggested to it, or Yuvika's (the stationery panel is not sent for those); an unsorted, unsuggested printed bill of another supplier still carries S568's stationery panel (by decision). His rate follows a line by its number and product across later Saves, and a rate he cleared stays clear. A paper re-sorted out of Procedure room has its lines voided.

**16.3 · What counts.** Computed when read, by `stationery._paper_sql`'s own rule for the group *procedure*: a paper's lines while it is a live paper in Procedure room or a challan / estimate joined into one; a bill only when no challan / estimate is joined into it; a photo slip's lines while it is not voided. The month is `clinic_papers.MONTH_OF` (the papers page's own); the day shown is the bill's date when it is a date, else the IST scan day.

**16.4 · His page** `https://followup.dr-manoj.in/scanapp/procroom` (the owner only; `?ym=YYYY-MM`, `?fy=YYYY`): *Worth a look* (a rate changed for a product and brand; orthotics on clinic slips; lines without a rate; lines waiting for his list) · By product · By month for the financial year (slips, scanned, only a photo, Procedure room, all places) · Kept elsewhere · Slips and their rates (a rate box per line; *Void* on a photo slip) · *+ A slip from a photo* (or *Scanned as B-xxxx*: the lines onto that paper, which must be in Procedure room) · Rarely used and retired · His list (add, edit, rarely used, retire, in use) and the gloves allowance (`proc.gloves_cast`, `proc.gloves_ili`, `proc.gloves_box`). Doors: `POST /procroom/item`, `/slip`, `/rates`, `/void`, `/allow` — all the owner's. The April–September 2026 history is in (entered through these doors from his browser).

**16.5 · Pins at v9.** `sorting_desk.py` 43658394 · `asset_register.py` 068440f7 · `procroom.py` a641f640 (new) — equal to the 24-Oct bundle; the rest as §15.6. Undo: the kit's README (`deploy_kits/S634_PROCROOM_LIST/`).

**16.6 · Open.** Kit 2 (the order scan, order ↔ delivery, the month-end WhatsApp check) and Kit 3 (Shavez's next-morning screen, use, stock, *Order now*, the month-end match) — at his word after 22:30 IST 24-Oct. B-0176 waits on the desk.

---

*(v8's header, retained:)*

# SCAN APP SYSTEM BOOK — v8 — what the scan app is, where it lives, how it is changed — brought current at the S341 close (the project's eighth session, 22 → 23-Oct-2026)

*v8 supersedes v7 in full. §15 below is what S341 changed; v7's text (its §14 and the older text after it) stands after it, read with §15's corrections — above all §15.6's pins and §15.7's open items. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 15 · Added at v8 — S341 (22 → 23-Oct-2026): the battery page made clean, the X-ray year, the Machines list holds machines (D766 … D769; F-1003 … F-1005)

*Both kits of S341 were built, walked and rehearsed **in the chat** (D765) and read cold by an independent reviewer before the publish — S632 three times (two blockers found and fixed, the second introduced by the first fix: F-1005), S633 once with a re-read of its corrections. The data was put right through the pages' own doors in the owner's logged-in browser, at his word; sub-agents read the screens and the papers; the scans moved browser-to-server, never through the assistant's workspace (D656).*

### 15.1 · Batteries: correct or remove a saved battery; one bill for many (S632, D766)

- **`POST /batteries/fitfix`** (`fix_fit`, owner only) — the *Correct a battery entry* card on a place: a saved fitting's fitted / taken-out dates, supplier, make, Ah, set, warranty months, price and old-battery amount; only the fields sent change. Dates are checked against the page's own order of the place's fittings (neighbours taken from the list as it stood before the change).
- **Entered by mistake — remove:** sets `voided_at` (kept, never deleted); the previous entry is put back in use, or runs on to the next one's fitting.
- **One paper may be the bill of more than one battery** (the old refusal removed); its cost then reads *(the whole bill)*.
- `sup1` treats `B.L.Computers` as B.L. Computers; a fifth group **`machine` — Machine batteries** (a machine's own battery, e.g. the FDR detector's, no UPS backup check); *Change this place* takes the group, the upkeep and its months; the linked machine record's scans shown on the place (owner); *yours only* printed once; `confirm()` texts read from data attributes; a new machine-group place starts with a blank supplier; the desk's offer pre-selects a place only when one payer holds the paper.

### 15.2 · X-ray costs: the financial year from April (S633, D767)

- **This financial year** (open at the top): April (`FY_START_MONTH`) → the current month, one row per month — films, AMC and service, batteries, papers marked, total; the current month bold; the year's total.
- **Spread:** an AMC / CMC / insurance cover with a cost is spread evenly over its months (`_span`, `_s633_spread`; the last month takes the paise left over); a cover with a cost and no till-day says *not spread*. A battery's price less the old battery's amount is spread over its place's usual life, or to its taken-out month.
- **Film purchases by size** (`film_ledger`): every film bill of the year, oldest first — date, size, boxes, rupees, and the running boxes and rupees of that size; a size summary with the per-box price (none when a line has no amount — `noamt`).
- **Film lines on a Machines record** (`POST /xray/film`, owner; table `xray_film_line`, additive, made at mount): a record that looks like a film bill takes its lines and counts with its date's films; a record that is also a desk film paper counts there, once (`_desk_twin`, `_counted_film`); a film record's own bill is not counted again under Papers marked (`fa_bills`).

### 15.3 · The Machines list holds machines (D768, data)

- Before the sorting desk (August) a scan could only be kept as a Machines record, and a machine's purchase price is never counted — so consumable bills kept there were outside every count (F-1004).
- Such a bill becomes a desk paper through **Add a paper from a file** (`/desk/add` — the record's scan fetched and posted by the owner's browser), is read or typed through the paper's own Edit form, saved to its section by the desk's own Save, and only then is the record deleted at the owner's word.
- **Rule:** the Machines list holds machines; a bill of a consumable is a desk paper. An AMC record (record 13, the digital X-ray's) stays — it is a cover's record.

### 15.4 · The reader's size limit (F-1003, OPEN)

- A phone photo over about 4.5 MB returns *"read failed"* from the reader, and *Read again* fails the same way. Until a fix: type the header and lines through the paper's Edit form. The fix (a smaller copy for the reader, the stored scan unchanged — or the paper saying *too big to read*) touches the shared `claude_reader.py` / `claude_reread.py`: a PLANNED line first.

### 15.5 · Procedure-room consumables — mock-up, NOT BUILT at v8 (D769)

- The owner's need: a product list against which a challan's quantities are entered, because the handwriting is often unreadable by Claude or Sarvam.
- **Mock-up** (Design artifact `3Doc4wew9qUonpFxZtDD7W`; its files in `03_WORKING_PAPERS\S341\`): (1) on the sorting desk, for a Procedure-room paper — *Procedure room items on this paper*: a product picked from the list, the quantity typed, the unit, the rate from the bill when it comes; the reader's reading shown grey as a hint; *+ Another line*, *+ A product not on the list*; saved with the desk's own Save. (2) The owner's *Procedure room consumables* page — the year's total, products on the list, challans still without quantities; by product (unit, usual supplier, bought, rupees, last rate); each product's every purchase with its running total; *+ Add a product* (renamed or retired, never deleted once used).
- **Waiting on the owner:** only what is bought, or a shelf count too (like stationery)? the gloves' size? — then *final*. Installed switched off.

### 15.6 · Pins at the S341 close (all confirmed by the 23-Oct bundle)

`batteries.py` bb082b4c · `xray_costs.py` 5823bae2 · `asset_machine.py` 7dbd5e0c · `stationery.py` b6ce217a · `clinic_papers.py` 89a3cd0a · `asset_register.py` 2bb28600 · `sorting_desk.py` 377adbca · `scanner_widget.js` b936f0f3, `claude_reader.py` 10118909, `claude_reread.py` ed7023d2 (the Sanjeevni chat's, unchanged). **This project's DECLARED-PENDING: 0.** **Drift:** `batteries.py` 4 (the next patch reads it whole and consolidates first), `xray_costs.py` 1, `asset_register.py` 1, `sorting_desk.py` 1, `clinic_papers.py` 3, `stationery.py` 2, `asset_machine.py` 2.

**The way back:** S633 — `\cp /root/assetapp/xray_costs.py.bak_S633_22e59f5a /root/assetapp/xray_costs.py` (the `xray_film_line` rows stay; additive); S632 — `\cp /root/assetapp/batteries.py.bak_S632_b2cbb41e /root/assetapp/batteries.py` (the fixes made through `fitfix` stay as data); each then `systemctl restart assetapp`. The order back is S633 → S632, then v7's.

### 15.7 · Open at the S341 close

- **D769 — procedure-room consumables** (the next chat's first job, after the owner's two answers and *final*).
- F-1003 — the reader's size limit.
- Records 45, 46, 50 — deleted at the owner's word once his lab consumables bills from April 2026 are on the desk.
- S633's minor points: a film line with no amount; a twin that is an awaiting challan later joined; the *not spread* words; sizes in centimetres; film records with no purchase date not flagged.
- Waiting on papers, never guessed: the Vento's battery; the DTH lab's online UPS battery (B.L. Computers' bill); the second Panasonic AC's bill.
- Carried: D761's keep-the-clearer-scan rule (`_mark_dup`, `scan_checks_s441.answer`); B-0163 Rs 0 until its bill; *Many items on one screen* OFF until his tap; `misread_date` 400 days vs the month rule's 12.

---

*(v7's text follows, whole.)*

# SCAN APP SYSTEM BOOK — v7 — what the scan app is, where it lives, how it is changed — brought current at the S337 close (the project's seventh session, 22-Oct-2026)

*v7 supersedes v6 in full. §14 below is what S337 changed; v6's text (its §13 and v5's whole text after it) stands after it, read with §14's corrections — above all §14.7's pins and §14.8's open items. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 14 · Added at v7 — S337 (22-Oct-2026): four kits built in the chat (D756, D764, D765; F-976 … F-980)

*Every kit of S337 was built, walked and rehearsed **in the chat** — not by the API-credit runner — at the owner's word (D765, 14:07 IST: "do the previous session pending build inside this chat only. Do not use API for this"). Each was read cold by an independent reviewer (a sub-agent of the chat, given the code and the requirements, not the builder's conclusion) before the publish, and every blocker and correction was fixed in place. Facts below are read from the kits in `deploy_kits/` and the session's live reads.*

### 14.1 · The Variety challans as stationery history (S623, D756; live 14:42)

- Data only, `history_s623.py` in its kit: the six Variety Stationers challans (B-0003, B-0013, B-0109, B-0114, B-0133, B-0163) as `stationery_line` rows in `save_lines`' exact shape; **one day and one 12:00 IST time per paper** (the challan date — all before the 18-Oct counts, so the nine counted stocks stand); line numbers = each paper's reading position, checked on the box by a word and the quantity; B-0013's ring file and token re-written (token 100 → 1); gates per paper; one transaction with a stock guard (every item moves exactly as its lines account for); `by_whom` *history (Variety challans, S623)*; the key `stationery.history_s623`; `--undo` (voids, never deletes; marks the key *undone*; leaves a paper a person re-saved or took off Stationery) and `--verify`.
- Live: A4 paper 21, File folder DC-217 3, X-ray envelope 500, Token 1; October fed by B-0109, B-0114, B-0133, B-0163.

### 14.2 · Batteries: *Out of warranty* (S624, F-977)

- `batteries.place_view`: a battery past its warranty and not yet at its usual life reads **Out of warranty since dd-mm-yyyy** (grey), never OK. *Due for replacement*, the 30-day warranty amber, *Bill awaited* and upkeep keep their order before it.

### 14.3 · Machines: a cover's or a part's paper afterwards (S624, F-978)

- `asset_machine._row_paper` and two routes: `POST /assets/<id>/covers/<cid>/paper` (`s624_cover_paper`) and `POST /assets/<id>/parts/<pid>/paper` (`s624_part_paper`) — the spends' link box copied; the `_writer` gate (owner; a manager only while `machine.on`); `paper_from_box`'s refusals (pharmacy, a patient's, a copy, a page); the fingerprint `bill_created_at`; a voided cover and a removed part refused. B-0203 linked to the FDR machine's AMC cover by it.

### 14.4 · Stationery: packets of N (S624, F-979)

- `stationery.pack_of`, `pack_check`: a line in pieces (or no unit) whose quantity is a whole multiple of an item counted in *packet of N* — the desk Save's words say *"Check: … type <packets> instead and Save again."*; the owner's Stationery page marks *check the quantity (B-____)* for this month's such lines. Nothing is changed in the stock; the desk's own JavaScript (in `sorting_desk.py`) is unchanged by design.

### 14.5 · The month: a bill counts in its own month; the day is kept; the late mark (S625, S627; D764)

- **The one rule** — `clinic_papers.MONTH_OF`, read by The month, the desk's lists and rates, X-ray costs and stationery. Switched by `settings papers.month_from_bill_date` (the install moment, UTC `datetime('now')` form; date-shaped only; absent or `off` = the old rule). A paper scanned since then whose `bill_month` is its IST scan month (the intake's default) and whose bill is dated in an earlier month, not more than 12 months back and never later, counts in **the bill's own month**. A person's earlier month still wins. **A person's choice of the scan month does not hold a back-dated bill there** (the owner's open question, F-1002).
- **The paper's own page** says *"Month: July 2026 (the bill's own date — scanned as October 2026; to count it elsewhere, choose an earlier month below or correct its date)"* (`asset_register._s625_counts`).
- **The day** — `asset_register._s625_keep_day` in `asset_edit`: the form's month/year dropdowns keep the record's own day when the month and year are unchanged (purchase, cover start, EMI start). A new machine, or a changed month, takes the 1st as before.
- **The late mark** (S627) — `asset_register._set_late` (run after every reading, every desk Save and every date or month change) marks a paper the rule counts in an earlier month than its IST scan month `late_for` that month; `heal_s627.py` filled the empty marks of papers scanned since the switch-on; the desk's *The month* page states the rule.
- **Seen by the reviews, not changed:** the desk's challan amber and pre-tick follow the bill's month now; `misread_date` allows 400 days back, the rule 12 months; the purchases page's late count counts scans.

### 14.6 · The real scan app in the chat's own workspace (how S337 walked)

- `asset_register.py` at its live byte is rebuilt from the kit that last moved it (S618's `make_s618.py` edits on the bundle's FROM byte gave `70e35b10` exactly); with the six parts (`clinic_papers`, `sorting_desk`, `asset_machine`, `stationery`, `batteries`, `xray_costs`) it imports and serves under Flask's test client on a made-up database (`ASSETS_DB`, `ASSETS_UPLOADS`, a made-up key file, `read.claude` off). A fresh database lacks columns later kits' data steps added on the box (`bills.page_of`, `bills.mixed`) — the walks add them on their scratch copy.
- Each kit's `walk_*_app.py` runs the same way on the box, on a COPY of the live database, with made-up rows dated 2031, and its control on the FROM files must go red.

### 14.7 · Pins at the S337 close (each the installer's read-back; DECLARED-PENDING until the 23-Oct bundle)

`batteries.py` b2cbb41e · `asset_machine.py` 7dbd5e0c · `stationery.py` b6ce217a · `clinic_papers.py` 89a3cd0a · `asset_register.py` 2bb28600 (S625 f21ae7ca → S627) · `sorting_desk.py` 377adbca · `xray_costs.py` 22e59f5a (unchanged) · `scanner_widget.js` b936f0f3 and `claude_reader.py` 10118909 (the Sanjeevni chat's S618, unchanged here). **Drift:** `asset_register.py` 1 and `sorting_desk.py` 1 (both read whole on 22-Oct by the reviews).

### 14.8 · Open at the S337 close

- **D766 — the battery page made clean** (the next chat's first job: read every place, fitting, paper and field through the owner's browser; fix data through the page's own doors; a kit for code; ask only for what no paper shows).
- Asset 12 (the retired duplicate battery record) — the owner's question; asset 7 deleted by him.
- F-1002's question (the scan month on a back-dated bill).
- D761's rule for this project's files (keep the clearer scan of a duplicate — `_mark_dup`, `scan_checks_s441.answer`), from the Sanjeevni chat.
- The handwritten challans of the clinic lanes read by Claude (from the Sanjeevni chat, 19-Oct).
- Carried from v6: the X-ray page and Jasoria's old-battery amount; B-0163 Rs 0 until its bill; *Many items on one screen* OFF until his tap.

---

*(v6's text follows, whole.)*

# SCAN APP SYSTEM BOOK — v6 — what the scan app is, where it lives, how it is changed — brought current at the S323 close (the project's sixth session, 18 → 22-Oct-2026)

*v6 supersedes v5 in full. §13 below is what S323 changed; v5's text stands whole after it, and its §12.5 (S575 "not built"), §12.6 switches, §12.8 pins and §12.10 open items are read with §13's corrections. No patient number, no person's figure, no vendor's amount, no secret and no number of any kind (F-185) is in this file.*

## 13 · Added at v6 — S323 (18 → 22-Oct-2026): the battery setup, X-ray costs, many stationery items (D736, D738, D756)

*Every kit of S323 went through the same steps as S318's: built by the parent's Agent SDK runner (`D:\Downloads\_kbtools\agent_build\run_build.py`, D727) on the owner's API credits; its brief read cold first (R1, binding in v2); the kit read cold before the publish (K1 SAFE); published by his double-click and installed by his one server line. The facts below are read from the kits in `deploy_kits/`, the runner's reports `claude_code_briefs/REPORT_S575/582/585.md`, the 22-Oct bundle and the session facts of the S323 chat.*

### 13.1 · Battery first setup (S575, 18-Oct ~09:4x; S571's open item closed)

- **Old battery — no bill** (and **no card** on the Jasoria form): stored in S571's own columns as `bill_id=NULL`, `bill_created_at='none:old-battery'`; any past date up to 15 years back, never the future. No *bill awaited* badge, no B.L. reminder, not in the awaited total; the desk does not offer it a new B.L. paper. The history reads *"no bill (old battery)"*. A bill can still be linked later from *The battery now — its papers*.
- **Show older / other papers** (any supplier, any date, the desk's visibility rules, at most 300) and **Find by stamp** (B-0162, B162, b-162 through `sorting_desk._s566_stamp_form`); one refusal line for every case; `candidates()` and `_pickable()` unchanged.
- **How many batteries? — set** for an online UPS with no count (owner only); *set of N* shows once known.
- **First setup** (owner only): every place with no battery recorded, one line each (Fitted on, Batteries in the set, Bill).
- **The data as the owner entered it (his browser, as owner):** 16 places — 14 fitted; the Vento and the DTH lab open (Y120). *Reception PC* → **Medical PC**, *Second PC* → **Lab PC**. A new place **X-ray detector (FDR) battery** in the Online UPS group (its fitting's bill is B-0204). The Digital X-ray set of 8 fitted 28-04-2026 (by his server line of 12:43 IST 18-Oct; backup `assets.db.bak_S323_xray`); the NK Pathology and DTH lab sets of 3. Each place linked to its machine record; machine records 7 and 12 retired as duplicates.

### 13.2 · X-ray costs (S582, 18-Oct ~16:1x; D736)

- **The ruling (D736):** a paper keeps its one group AND may be counted for the X-ray department; each rupee once.
- **Where:** `https://followup.dr-manoj.in/scanapp/xray` (`xray_costs.py`, NEW; mounted by `batteries.py`, guarded — a failure leaves the Batteries pages as they were). **Owner only**; in the menu right after Batteries. Routes `/xray` and `/xray/mark`.
- **The page:** *X-ray expenses — <Month YYYY>*, previous / next month, *₹ this month · ₹ since <the first month>*, and four folds:
  - **X-ray films** — The month's own *X-ray films* section, through `sorting_desk`'s own selection and sum;
  - **Papers marked for X-ray** — marked by stamp; counted only when The month counts the paper, in The month's month; otherwise listed *not counted: <why>*; a Personal paper shows but does not add;
  - **Machines marked for X-ray** — their service / repair spends and their covers (never the purchase price); a date that is not a full date is listed under *Date not read*;
  - **Batteries of the X-ray places** — each fitting's price by its fitted date.
- **The ticks:** *Machines — which count for X-ray* and *Battery places — which count for X-ray*; likely ones are listed first as *looks like X-ray — tick to count*; **the system never ticks one** (D664).
- **Each rupee once:** a counted spend, cover or fitting claims its paper only when the paper's fingerprint matches; a claimed paper shows at no amount; two rows on one paper both say *check*.
- **A mark never changes a paper, machine or battery place** — only `xray_mark` (kind, ref_id, ref_created_at; one live mark per record) is written, every mark audited in `desk_audit`.
- **The data:** marked B-0163 and the places *Digital X-ray* and *X-ray detector (FDR) battery*; the FDR AMC ticked by the owner.
- **Seen, not built:** Jasoria's old-battery amount is not netted; B-0163 adds Rs 0 until its bill comes.

### 13.3 · Stationery — many items on one screen, X-ray, Void, Shavez's sheet (S585, 18-Oct ~17:00; D738)

- **The opening stock** is the owner's first count of 18-Oct 14:5x IST (nine items: Register 192 / 104 / 72 pages, Copy — Classmate 72 pages, Small copy — Anmol 96 pages, Clear bag (economy), Clear bag (premium), Ring file RBU-400, Cheque book folder). The list holds 13 items; the two copy items carry their sizes since 22-Oct (D756). Variety Stationers is *A bill now and then*.
- ***Stationery diya*, many items** (staff, Roman Hinglish, the owner's mock-up `claude_code_briefs\S585_MOCKUP_Main.dc.html` as the specification): *1 · Kisko diya?* (Lab · Reception · Sanjeevni · Clinic · **X-ray**), *2 · Kya aur kitna diya?* (every active item with its shelf stock, − / number / +), ONE *Save karo (N)* — all or none, through the existing `issue()`. Behind **`stationery.many`, absent = OFF**; the switch is a card at the top of the owner's Stationery page (`POST /stationery/many`), not on the *Switches* card. OFF, the one-item screen is S568's byte for byte; ON, it stays at `/stationery/diya?one=1`.
- **X-ray is a place** everywhere issues are counted.
- **Void** (owner only): a line stays, struck through, audited, and leaves the stock; voiding an issue made before the latest count does not change the stock (said on the page). *Show all issues* lists earlier months.
- **Shavez's sheet:** seven history issue lines (`by_whom` `history (Shavez sheet)`, done-key `stationery.history_s585`), each one second before its item's opening count, so the opening stock stands; in their own fold *Earlier issues — from Shavez's sheet (no date)*, never in this month's figures.
- **Papers to the group (his word):** B-0003, B-0013, B-0109, B-0114, B-0133, B-0163 in *Stationery & packaging*. *Stationery diya for managers* (`stationery.issue_on`) ON.

### 13.4 · The FDR AMC and two back-dated bills (19 → 22-Oct, data only)

- The **FDR AMC cover** on machine 13 (AMC, Fujifilm India Pvt Ltd, 19-07-2026 … 18-07-2027, remind 30 days).
- **B-0203** — the Fujifilm AMC quotation standing as the bill (*Clinic equipment*, dated 14-07-2026, paid 14-07-2026 by NEFT, its month set to **July** by hand).
- **B-0204** — the Shail Healthcare battery tax invoice (dated 07-08-2026, paid 14-07-2026 by NEFT, month set to **August** by hand), linked as the FDR battery fitting's bill.
- The AMC's GST tax invoice was asked for by email from the owner's personal Gmail (~10:4x IST 22-Oct); scanning it is his (Y121).

### 13.5 · The Variety challans as history — briefed, NOT BUILT at v6 (S623, D756)

- **The ruling (D756, 22-Oct 06:31 and 12:09 IST):** the six Variety challans entered as received history dated on each challan, before the opening count; *A4 long notebook 192p* = Register 192 pages; *Copy Anmol* = Small copy — Anmol 96 pages (24 × 18 cm), the 72-page copy is Classmate (24 × 18 cm); *My Clear Bag* = Clear bag (premium); the NK Pathology estimate books stay out; the token line = 1 packet.
- **Kit S623_STATIONERY_CHALLAN_HISTORY:** brief v2 `claude_code_briefs\S623_STATIONERY_CHALLAN_HISTORY.md` (`aada3d74`); R1 `03_WORKING_PAPERS\S323\S623_BRIEF_R1.md` (`8cfeea39`, binding). PLANNED on `stationery.py` `18268ff0` + the `assets.db` data step. Prefer no code change. One stamp per paper (its challan date 12:00 IST; B-0013's two existing lines restamped to it); each new line takes its paper's own reading line number; every row marked `history (Variety challans, S623)` with an `--undo`; the token fix = void + a new line of 1; each line its item's own unit; a paper not in *Stationery & packaging* is skipped and printed; done-key `stationery.history_s623`. 13 new lines plus the token fix; the four uncounted items checked by their move.

### 13.6 · The switches at v6

| switch | where | state at v6 |
|---|---|---|
| `stationery.many` — *Many items on one screen* | the card at the top of `https://followup.dr-manoj.in/scanapp/stationery` (owner only) | **absent = OFF** (Y119) |
| `stationery.issue_on` — *Stationery diya for managers* | the *Switches* card, `https://followup.dr-manoj.in/scanapp/` | **ON** (his tap, S323) |
| `desk.on`, `machine.on`, `batteries.on` | the same card | not changed by S323's kits (v5 §12.6) |
| `scan.cv`, `scan.lanes5` | the same card | ON |
| `read.claude` — Claude reading | `https://followup.dr-manoj.in/scanapp/admin` | on while the key and the credit hold |

### 13.7 · Pins, drift and the way back at v6

| file | pin | rests on | drift |
|---|---|---|---|
| `/root/assetapp/batteries.py` | `775471e6f7f4b8356142aafccdccfddd` (S582) | equal to the 22-Oct bundle | 2 (S575, S582) |
| `/root/assetapp/xray_costs.py` | `22e59f5a275d687bae767da8bf776a6a` (S582, NEW) | equal to the 22-Oct bundle | 0 |
| `/root/assetapp/stationery.py` | `18268ff04b37af8143be1e3395ec5854` (S585) | equal to the 22-Oct bundle | 1 (S623 planned) |
| `/root/assetapp/sorting_desk.py` | `110335eac5a9792ebe52620ee676a13c` | equal to the 22-Oct bundle | **8** since S551 — read whole before the next patch |
| `/root/assetapp/clinic_papers.py` | `6db07c12a8ba5ab0123db2a5bee0fa7b` | equal to the 22-Oct bundle | 2 |
| `/root/assetapp/asset_machine.py` | `7d4fdffce01a28fd7e5cc2c4f2aeeb74` | equal to the 22-Oct bundle | 2 |
| `/root/assetapp/asset_register.py` · `scanner_widget.js` · `claude_reader.py` | moved by the Sanjeevni chat's **S618** (10:54 IST 22-Oct; its kit names TO `70e35b10…` · `b936f0f3…` · `10118909…`) | that chat's board line and the 23-Oct bundle | `asset_register.py` **8 + 1** — over the line |
| `/root/shared/scan_quality.py` | NEW by S618 (`16fb2402…`) | that chat's | — |
| `/root/assetapp/claude_reread.py` | `ed7023d22e725b5f4e0a700494059e2b` (S601) | equal to the 22-Oct bundle | — |
| `/root/finance/packs.py` (the parent's) | moved by the parent's S621 / S622 from `e46264b8` | the parent's board line | the parent's |

**The way back.** Each kit's README carries its one undo line; the order back is **S585 → S582 → S575**, then v5's. S585's undo copies `stationery.py.bak_S585_d11d7183` back — and, BEFORE it, `python3 -B /root/assetapp/stationery.py --history-void <assets.db>` voids Shavez's seven lines (`voided_by` `undo S585`, never deleted) if they must leave the page; S582's copies `batteries.py.bak_S582_40eb8a91` back and moves `xray_costs.py` aside (`xray_costs.py.undone_S582`); S575's copies `batteries.py` back. All end with `systemctl restart assetapp`, typed with `\cp -p` past the alias. `xray_mark` and the owner's entered data stay after an undo (additive).

### 13.8 · The API credit and the runner

- **USD 185.48 at 06:4x IST 18-Oct, valid to 18-Nov-2026** (v5 §12.7). The runner spent **USD 25.74** on S323's three kits by its logs: S575 8.79 · S582 9.87 · S585 7.08.

### 13.9 · Kit history, continued

S575 (18-Oct, publish `349d774a` 09:33, installed ~09:4x) · S582 (publish `52d2ed05` 16:18, installed ~16:1x) · S585 (publish `7dc19cf1` 16:59, installed ~17:00) — each after an independent cold review (K1 SAFE). S623 (22-Oct) briefed and reviewed, not built.

### 13.10 · Open at v6

- **This project's:**
  - **S623** (§13.5) — the runner line, K1, the install, the live read;
  - **F-976** the machine Edit form resets the purchase day to 01 · **F-977** a battery past its warranty shows OK · **F-978** no door to link a cover's paper afterwards · **F-979** the stationery match ignores the item's unit · **F-980** a back-dated bill counts in its scan month;
  - the X-ray page does not net Jasoria's old-battery amount; B-0163 adds Rs 0 until its bill comes;
  - `sorting_desk.py` and `asset_register.py` read whole before their next patch;
  - carried: the old `/papers/month` page's held double; F-909's note; D720; S532's placed papers.
- **The parent's:** `packs.py` (S621 / S622); the portal tile; the clinic's purchase bills into the pack (waits by his word); Shavez's sorting duty.
- **The Sanjeevni chat's:** S618's scan-app files; medicine suppliers' challans and bills (D689 item 2).
- **His:** Y119 *Many items on one screen* ON when happy · Y120 the Vento and DTH lab battery dates · Y121 Fujifilm's tax invoice · the remaining *Switches* taps for Shavez · Y83 · the DTH lab's payer, only if he raises it.

---
*(v5, retained whole below — read with §13's corrections.)*

*(v5 H1, retained:)* SCAN APP SYSTEM BOOK — v5 — what the scan app is, where it lives, how it is changed — brought current at the S318 close (the project's fifth session, 15 → 18-Oct-2026)

*v5 supersedes v4 in full. §12 below is what S318 changed; v4's text stands whole after it, and its §11.8 switches, §11.11 pins and §11.13 open items are read with §12's corrections. No patient number, no person's figure, no secret and no number of any kind (F-185) is in this file.*

## 12 · Added at v5 — S318 (15 → 18-Oct-2026): four kits live, batteries and stationery (D730)

*Every kit of S318 went through the same steps:*
- *built by the parent's Agent SDK runner (`D:\Downloads\_kbtools\agent_build\run_build.py`, D727) on the owner's API credits;*
- *its brief read cold first (R1, binding in v2);*
- *the kit read cold before the publish (K1, then a fix round in place and K2 where K1 asked for one);*
- *published by his double-click and installed by his one server line.*

*The facts below are read from the kits in `deploy_kits/`, the runner's reports `claude_code_briefs/REPORT_S563/566/568/571.md` and the 18-Oct bundle.*

### 12.1 · The tidy round (S563, 15-Oct ~19:08)

- **F-902:** a set-aside paper shows *"Already set aside on <date> — Restore?"* on the desk. One shared restore (`POST /desk/api/restore`, audit `desk_restored`) returns it to Waiting, never straight to accepted.
- **The old *Bills awaited* page** (`clinic_papers.py`) filters a patient's or a Personal challan, as the desk does.
- **The owner's Delete** of a receipt or statement voids the payment that paper proves and clears `assets.bill_id`.
- **A statement** pays the invoices, with its total first.
- **Machines:** one machine per paper, under a lock. The stamp box refuses a copy or a page. An old AMC past its own renewal date reads *lapsed*.
- **The widget's Adjust stage** after a page is deleted (N7) — inside the intake-only branch of `scanner_widget.js`; all seven surfaces were walked.
- **`clinic_papers.py`** was read whole and consolidated (drift 6 → 0).

### 12.2 · The last fixes (S566, 16-Oct ~06:59)

- **Every waiting non-pharmacy paper reaches the desk.** B-0009 (Construction, waiting since 11-Sep) had been on no list.
- **A restored set-aside paper** of a filed-straight lane (construction, personal expense) re-enters through the duplicate check (S563 N5). A held double (D710) is never counted twice on The month or home.
- **The old challan close / delete / join doors** refuse a Personal challan to a non-owner, and any patient challan, on the server (S563 N6). A closed challan's desk Save keeps it as a record and takes it off Waiting.
- ***Bills awaited*'s count equals its rows.** Home's *Spend this month* equals The month.
- **Dates:** a date is never stored half-read (no *14/10*). The old edit page refuses only a partial date that is newly typed. *Approved by* shows only when the paper was approved.
- **Machines:** the Contract column is blank, never *None*.
- **`/scanapp/desk?open=`** takes the stamp in any common form (B-0162, B162, b-162) as well as the record number.

### 12.3 · Stationery & packaging (S568, 16-Oct ~12:15; D730 (2), (3))

- **The group:** *Stationery & packaging* is a clinic-consumables group on the desk.
- **The owner's page** is `https://followup.dr-manoj.in/scanapp/stationery` (`stationery.py`, mounted by `asset_register.py`). It holds:
  - the item list with rates (*+ Add item*; also *Add to the list* from a desk line);
  - each item's stock, its low-stock level and a rate-differs flag;
  - the optional monthly count (the first count is the opening stock).
- **Stock in:** the matched lines of a bill or challan count **once** (a bill joined to its challans adds nothing twice), and **only while the paper is still a live paper in Stationery & packaging**. Re-sorted, moved, set aside or rejected, it stops adding (K1 C1). Stock is computed when read.
- **Stock out:** the staff screen ***Stationery diya*** `https://followup.dr-manoj.in/scanapp/stationery/diya`. It follows the owner's mock-up line by line (artifact `8VXHG1F62EvN6LqBEi5e9k`, *Issue*): *Kya diya* · *Kitne* · *Kisko* (2 × 2: Lab · Reception · Sanjeevni · Clinic) · one Save → *"Ho gaya — … Stock mein ab N."* It is behind `stationery.issue_on`, **absent = OFF** for managers.
- **The mixed tick:** a challan carrying clinic and lab goods together can be marked (`bills.mixed`); the owner says the mixing will stop.
- ***Add a paper from a file*** (owner / manager, on the desk) takes a PDF or a photo only.
  - **Aumni Crafts** is filed on the pharmacy lane with kind ***Pharmacy expense*** (never *Pharmacy*), marked paid by Dr MK's card.
  - Sanjeevni's four readers (`scan_register`, `purchase_app`, `porders`, `order_sheet`) read `kind='Pharmacy'` only, so it never reaches the Marg pairing. Invoices are added by hand until the Janitor picks them up from his Gmail.
- **The accountants' pack** (the parent's `/root/finance/packs.py` `048d2ad8` → `e46264b8`, `build_bundle` only): **`COALESCE(doc_kind,'bill')='bill'`** — only bills and invoices. Estimate slips and paid-on-challan papers stay internal (D730 (3)).
- **Tables (additive):** `stationery_item`, `stationery_line`, `stationery_move`, `stationery_count`; `bills.mixed`.
- **Round 0 was cut off by a PC restart at 10:15:43 IST.** It was resumed by S568_RESUME after proving nothing live had moved (F-908).

### 12.4 · Batteries (S571, 16-Oct 14:19; D730 (1))

- **Where:** `https://followup.dr-manoj.in/scanapp/batteries` (`batteries.py`, mounted by `asset_register.py`; in the menu after Machines). Its routes are `/batteries`, `/batteries/place/<id>`, `/batteries/fit/<id>`, `/batteries/link` and `/batteries/done`.
- **15 places, seeded by name only** (F-185), in four groups:
  - **Online UPS:** Digital X-ray (clinic) · NK Pathology (paid by NK Pathology) · DTH lab (payer shown *"to confirm"* — never guessed);
  - **Small UPS:** Reception PC · Second PC · Lab analysers · Home DVR + router (owner only);
  - **Generator and inverters:** Generator · Clinic inverter (2 batteries) · Home inverter (2, owner only);
  - **Vehicles** (owner only): Carnival · Wagon R · Vento · Scooty · Bike.
- **What each place carries:** its group, payer, supplier preset, warranty months (B.L. 12; Jasoria from the card), usual life (car 42, two-wheeler 30, inverter 54, UPS 30, generator 30 months; editable) and *Set of* (the batteries in the set).
- ***New battery fitted*** (one form):
  - **B.L. Computers:** the bill comes with the battery, or the battery reads *bill awaited* until a paper is linked.
  - **Jasoria:** the price, the old-battery amount, the net, and the warranty months typed from the card.
  - **Linking a paper:** the picker lists the same supplier's papers of the last 90 days. A B.L. or Jasoria paper on the desk shows *"Battery fitted at <place> on <date> — this bill?"* and one tap links it. **Linking never changes the paper's lane, section or status (D664).**
  - **On saving,** the previous battery goes into the history with its removed date.
- **Reminders** are computed when read and shown as one ***Batteries*** card on Renewals:
  - warranty ending within 30 days;
  - usual life reached;
  - a B.L. bill still awaited after 30 days;
  - upkeep — inverter water every 3 months, UPS backup check every 3 months, generator start monthly. A *done* tap resets each.
- **A new UPS, inverter or vehicle in Machines** gets its battery place by itself, once.
- **Who sees what:**
  - the owner sees all of it;
  - managers see clinic and lab places only, and only while **`batteries.on`** is ON (absent = OFF). With it off, a manager also gets no desk offer (K1 C1);
  - a paper hidden from the viewer shows no amount and no link in a place's history;
  - reception never sees it.
- **Tables (additive):** `battery_place`, `battery_fit`, `battery_upkeep`, two indexes, and the setting `batteries.since`.

### 12.5 · Battery first setup — briefed, NOT BUILT at v5 (S575)

The owner's ask of 06:02 IST 18-Oct: *"…for many UPS, I only have a date when the batteries were renewed … Online UPS has variable number of batteries…"*

- **Kit S575_BATTERY_SETUP:** brief v2 at `claude_code_briefs\S575_BATTERY_SETUP.md` (`9cf7fc7f`); R1 `03_WORKING_PAPERS\S318\S575_BRIEF_R1.md` (`99057249`, binding). It is PLANNED on `batteries.py` `9a0054ac` only. It adds:
  - ***Old battery — no bill*** (and *no card* on the Jasoria form), stored as `bill_id=NULL`, `bill_created_at='none:old-battery'`, with any past date up to 15 years back. There is no awaited badge and no B.L. reminder, and all three "awaited" decisions honour it;
  - ***Show older / other papers*** and ***Find by stamp*** (`sorting_desk._s566_stamp_form`), under the desk's visibility rules, with one refusal line for every case. `candidates()` and `_pickable()` are unchanged;
  - ***How many batteries? — set*** for an online UPS with no count (owner only; *set of N* shows even before a battery is recorded);
  - an owner-only ***First setup*** fold, listing the places with no battery recorded, one line each.
- No data step; it restarts `assetapp` only.

### 12.6 · The switches at v5

| switch | where | state at v5 |
|---|---|---|
| `desk.on` — *Sorting desk for Shavez* | the *Switches* card (owner only), scan app home `https://followup.dr-manoj.in/scanapp/` | absent = OFF |
| `machine.on` — *Machine pages for Shavez* | the same card | absent = OFF |
| `batteries.on` — *Batteries for Shavez* | the same card (S571) | **absent = OFF** |
| `stationery.issue_on` — *Stationery diya for managers* | the same card (S568) | **absent = OFF** |
| `scan.cv`, `scan.lanes5` | the same card | ON |
| `read.claude` — Claude reading | `https://followup.dr-manoj.in/scanapp/admin` | on while the key and the credit hold |

### 12.7 · The API credit

- **USD 185.48 left, valid to 18-Nov-2026** (read from the Console at 06:4x IST 18-Oct; the 15-Oct grant; the 13-Oct grant expired on 17-Oct).
- **Claude reading** stops by itself only when the credit runs out (S550), and then Sarvam reads alone. *v4 §11.10's "after 17-Oct" is superseded by this credit.*
- **The runner** spent USD 44.97 on this project's four kits, by its logs: S563 9.67 · S566 12.42 · S568 8.58 (round 0 has no cost line) · S571 14.30.

### 12.8 · Pins, drift and the way back at v5

| file | pin | rests on | drift |
|---|---|---|---|
| `/root/assetapp/sorting_desk.py` | `110335eac5a9792ebe52620ee676a13c` (S571) | equal to the 18-Oct bundle | **8** since S551 — read whole before the next patch |
| `/root/assetapp/asset_register.py` | `c39c084eabf52daa0da9cc6720fc7aa7` (S571) | equal to the 18-Oct bundle | **8** since S551 |
| `/root/assetapp/batteries.py` | `9a0054ac073ccaa1252b426c5a9d408f` (S571, NEW) | equal to the 18-Oct bundle | 0 (S575 planned) |
| `/root/assetapp/clinic_papers.py` | `6db07c12a8ba5ab0123db2a5bee0fa7b` (S568) | equal to the 18-Oct bundle | 2 since S563's consolidation |
| `/root/assetapp/stationery.py` | `d11d718392782d4a7a8b9c233363a526` (S568, NEW) | equal to the 18-Oct bundle | 0 |
| `/root/finance/packs.py` (the parent's) | `e46264b85f22563f3e0d8643597e1d58` (S568) | equal to the 18-Oct bundle | the parent's count |
| `/root/assetapp/asset_machine.py` | `7d4fdffce01a28fd7e5cc2c4f2aeeb74` (S563) | equal to the 18-Oct bundle | 2 |
| `/root/assetapp/scanner_widget.js` | `10a8bb296944542278a06827c4d09c18` (S563) | equal to the 18-Oct bundle | 5 since S441 |
| `/root/assetapp/claude_reader.py` · `claude_reread.py` | `3894dc23…` · `d9b75e78…` | equal to the 18-Oct bundle | 0 · 1 |
| `/root/assetapp/static/opencv.js` | `ff1e10e7…` (S523) | never in a bundle (F-860) | — |

**Backups on the box:**
- `.bak_S563_<from8>`, `.bak_S566_<from8>`, `.bak_S568_<from8>` and `.bak_S571_<from8>` beside each replaced file;
- `packs.py.bak_S568_048d2ad8`;
- `assets.db.bak_S563_20261015_190827`, `…_S566_20261016_065920`, `…_S568_20261016_121503` and `…_S571_*`.

**The way back.** The scan app has no all-off file of its own; each kit's README carries its one undo line. The order back is **S571 → S568 → S566 → S563**, then v4's.
- **S571's undo** copies `sorting_desk.py` and `asset_register.py` back and moves `batteries.py` aside (`batteries.py.off_S571`).
- **S568's undo** copies three files back, moves `stationery.py` aside, restores `packs.py` and restarts `clinic-finance` too.
- **S566's and S563's undos** copy their files back.

All end with `systemctl restart assetapp`, typed with `\cp -p` past the alias. New tables and columns stay after an undo (additive).

### 12.9 · Kit history, continued

S563 (15-Oct, publish `a8ca1b6b` 19:08) · S566 (16-Oct, `421014e1` 06:58) · S568 (16-Oct, installed ~12:15) · S571 (16-Oct, installed 14:19) — the publishes of 16-Oct midday are interleaved with the Sanjeevni runner's own in `.git/logs/HEAD`; each kit installed by the owner's own server line after an independent cold review (K2 SAFE for S566, S568, S571; K1 SAFE for S563).

### 12.10 · Open at v5

- **This project's:**
  - **S575** (§12.5) — the runner line, then K1 / K2, the install, and his *First setup*;
  - `sorting_desk.py` and `asset_register.py` read whole before their next patch;
  - the old `/papers/month` page (out of the menus) still counts a held double;
  - the rehearsal's end check should also leave out cron-written finance pages (F-909, S571 K2 note);
  - D720 when he asks;
  - S532's placed papers (tighten, never loosen).
- **The parent's:**
  - `packs.py` `e46264b8` — build only from that byte;
  - the portal tile *Asset Register — Clinic assets & AMC* → *Scan app & assets*;
  - the clinic's purchase bills into the pack (D710 (2), F-859 — waits by his word);
  - Shavez's sorting duty when `desk.on` is on;
  - the Aumni Crafts invoice pickup from his Gmail (the Janitor's).
- **The Sanjeevni chat's:** Aumni Crafts papers sit on its lane as kind *Pharmacy expense*, never a Marg-pairing scan; medicine suppliers' challans and bills are its side of the challan flow (D689 item 2).
- **His:**
  - the four switches for Shavez and the managers;
  - Y83;
  - after S575, recording his batteries under *First setup*;
  - the DTH lab's payer, only if he raises it.

---
*(v4, retained whole below — read with §12's corrections.)*

*(v4 H1, retained:)* SCAN APP SYSTEM BOOK — v4 — what the scan app is, where it lives, how it is changed — brought current at the S315 close (the project's fourth session, 14 → 15-Oct-2026)

*v4 supersedes v3 in full: §11 below is what S315 changed; v3's text stands whole after it (its §10.5 "to build", §10.6 pins and §10.8 open items are read with §11's corrections). No patient number, no person's figure and no secret is in this file.*

## 11 · Added at v4 — S315 (14 → 15-Oct-2026): five kits live, one road

*Every kit of S315 was built by the parent's Agent SDK runner (`D:\Downloads\_kbtools\agent_build\run_build.py`, D727) on the owner's API credits, read by an independent cold review before the publish (fix rounds revised the same kit in place), published by his double-click and installed by his one server line. The facts below are read from the kits in `deploy_kits/` and the runner's reports `claude_code_briefs/REPORT_S551/555/557/559/560.md`.*

### 11.1 · The sorting desk (S551, D722; corrected by S555, S559, S560)

- **Where:** `https://followup.dr-manoj.in/scanapp/desk` — `/root/assetapp/sorting_desk.py`, mounted by `asset_register.py`. For the owner and Shavez only; reception never.
- **The page, side by side:** the waiting papers on the left (newest first, folds away) · the scan large in the middle (the browser's own viewer; *Turn ↻* turns the view only) · on the right *What was read* (S560: folded to one line — supplier · no. · date · ₹amount · *edit ▾* — that opens in place), the paper's kind, one *Where does it go?* list, and one **Save — next paper** that files the paper, accepts it (a challan waits for its bill) and opens the next without reloading.
- **One screen (S560, D728 (1)):** the destinations are a compact grid under *Clinic consumables · Clinic expense · My expense — Dr MK / Dr Bhawna · Handed over · Documents · Not here*; a *more ▾* cue shows when the panel would scroll. Measured in headless Chrome: everything on screen at 1366 × 768, at a 1366 × 620 viewport and at 1920 × 1080; at 1280 × 720 only *Not here* is below the fold, with the cue.
- **The destinations** (D722): Procedure room · X-ray small · X-ray 11 × 14 · Others; Implant stock · Clinic equipment · Construction work; Personal expense as *Dr MK* / *Dr Bhawna* · Personal (owner only); Pharmacy — Sanjeevni · NK Pathology; Resumes · Miscellaneous; *A patient's paper — surgical case pack* (set aside, out of every total, never read again); *A page of another paper*; *Blank — discard*.
- **The kinds:** Bill · Estimate slip · Challan (S551) · **Receipt · Statement** (S560; `bills.doc_kind` takes `receipt`, `statement`). Claude's reading pre-chooses Receipt or Statement only when its text says so and its own kind is `other`; nothing is saved without a person's Save (D664).
- **Nothing is guessed:** a suggestion is shown, never saved; Yuvika is never pre-selected; a section, or whose expense a paper is, is set only by a person's Save; an accepted paper can be changed on the desk and the change is audited (`desk_audit`).
- **The corrections (S555):** Save always on screen; dates shown and typed dd-mm-yyyy (stored ISO); the misread-date flag only for a date before 2015-01-01, more than 7 days after the scan, or more than 400 days before it; the owner's own name read as the supplier pointed out (the same own-name list as `clinic_papers.suggest()`), with *Claude read: <name> — use it*; a grey *Claude read: … — use it* under Supplier, Bill no, Date and Amount when Claude's value differs (never for pharmacy, never a Personal paper to a manager, never *made out to*).
- **Opening a given paper (S559):** `/desk?open=<id>` or `?open=B-0125`, by the desk's own visibility rule (never pharmacy; Personal only for the owner); every non-pharmacy paper row in the app leads there.
- **The papers to put right (S560), at the top of *Waiting*, one tap each, by rule:** *Set aside as blank, but it reads as a bill — restore?*; *This looks like a receipt*; *This looks like a statement*; a Resumes-like paper filed as a consumable. *No — leave it* takes a paper off the list.
- **API routes:** `/desk/api/list`, `/desk/api/paper/<id>`, `/desk/api/find`, `/desk/api/save` (POST), `/desk/api/fix` (POST, S560), `/desk/api/payment/void` (POST, S560), `/desk/switch` (POST, owner).

### 11.2 · Bills awaited, the implant stock ledger, the month (S551)

- **Bills awaited** `https://followup.dr-manoj.in/scanapp/desk/awaited`: challans by supplier; each supplier set once to *Monthly bill* (Gaurav Traders — amber if no bill by the 10th of next month; a one-tap join), *A bill now and then* (Variety Stationers — no amber; tick the open challans) or *Paid on challan* (Elegans — the final paper, its payment noted); others amber after 15 days. Challans are counted by quantity; S560 prints each challan's items. A patient's challan is never here (S551 fix C2); a Personal challan never reaches a manager (C4).
- **The implant stock ledger** `https://followup.dr-manoj.in/scanapp/desk/implants`: per supplier owed · paid · balance; *Note payment* (voided, never deleted); *Checked against their statement up to today*. Since S560 its *Paid* also adds the payments recorded by receipts and statements — each record counted once.
- **The month** `https://followup.dr-manoj.in/scanapp/desk/month`: section by section (Procedure room · X-ray films · Others · Implant stock · Construction work · Clinic equipment), *Kept apart* and *Not in the totals*; since S560 *paid N / unpaid M* per section and the Construction card's *N bills · M marked for the accountant*. It replaces the two old history pages in the menus; `/papers/month`, `/papers/challans` and `/purchases` stay reachable by address with their banners.

### 11.3 · Receipts, statements and one payment record (S560, D728)

- **A receipt** answers *Pays which bill?* — the supplier's bills (and challans turned final) of the last 180 days not yet fully paid, the likely one pre-ticked only when exactly one has the same amount within 60 days; or *No bill — paid directly*; or *A statement*. Its payment boxes: date, amount, Cash · Cheque · Bank / UPI, cheque / ref no. Save records the payment and **files** the receipt beside the bill it pays (status *Filed*, captured) — **never accepted, never in a total or a pack**.
- **A statement** carries its period, total and payment, and *Which invoices does it cover?* (pre-ticked inside the period, ± 7 days offered); *Ticked ₹X of statement ₹Y — difference ₹Z*, with *An invoice may not be scanned yet.* when Z ≠ 0. Save records **one** payment covering the ticked invoices, each up to what it still owes, oldest first. A receipt may be the statement's proof — no second payment.
- **One payment record:** `paper_payment` + `paper_payment_bill` (fingerprinted by `bill_created_at` / `proof_created_at`, so a re-issued id inherits nothing). A re-save **changes** the payment already recorded (old allocation rows voided and kept, audited `payment_changed`) — never a second one (fix B1). An allocation is capped at what the bill still owes. *Paid?* on a Bill marks it paid directly (*"Paid on dd-mm-yyyy — change?"*). A receipt or statement re-saved as another kind voids its own payment (fix C4). The old bill page's Approve refuses a receipt or a statement (fix C3).
- **Where paid shows:** the desk, the old bill page (*Paid dd-mm-yyyy · ₹ · mode · no.* with the receipt's scan), All papers (*Paid* / *Part-paid*), the month, the implant ledger.

### 11.4 · Construction's tick and pack item 8.4 (S560, D728 (2) — the parent's file)

- `bills.to_accountant` (0 by default): a tick *Send to accountant* only on a Construction-work paper whose kind is Bill; audited; forced off for an estimate slip or a challan.
- **The parent's `/root/finance/packs.py`** (`build_bundle` and the item-8 list only, under a PLANNED line; RELEASED at install at `048d2ad8`): every bundle leaves out receipts, statements and challans still awaiting their bill; NEW item **8.4 · Scanned bills: Construction bills marked for the accountant** (`subgroup='construction'`, kind Bill, ticked, not rejected, any lane, the pack's own month rule); a ticked construction bill is in 8.4 only, never also in 8.1 / 8.2 / 8.3 (fix C1). The installer proves the pack loaded: `/finance/healthz` 200 and no `packs NOT mounted` in the clinic-finance journal since the restart (fix C2).

### 11.5 · Each machine's page (S557 — "the final kit"; D719 kit c)

- **Where:** `https://followup.dr-manoj.in/scanapp/assets/<id>` — `/root/assetapp/asset_machine.py`.
- **At the top:** one cover line (*Covered: AMC by <provider> till dd-mm-yyyy* · *Under warranty till …* · *No cover*; amber in the last 30 days, red once lapsed) and one line of totals (bought for · spent since on N repairs/services · cover paid; no ₹ to a manager where the price is hidden).
- **Three folds:** **Parts** (make, model, serial, fitted on, warranty, its paper; *Replaced / removed* keeps the part in a folded list, never deleted) · **Cover history** (warranty / AMC / CMC / insurance / other, newest first, cost and paper; a mistake voided, never deleted; the old single contract fields shown once, read-only) · **Spends** (from the service log, totals per year; the old *Add service* form keeps working).
- **Renewals:** every live cover and live part's warranty puts **one** reminder on Renewals (`expiries`), kept in `expiry_id`, updated, never duplicated; a heal at every start and when Renewals opens.
- **Its paper:** a *B-____* box on every form (refuses a pharmacy paper, a patient's paper, and for a manager a Personal paper); the paper's page reads *Linked to <machine> as …*; a Clinic-equipment paper offers **+ asset record** (`/bills/<id>/machine`), pre-filled from the paper and Claude's reading.
- **Re-issued ids (fix BL1):** `asset_part`, `asset_cover` carry `asset_created_at` and `bill_created_at`; `service_logs` carries `bill_created_at`; a row whose machine or paper no longer matches is detached and audited, never deleted; a reminder is the app's own only by three tests (its id, `entity='asset'` for that machine, and an own label prefix).
- **Who:** the owner and managers may add and change; reception never. **`machine.on` absent = off** for managers (they see the page as before).

### 11.6 · One menu, one road (S559)

- **One menu** on every owner and manager page and the desk's pages: *Sorting desk (N) · The month · Bills awaited (N) · Implant ledger · Machines · Renewals · All papers · Vendors · Admin · account · Logout* (`_s559_bar`; N from the desk's own `waiting()`); *Sorting desk* shows to a manager only while `desk.on` is on; *Drafts* and *Staff* out of the menu (Admin gains a Staff card).
- **The home page** opens with *N papers waiting — Open the sorting desk* and *Bills awaited N · Implant ledger · The month*.
- **The old bill page** shows the scan inline, *Open on the sorting desk* (not for pharmacy) and the true badge *Waiting · Filed · Accepted · Set aside*. *All papers* (the old Purchases) has *N waiting on the desk →*; its BACK goes to the scan app's home.
- **Reception's intake, slip and menu are unchanged** (walked byte for byte).

### 11.7 · The double-stamp repair (S559, F-897 — the shared widget)

- `/root/assetapp/scanner_widget.js` `1128ac97` (S559.1), inside the intake-only `cvScan` / `inlineStamp` branches: Save while a page is being adjusted applies the adjustment and saves once; Save always closes the stage; a leftover stage never makes a page; the same pages queued twice within 10 s are queued once; a generation counter stops a late Adjust picture reopening the stage (fix C1); a dropped earlier page keeps the adjustment on the right page (fix C2).
- **Seven surfaces:** the finance app's five and the asset page set neither branch — proven byte-identical in load and save. A finance kit that pins the widget reads `1128ac97`.
- **Left for later:** review note N7 (a page deleted while an Adjust picture still loads).

### 11.8 · The switches

| switch | where | state at v4 |
|---|---|---|
| `desk.on` — *Sorting desk for Shavez* | the *Switches* card (owner only) on the scan app's home `https://followup.dr-manoj.in/scanapp/` and on The month (`POST /desk/switch`) | **absent = OFF** for managers; the owner uses the desk at once |
| `machine.on` — *Machine pages for Shavez* | the same card (S557's fourth line) | **absent = OFF** for managers |
| `scan.cv` — *Smart scanner* | the same card | ON (his tap, 11-Oct) |
| `scan.lanes5` — *Reception buttons* | the same card | ON (his tap, 13-Oct) |
| `read.claude` — Claude reading | the card *Reading the scans — Claude* on `https://followup.dr-manoj.in/scanapp/admin` | on while the key and the credit hold |
| `desk.floor` | set by S551's installer (the install day) | older scans are not flagged on the desk |

### 11.9 · The database (additive only; nothing moved)

- **S551:** `challan_supplier`, `implant_payment`, `implant_check`, `desk_audit`; `bills.paid_on`, `bills.paid_amount`.
- **S557:** `asset_part`, `asset_cover` (with `asset_created_at`, `bill_created_at`); `service_logs.bill_id`, `service_logs.bill_created_at`.
- **S560:** `paper_payment`, `paper_payment_bill` (with `voided_at`, `voided_by`; key `(payment_id, bill_id, voided_at)`); `bills.to_accountant`.
- All inside `assets.db`, which the nightly backup (`/root/state_backup/assetapp_backup.py`) carries.

### 11.10 · The API credits and Claude reading

- Claude reads every new scan first (S550, D723), with Sarvam the fallback; since S555 it never reads a patient's paper. **The owner's API credit expires on 17-Oct-2026: after that Claude reading stops by itself** (*stopped: the credit has run out*) **and Sarvam reads alone** — S550's own switch; nothing to do. Paid credit afterwards is his choice.
- The Agent SDK runner that built S551 … S560 runs on the same credit. Its logs read USD 73.35 for this project's five kits (S551 17.22 · S555 5.28 · S557 12.60 · S559 17.53 · S560 20.72).
- The Claude-vs-Sarvam comparison (`claude_code_briefs/S315_READING_COMPARE.md`) is **parked** at his word.

### 11.11 · Pins, drift and the way back at v4

| file | pin | rests on | drift |
|---|---|---|---|
| `/root/assetapp/sorting_desk.py` | `a4623438f068d8e691b797482bd942ab` (S560) | the installer's read-back — DECLARED-PENDING until the 16-Oct bundle | 4 since written whole (S551) |
| `/root/assetapp/clinic_papers.py` | `88963eacee217e051ae07091648a46d7` (S560) | DECLARED-PENDING | **6** since S530 — read whole and consolidate before the next patch |
| `/root/assetapp/asset_register.py` | `9daed9ea4f2a87e40b43711e472e701f` (S560) | DECLARED-PENDING | 4 since S551's whole read |
| `/root/finance/packs.py` (the parent's) | `048d2ad81abb0271a1cddd31134544bb` (S560) | DECLARED-PENDING | the parent's count |
| `/root/assetapp/asset_machine.py` | `0caec41e655cfd51c2eaf9176ee33365` (S559) | equal to the 15-Oct bundle | 1 |
| `/root/assetapp/scanner_widget.js` | `1128ac975ba2543e1fe9edf7c721d4f8` (S559.1) | equal to the 15-Oct bundle | 4 since S441 |
| `/root/assetapp/claude_reread.py` | `d9b75e784c4a806e941f3d1a243990e1` (S555) | equal to the 15-Oct bundle | 1 |
| `/root/assetapp/claude_reader.py` | `3894dc2358abd875ee61ced7619e1e1b` (S550) | equal to the 15-Oct bundle | 0 |
| `/root/assetapp/static/opencv.js` | `ff1e10e731d08f505fc51eb0271c6c85` (S523) | never in a bundle (F-860) | — |

**Backups on the box:** `.bak_<kit>_<from8>` beside each replaced file (S551, S555, S557, S559, S560 — e.g. `sorting_desk.py.bak_S560_a59fa38d`, `scanner_widget.js.bak_S559_1143c77b`, `packs.py.bak_S560_d86d351a`); `assets.db.bak_S551_*`, `…_S555_*`, `…_S557_*`, `assets.db.bak_S559_20261014_171859`, `assets.db.bak_S560_20261015_125502`.

**The way back:** there is no all-off file of the scan app's own. **Each kit's README carries its one undo line** (the `.bak_` copies back with `\cp -p`, then `systemctl restart assetapp` — S560's also restores `packs.py` and restarts `clinic-finance`); the order back is S560 → S559 → S557 → S555 → S551, then S550 and earlier as v3 §10.6. New tables and columns stay after an undo (additive; nothing old reads them). A database backup is used only if data written after an install must be reversed — say so before using it. *S551's own README prints its undo with `cp -p`; type it as `\cp -p` (past the alias).*

### 11.12 · Kit history, continued

S551 (14-Oct, publish `f3cf959a`) · S555 (`fb851d88`) · S557 (`726b6b21` / `697e8509`) · S559 (`a01a9694`) · S560 (15-Oct, `b55d46d0`) — each installed by the owner's own server line, after an independent cold review.

### 11.13 · Open at v4

- **This project's:** F-902 (*"Already set aside on <date> — Restore?"*); review note N7 in the widget; `/tmp/s560fix*` on the box; the review notes *seen, not changed* in the five reports; `clinic_papers.py` read whole before its next patch; D720 (the family's documents and renewals) when he asks; S532's placed papers (tighten, never loosen).
- **The parent's:** the portal tile *Asset Register — Clinic assets & AMC* → *Scan app & assets*; the clinic's purchase bills into the pack (D710 (2), F-859 — waits by his word); Shavez's sorting duty when `desk.on` is switched on.
- **The Sanjeevni chat's:** Claude's readings of pharmacy papers sit in `claude_reading` for its use; the desk never shows a pharmacy paper; medicine suppliers' challans and bills are its side of the challan flow (D689 item 2).
- **His:** the two switches for Shavez; Y83; paid credit after 17-Oct.

---
*(v3, retained whole below — read with §11's corrections.)*

*(v3 H1, retained:)* SCAN APP SYSTEM BOOK — v3 — what the scan app is, where it lives, how it is changed — brought current at the S314 close (the project's third session, 13 → 14-Oct-2026)

*v3 supersedes v2 in full: §10 below is what S314 changed; v2's text stands whole after it (its §9.6 pins and §9.8 open items are read with §10's corrections). No patient number, no person's figure and no secret is in this file.*

## 10 · Added at v3 — S314 (13 → 14-Oct-2026): four kits live, the final shape settled

### 10.1 · Reception captures; Personal expense with Dr MK / Dr Bhawna (S544, D719 kit a; F-891)

- **The intake:** reception sees four big lane buttons and the Challan button: Clinic · Pharmacy · NK Pathology · Other document. They are behind the setting `scan.lanes5` (`_lanes5_on()`; the admin card *set_scan_lanes5*), **ON since the owner's tap of 13-Oct**. *Personal expense* is offered to him and Shavez only. When OFF, the intake is as before.
- **The lane `owner_expense`** reads **Personal expense** everywhere. Each paper's page asks **Dr MK / Dr Bhawna** (`bills.pe_who`: `'bhawna'`, or NULL = Dr MK; route `/papers/<id>/pe_who`, refused on a Personal-section paper). The papers page has a **Personal expenses** fold (`personal_expenses()`), for the owner and the checker; a manager never sees a Personal-section paper there.
- **The asset category** *Medical Equipment* is now **Dr MK Clinic Equipment** in `CATEGORIES`, and every existing asset was moved by `migrate`.
- **The owner-only guard (F-891):** `_private_s544` / `_bill_or_404` on these doors:
  - `/bills/<id>`, its file and its edit page, the month door, and every bill door that changes a paper;
  - the bills list and the supplier's history (`vendor_view`).
  
  A manager gets 403 on a paper in the `personal` section.

### 10.2 · The scanner finds the paper (S545; F-890)

- **The shared widget** `scanner_widget.js` (seven surfaces) has new code inside the smart-path block only:
  - `quadFromPaper`: the low-saturation bright region; a second Otsu split when the bright class covers more than 75 % of the frame; print required (ink 0.5–50 %); the hull reduced to four corners keeping ≥ 97 %, or `minAreaRect`;
  - `paperQuadOK`: refuses only a shape whose three corners sit on the frame's own corners;
  - `edgesSharp`: a median edge step of at least 12, so a frame-filling page is not cut on a shadow;
  - `cvUpright`: a sideways page turned by its projection profile.
  
  Every OpenCV `Mat` in the 0.3 s live loop is deleted. The finance app's five surfaces are unchanged (walked).

### 10.3 · Dr Bhawna's own file in the accountants' pack (S548, D721 — the parent's file)

- `/root/finance/packs.py` `build_bundle` carries the pseudo-lane **`owner_expense_bhawna`**. Item **8.3** *Dr Bhawna's expense-file bills* holds `owner_expense` with `pe_who='bhawna'`; **8.2** keeps Dr MK's. The file is the parent's: built under a PLANNED line and released.

### 10.4 · Claude reads every scan first (S550, D723)

- **The reader** `/root/assetapp/claude_reader.py`:
  - **How it calls:** the Messages API by `urllib`; a PDF sent as a document, a photo as an image (shrunk by Pillow when the box has it and the photo is over about 3.7 MB). Models: `claude-sonnet-5-5`, then `claude-haiku-5-5` only if Sonnet does not exist (kept in `read.claude_model`).
  - **What it keeps:** only listed fields — kind, supplier and its phone/email, number, date, amount, *made out to* as a kind (clinic / doctor / patient / other), handwritten, and items with quantity, unit, rate, amount, make, model, serial, batch, expiry and HSN. A date outside 2015 … next year is dropped. No free text and no person's name are kept. One row per paper in `claude_reading`; a later failure never replaces a good reading.
  - **When it stops:** on a refused key (`stopped:the key was refused`), on spent credit (`stopped:the credit has run out`), or at the daily limit of `read.claude_daily_cap` calls (default 400), counted per call in `read.calls.<day>`.
- **The hook:** `_bg_extract(bid, path, _reading=None)` asks `_s550_claude` first; Sarvam reads exactly as before when Claude answers nothing. The rules by kind of paper:
  - **A pharmacy paper** (the lane, or an old row's kind) is read beside Sarvam in its own thread; Sarvam fills it and never waits.
  - **The Other-document lane and the Personal and Resumes sections** are never sent.
  - **The filling** is the app's own: only what is empty, then the month, the double guard, S441 and the way home.
  - **The intake and re-read doors** open when Sarvam **or** Claude can read (`_reader_on`); the button reads *Re-read*.
- **The older scans** (`claude_reread.py`, started by the installer, one copy at a time):
  - Every paper not rejected, not Other document, Personal or Resumes, and not yet read well is read once.
  - A paper still to be sorted with something empty is filled through `_bg_extract(..., _reading=...)`.
  - An approved or pharmacy paper is read and kept aside only.
  - It leaves 50 of the day's calls for new scans and stops at a refused key.
  - Progress is in `read.reread_progress`.
- **The key:** `/root/.scanapp_secrets/anthropic.key` (folder 700, file 600, root). It is the owner's *scanapp-reader* key (30 days, his Default workspace), typed once at a hidden prompt. It is never in the repository, a backup, the database, a page or a log. A key in the environment is used only when the file is absent.
- **The owner's card:** *Reading the scans — Claude* on `https://followup.dr-manoj.in/scanapp/admin`: ON / OFF / STOPPED, today's calls and the limit, read so far, could not read, the model, the older scans' progress, Switch.

### 10.5 · The final shape — D722, the mock-up the specification (S551 to build)

- **The specification:** artifact `CTcMEXEuqvgjpZxrGgxdYw` (four boards: the desk, Bills awaited, the implant ledger, the month) and `claude/S314_SCANAPP_FINAL_PLAN.md`. Its parts:
  - **the desk:** one laptop page, side by side;
  - **the destinations**, including *A patient's paper — surgical case pack*, set aside and out of the totals;
  - **challan billing modes** by supplier;
  - **an implant stock ledger** per supplier;
  - **one month page** by section;
  - **a switches card** and the header *Scan app & assets*;
  - **five safety fixes**.
- **To be built as S551 through the parent's SDK path** (the owner, 14-Oct). It reads `asset_register.py` whole first (drift 5) and leaves `scanner_widget.js` untouched.
- **Patient implant bills belong to the surgical case pack** (another system, not built here); his own implant stock is scanned here.

### 10.6 · Pins, drift and the way back at v3

| file | pin | drift |
|---|---|---|
| `/root/assetapp/asset_register.py` | `3d5a36e3f9dc398a948f70a87f12d513` (S550; DECLARED-PENDING) | **5** (S523, S531, S532, S544, S550) — read whole and consolidate before the next patch |
| `/root/assetapp/claude_reader.py` | `3894dc2358abd875ee61ced7619e1e1b` (S550, new) | 0 |
| `/root/assetapp/claude_reread.py` | `47548ab97c55a1f4fb8d5d1a608a1681` (S550, new) | 0 |
| `/root/assetapp/clinic_papers.py` | `5b197fb5718f8d28ed8de6c0cafc9ab0` (S544.1) | 3 since S530 |
| `/root/assetapp/scanner_widget.js` | `1143c77b13ae62652d4d961a92b9a9ab` (S545.1) | 3 since S441 |
| `/root/assetapp/static/opencv.js` | `ff1e10e731d08f505fc51eb0271c6c85` (S523) | never in a bundle (F-860) |
| `/root/finance/packs.py` (the parent's) | `d86d351a46a1ba4da7d0e615da0deb1a` (S548) | the parent's count |

**Backups:**
- the app: `.bak_S544_35f9e823`, `.bak_S550_99652ff0`;
- the papers page: `.bak_S544_476e157c`;
- the widget: `.bak_S545_65127fcb`;
- the pack: `packs.py.bak_S548_ada0860a`;
- the database: `assets.db.bak_S544_*`, `.bak_S550_*` (the database by the backup API).

**The order back:** S550 (its one line: the backup back, the two new files removed, restart) → S548 → S545 → S544. Each kit's README carries its one undo line. A reading kept in `claude_reading` is read by nothing in the old files.

### 10.7 · Kit history, continued

S544 · S545 · S548 (13-Oct, publish `f1ea12a4`) · S550 (14-Oct, publish `387325fe`) — each installed by the owner's own server line.

### 10.8 · Open at v3

- **This project's:**
  - S551, the desk (D722), through the SDK path;
  - the real-photo proof of S545, from reception's scans;
  - asset kit c (parts, cover history, spends);
  - D720 (the family's documents and renewals) after;
  - S532's placed papers after a week.
- **The parent's:** `packs.py` 8.x for the clinic's purchase bills waits by his word (F-859); the portal tile's name *Asset Register* is the parent's to change to *Scan app & assets*.
- **The Sanjeevni chat's:** Claude's readings of pharmacy papers sit in `claude_reading`, for its use; nothing on its papers is written.
- **His, not to be guessed:** the clinic / MK split of construction and electrical papers (D664).

---
*(v2, retained whole below — read with §10's corrections.)*

*(v2 H1, retained:)* SCAN APP SYSTEM BOOK — v2 — what the scan app is, where it lives, how it is changed — brought current at the S306 close (the project's first session, 11-Oct-2026)

*v2 supersedes v1 in full: §9 below is what S306 changed; v1's text stands whole after it (its §2, §4, §6 step 2, §7 and §8 are read with §9's corrections). No patient number, no person's figure and no secret is in this file.*

## 9 · Added at v2 — S306 (11-Oct-2026): four kits live, the flow settled

### 9.1 · The scanner is OpenCV in the phone's own browser (S523, D711; F-842 repaired)

- **Why:** 33 of the last 40 scans (01–10 Oct) were the whole camera frame shrunk to 1400 px — the light outline finder found nothing; and every page was shrunk *before* it was looked at.
- **What:** OpenCV.js 4.10.0 (`@techstark/opencv-js` 4.10.0-release.1, md5 ff1e10e7, 10,378,215 B; gzip 3,381,659 B) at `/root/assetapp/static/opencv.js`, served at `/scanapp/scan/opencv.js` (gzip, `Cache-Control: public, max-age=31536000, immutable` — one download per phone). In `scanner_widget.js`, inside `var cvScanOn = (CFG.cvScan === true) && !!CFG.cvUrl`: the camera asked for 3264 × 2448; `cvFindQuad` (Canny → contours → approxPolyDP; a brightness/Otsu fallback; a frame-hugging box refused; the brighter inside preferred; aspect 0.38–2.7, area 10–90 %); `cvWarp` (perspective at full resolution, 3300 in, 2400 out; B&W by blur/divide/normalise); `autoAddCV` on capture and import; a live outline on the preview (`liveStart` / `liveTick`); *Adjust* (the existing corner handles) beside *Retake*; `window.__scannerCV` for a walk.
- **The switch:** the setting `scan.cv` (read by `_scan_cv_on()`; the admin card *set_scan_cv* on `/scanapp/admin`) — **one value for every phone; on since the owner's tap of 11-Oct (D711).** No per-phone check; a phone that cannot carry the library, or a download that does not arrive, keeps the old light path by itself. The admin page is too long for him (F-856): a short owner page for the switches, later.
- **Shared file:** the widget serves **seven surfaces** (two scan-app, five finance-app); only the scan app's intake sets `cvScan` / `cvUrl` (`scan_cfg`), so the finance app's five are unchanged — walked so. A finance kit that pins the widget reads `65127fcb` from now.
- **Not in the nightly bundle:** `/root/assetapp/static/` (F-860) — the pin is the kit's; it comes back from `deploy_kits/S523_SCANNER_CV/install_s523.sh` (the pinned npm package, refused on any other md5).
- **First real reading:** Monday 12-Oct 08:00 IST, a scheduled check on the 02:30 backup (smart-path scans against whole photos; three lines to the owner).

### 9.2 · The papers page: four sections, and sorted = accepted (S530, D710)

- **Sections beside the three groups** (`SUB`): `construction` *Construction work* (counted on its own, never called clinic or MK by the system — D664 stands), `resume` *Resumes*, `misc` *Miscellaneous documents*, `personal` *Personal* (the owner only; 403 to a manager). `CONSUMABLE` = the three groups; `SECTIONS` the four; the month page `/papers/month` shows a sections card; sections are excluded from the consumables' totals and the rate page.
- **Suggestions** (`suggest()`): a résumé by its words, a construction supplier by its name or items, the clinic's own name → *misc*; the lane suggestion as before. A section is **never** set by the system (D664) — a person's tap only.
- **Sorted = accepted:** `set_group()` → `_accept(db, bid, who)`: status `approved`, `approved_by` = the person; the dup rule through `AR._dup_by_triple(approved_only=True)` (a same-vendor-number-amount double is held, audit `d710_not_accepted`); the vendor upserted, the asset backfilled; audit `d710_accepted`. The approve/reject door on `/bills/<id>` stays for refusing.
- **The heal** (`heal(db)` in `init()`): at every start, every grouped draft of the backlog accepted once (8 on the box at install, 0 after) — idempotent.
- **The sort list and the stand** (`_live_sort`, `_live_sections`, `stand()`): clinic papers waiting for a group; sections at a glance.

### 9.3 · Challans (S531, D689 item 2)

- **Reception's intake:** one big button `#challan_btn` *📄 CHALLAN HAI?* → *✔ CHALLAN — bill baad mein* (`_challanSet(on)`; the hint changes; *· CHALLAN* on the lane line; reset after every Save; the hidden field `challan`); both intake doors pass `challan=(form.challan == "1")`; `_create_intake_bill(..., challan=True)` sets `doc_kind='challan'`, `challan_state='awaiting'` (and `kind='Challan'` on the pharmacy lane); the slip says CHALLAN. Columns added by the migrate: `bills.doc_kind`, `challan_state`, `challan_of`.
- **The widget:** a queued upload snapshots its upload fields at Save (`fields: Object.assign({}, CFG.uploadFields)` in `enqueue` / `enqueueFile`; `sendOnce` sends `it.fields || CFG.uploadFields`) — the toggle's reset can never alter an upload that retries later. Inside S441's `inlineStamp` block, which only the intake sets.
- **Bills awaited:** `/papers/challans` (`challans_awaiting`): amber after `d710.challan_amber_days` days (default 15 — the owner's edit on the mock-up); a new bill of the same supplier (`_supplier_key`: the first two words, hyphens and dots joined) within `CHALLAN_MATCH_DAYS` 60 suggests its challan on the bill's page (`challan_for_bill`, `challan_card`); **join** = S465's join plus `_challan_mark_joined` (state `joined`, `challan_of` = the bill), **unjoin** undoes it; `/papers/challans/<id>/close` *bill nahi aayega*; `/papers/challans/<id>/delete` after the join **moves** the file to `uploads/_deleted_challans/` (never unlinked). Challans are excluded from the sort list, the stand and the month totals.
- **A pharmacy challan** is handed to the Sanjeevni side as `kind='Challan'`, `doc_kind='challan'`, `status='captured'` — its register (`kind='Pharmacy'`) does not see it as a bill to pair until it chooses to read challans; the scan app joins no pharmacy challan (S465's join refuses the lane). Medicine suppliers' challans and bills are the Sanjeevni chat's side of the flow (D689 item 2).

### 9.4 · The system sends a scan home (S532, D710 (5))

- **Hook:** the last lines of `asset_register._bg_extract` (after S441's pass): `_clinic_papers.auto_home(db, bid)`, fail-soft. **Heal:** `heal_auto(db)` in `init()` — every live paper read by the OCR with no group gets the same one look at every start (B-0133 placed at install).
- **Evidence** (`supplier_history`): the supplier's earlier live papers (first two words of the name; challans excluded) that a **person** placed — a paper the system placed counts only once a person moved (`relane` with a name) or sorted (`subgroup` by a person) it afterwards; so the system never feeds itself.
- **Rule 1, the lane:** this paper live (draft / captured), not a challan, not a page of another, not moved by a person, not already looked at: all earlier papers on the **pharmacy** lane and **≥ 3** (`AUTO_MIN_LANE`) → pharmacy (`captured`, kind `Pharmacy`, as the lane door moves it); all on the **clinic** lane **and** a person sorted **≥ 2** (`AUTO_MIN`) into one group → clinic, then rule 2. **Never** out of, or into, `lab_purchase` and `owner_expense`; never into `other_doc`. Audit `auto_lane` with the evidence count.
- **Rule 2, the group:** on the clinic lane, a draft with no group, no person's group, not already looked at: all earlier clinic papers in **one** consumable group, ≥ 2 → that group, and `_accept` with `approved_by` *"system — from N earlier papers of this supplier"*. Audit `auto_group`. A section is never guessed (D664).
- **A supplier seen on two lanes (Yuvika) decides nothing; a person's placement is final; one look per paper.** The paper's page says *Placed by the system from N earlier papers of this supplier — change it here if wrong* (`auto_note`).
- **What to watch:** every placed paper a person later changes is a rule to tighten; the evidence rule is never loosened.

### 9.5 · The flow of the lanes — measured and settled (D710; `claude/SCANAPP_FLOW_PROPOSAL_v1.md`)

145 scans since 14-Aug (the 11-Oct backups): pharmacy 108 (89 paired with their Marg bill; September 67 of 81 bills, October 22 of 23) · clinic 31 (26 of 29 live were draft 1–47 days, 18 ungrouped, 3 ever approved — healed by S530) · lab 3 (August only) · Dr MK expense 2 (no warranty typed) · other document 1 · 12 re-lanes · the finance app's own expense-scan doors never used · Envirad bills NK Pathology though scanned on the clinic lane · Yuvika on two lanes. **The owner's rulings of 11:41 (D710):** sorted = accepted (done, S530); the accountants' pack carries the clinic's purchase bills as item 8.3 (**open — the parent's `packs.py`; F-859**); Sukhveer scans NK Pathology's purchase bills on the lab lane as a duty (**open — the parent's duty map**). Where each scan goes now: pharmacy → the Sanjeevni register; clinic → the papers page (sorted = accepted; the system places a known supplier's paper by itself) → the month page, the rate page, and — once 8.3 is built — the accountants' pack; lab → the pack's 8.1; Dr MK → the pack's 8.2 and the renewals list; other document / the sections → found by month and section; a challan → *Bills awaited* until its bill.

### 9.6 · Pins, drift and the way back at v2

| file | pin | drift |
|---|---|---|
| `/root/assetapp/asset_register.py` | `35f9e823b07830b5831efc586f48d46b` (S532) | **3** since its whole read (S523, S531, S532) — read whole at 5 |
| `/root/assetapp/clinic_papers.py` | `476e157c82f17a0af164019b04ccbb2b` (S532.1) | **2** since S530 replaced it whole (S531, S532) |
| `/root/assetapp/scanner_widget.js` | `65127fcb7c9c00ded03190c5156c7f6e` (S531) | 2 since S441, both inside intake-only branches |
| `/root/assetapp/static/opencv.js` | `ff1e10e731d08f505fc51eb0271c6c85` (S523) | never in a bundle (F-860) |

Backups `.bak_S523_e774be89`, `.bak_S531_d3f1b64e`, `.bak_S532_4e924b80` (the app); `.bak_S530_5e21f491`, `.bak_S531_c60e043c`, `.bak_S532_93d23481` (the papers page); `.bak_S523_e2bca602`, `.bak_S531_cd9c6e60` (the widget); `assets.db.bak_S530_*`, `.bak_S531_*`, `.bak_S532_*`. Each kit's README carries its one undo line; the order back is S532 → S531 → S530 → S523. A paper the system or the heal placed stays placed (as a tap would have) and is changed on its page.

### 9.7 · Kit history, continued

S523 (the smart scanner; F-842) · S530 (the four sections; sorted = accepted; the backlog healed) · S531 (the challan flow) · S532 (the system sends a scan home). All four 11-Oct-2026, the project's first session; each published by the owner's double-click and installed by his one server line.

### 9.8 · Open at v2

- **The parent's:** `packs.py` item 8.3 (D710 (2), F-859); Sukhveer's duty line (D710 (3)); `static/` in the bundle or marked by design (F-860).
- **This project's, later:** a short owner page for the switches (F-856); the Monday reading of the smart scanner and any per-phone fix; S532's placed papers after a week; a warranty date offered from the scan's reading.
- **His, not to be guessed:** the clinic / MK expense split (D664).

---
*(v1, retained whole below — read with §9's corrections: §2's pins, §6 step 2's drift, §7's history and §8's open items are v1's.)*

*(v1 H1, retained:)* SCAN APP SYSTEM BOOK — v1 — what the scan app is, where it lives, how it is changed

*Written at S305 (the parent), 11-Oct-2026, as part of the scan app's starter pack (D689 item 3). Read from the live
code in the 11-Oct 01:35 nightly bundle and the pinned Register (`live_pins_S304close.txt`). This Book is the scan-app
project's own record; the parent's Runbook describes the estate. No patient number, no person's figure and no secret is
in this file.*

## 1 · What it is, in one paragraph

Every paper that enters the clinic — a supplier's bill, a challan, a handwritten slip, a warranty card, a document that
is not a bill — is photographed on a phone by whoever holds it, in the **scan app**. Each scan gets a **stamp number at
once** (written on the paper), becomes one PDF, is read in the background (Sarvam OCR), and lands in a **lane**. The
pharmacy lane hands the bill to the Sanjeevni side (Amir's purchase pages, the bill register). The clinic lane's papers
are sorted on the **papers page** into the clinic-consumables groups. The owner's own purchases go to the **Dr MK
expense** lane, where a warranty can be kept and reminded. Everything is found again by month, by group, by supplier.

## 2 · Where it lives

| part | where | notes |
|---|---|---|
| the app | `/root/assetapp/asset_register.py` | Flask under gunicorn (2 workers, `127.0.0.1:8030`), service `assetapp`, **the system `python3`, not the venv** (F-53). Served at `https://followup.dr-manoj.in/scanapp` (the prefix of S222; the vhost forwards `/scanapp`). Pinned `e774be89…` (S465). About 4,100 lines. |
| the papers page | `/root/assetapp/clinic_papers.py` | D664, kits S464 → S465 → S466. Mounted by one guarded `init(ar)` from `asset_register.py`; every template hook sits behind `is defined`. Pinned `5e21f491…`. |
| the database | `/root/assetapp/assets.db` (env `ASSETS_DB`) | SQLite: `bills`, `bill_items`, `vendors`, `vendor_contacts`, assets, staff, files. A bill's `lane`, `kind`, `status`, month, sub-group and warranty live on its row. |
| the scanner | `/root/assetapp/scanner_widget.js` (served at `/scanapp/scan/widget.js`) | v2 since S219; S441's no-wait flow. **Seven live surfaces: the scan app's intake (2) and the finance app (5 — day scan, non-cash, expense, clinic day, clinic expense).** Both apps version its URL by the file's mtime, so a swap busts every browser cache. Pinned `e2bca602…`. |
| the reading | `/root/shared/sarvam_ocr.py` | the one OCR module; the key is in the service environment, never in code. |
| the checks | `/root/shared/scan_checks_s441.py` | S441: a forgotten page joined, a sure double set aside (never an approved bill), a near match flagged. Pinned `b9ba6839…`. |
| the backup | `/root/state_backup/assetapp_backup.py` | S286/S287: a verified archive nightly, off-site to Drive slots `assetapp_nightly.tar.gz` / `assetapp_monthly.tar.gz`. Pinned `b816504c…`. |
| the doors in | the portal's tiles (`/root/portal/portal.py`, `tile_grants.json` — the parent's) | the *Scan* tile opens `/scanapp`, the intake tile `/scanapp/intake`. |
| the service unit | `assetapp.service` | a repository copy is pinned SHORT `cd84cdc2` (S255). |

## 3 · The pages (routes under `/scanapp`)

- **Intake:** `/intake` (the scanner; doc mode; the fallback photo/PDF upload inside a fold) · `/intake/scan_submit` ·
  `/intake/submit` · `/intake/slip/<id>` and `/intake/slip/last` (the big stamp number to write on the paper).
- **Bills:** `/bills` · `/bills/<id>` with `approve`, `reject`, `reread`, `edit`, `delete`, `dup`, `lane`, `month`,
  `file`, `thumb`, `s441` · `/bills/<id>/subgroup` (D664) · `/bills/extract` · `/bills/new` · `/drafts`.
- **The papers page (D664):** `/papers` (the clinic papers to sort, each with a suggestion: Yes / Change / Skip) ·
  `/papers/<id>` · `/papers/month` (clinic consumables for a month, by group) · `/papers/<id>/join` and `/unjoin` (one
  purchase = one PDF, with an undo that names the papers) · `/papers/<id>/warranty` (what it is, warranty till, remind
  30 / 7 days before or never). All owner/checker only.
- **Lanes and purchases:** `/lanes` · `/purchases` (the owner's page: rate drift, expiry soon, consumption) · `/vendors`.
- **Assets and renewals:** `/assets` (by location, collapsible) · `/assets/<id>` with `edit`, `service`, `delete` ·
  `/renewals` (warranty / AMC / consumable expiry; since S466 a Dr MK expense's warranty too) · `/api/due` · `/staff`.
- **House:** `/healthz` · `/login`, `/logout` (the portal's SSO cookie; portal role doctor → owner, staff → reception) ·
  `/admin` · `/account`.

## 4 · The lanes (S409, D625) and the groups (D664)

Five lanes on the one intake, each login with its own default (`LANE_DEFAULTS`); a staff member can send a pharmacy scan
to another lane with *Galat lane*:

| lane key | label | kind · status at intake |
|---|---|---|
| `clinic` | Clinic bill — asset or consumable | Consumable · draft |
| `pharmacy` | Pharmacy purchase — Sanjeevni | Pharmacy · captured → the Sanjeevni side |
| `lab_purchase` | Lab purchase — NK Pathology | Lab · captured |
| `owner_expense` | Dr MK expense | Expense · captured |
| `other_doc` | Other document — not a bill | Document · captured |

**The clinic-consumables groups (D664, the owner's ruling of 03-Oct):** *Procedure room* (fibre cast, roller bandage,
cotton, tape, betadine) · *X-ray films* (then one more tap: small film or 11 x 14) · *Others* (stationery and the rest).
The sub-group is optional at scanning; Shavez or the owner sets it later; the system suggests it from the supplier and
the items, one tap to confirm or skip. **Yuvika supplies both sides** (orthotics on printed bills for the pharmacy,
procedure-room goods on handwritten slips), so the supplier alone never decides the lane.

**His rulings that bind every change here:** one purchase = one PDF (bill and warranty cards together) · a Dr MK expense
keeps its warranty and the renewals list reminds him · pathology purchases have their own lane · **the split between
clinic expenses and MK expenses is not finalised — never guess it** (electrical, plumbing and similar papers come as
bills, estimates, challans and handwritten slips, mostly MK) · the 61 test scans stay (S468, his word) · staff flows
never make staff wait or confirm twice.

## 5 · What is NOT the scan app (and is often confused with it)

- **Patient papers** — outside X-ray / MRI / CT reports, discharge papers, blood reports, the *Check karein* list — are
  the finance app's records (`/root/finance/records.py`, `records_inbox/`, the parent's; kits S333 … S346). The word
  "papers" there means a patient's papers, not the clinic's.
- **The pharmacy bill's life after the scan** — paired with its Marg bill (`/root/finance/scan_register.py`), Amir's
  steps, *Scan ka kaam* on Purchase orders (S440's server half), the month's bill register — the Sanjeevni chat's.
- **The working-paper shelf** (`D:\Downloads\_kbtools\PAPERS.bat`) — the estate's record-keeping, the parent's.

## 6 · How a change is made here

1. Take the kit number on the board before the folder is named; a PLANNED line first if the change touches
   `scanner_widget.js` (seven surfaces, two apps) or any file the parent or the Sanjeevni chat owns.
2. Read the live file from the newest bundle and hash it against its pin; **read `asset_register.py` whole before its
   next patch once its drift reaches 5.** The Register records it at 6 after S466, then **0 — read whole after D664's
   three slices, no kit since**; `clinic_papers.py` 0 (S466 replaced it whole). Count from there.
3. Build by `BUILD_NORM_v1.md`: exact counted edits; a walk on made-up rows in a scratch copy of the app and its
   database; a negative control that must go red; the installer's order (gates → pins → walk → backups `.bak_<kit>_<from8>`
   → place → `systemctl restart assetapp` only → `/scanapp/healthz` → the data step → the undo line).
4. The publish is his double-click; the server line is one line with its own pull.
5. After the install: the pins read back from the box (the installer prints them), DECLARED-PENDING until the next
   nightly bundle; the page read by a sub-agent as the person who will use it (reads only).

## 7 · Kit history (the scan app's)

S175/S177 (the asset register v1.11, the intake, Sarvam) · S195 (the non-cash scan) · S207 → S219 (scanner v2, finalised
on seven surfaces) · S222 (the app inside the portal PWA; the `/scanapp` prefix) · S286/S287 (the backup and its Drive
leg) · S409 (five lanes) · S435 (the bill's month asked at intake; the person's month beats the OCR's date) · S440 (the
Sanjeevni chat's *Scan ka kaam*, with declared edits here) · S441 (no waiting, no questions; the after-the-fact checks;
the rate page) · S464 / S465 / S466 (D664 in three slices: the papers to sort and the three groups; join with undo; the
Dr MK expense warranty on the renewals page). Each kit's README in `deploy_kits/` carries its own undo line.

## 8 · Open at the branch

- **D689 item 1** — the papers page gets four sections: *Resumes*, *Miscellaneous documents*, *Construction work*,
  *Personal* (there is no Personal section today; *Dr MK expense* is the nearest).
- **D689 item 2** — the challan flow: goods on a challan, the bill later; a challan kept as *goods received, bill
  awaited*, joined to its bill when the bill is scanned, deletable once the bill has come. Medicine suppliers' challans
  are the Sanjeevni chat's side.
- **Not built:** a warranty date offered from the scan's reading (S466 left it to a person).
- **His, open:** the clinic / MK expense split (D664) — not to be guessed.
- **Drift:** `asset_register.py` 0 and `clinic_papers.py` 0 at the branch (§6 step 2).

---
*SCANAPP_SYSTEM_BOOK — v1 · S305 (the parent), 11-Oct-2026 · the scan-app project's Book from its first session on;
each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v2 · S306 (the Scan App project), 11-Oct-2026 · supersedes v1 (S305, the parent) in full; each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v3 · S314 (the Scan App project), 14-Oct-2026 · supersedes v2 (S306) in full; each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v9 · S345 (the Scan App project), 24-Oct-2026 · supersedes v8 (S341) in full; each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v10 · S346 (the Scan App project), 25-Oct-2026 · supersedes v9 (S345) in full; each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v11 · S352 (the Scan App project), 25-Oct-2026 · supersedes v10 (S346) in full; each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v12 · S355 (the Scan App project), 28-Oct-2026 · supersedes v11 (S352) in full; each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v13 · S363 (the Scan App project), 06-Nov-2026 · supersedes v12 (S355) in full.*

---
*SCANAPP_SYSTEM_BOOK — v14 · S392 (the Scan App project), 06-Nov-2026 · supersedes v13 (S363) in full; each scan-app close that changes the app writes the next version into `deploy_kits/KB_canon_all/`.*

---
*SCANAPP_SYSTEM_BOOK — v17 · S409 (the Scan App project), 08-Nov-2026 · supersedes v16 (S398) in full.*

---
*SCANAPP_SYSTEM_BOOK — v19 · S461 (the Scan App project), 14-Nov-2026 · supersedes v18 (S410) in full.*

---
*SCANAPP_SYSTEM_BOOK — v20 · S464 (the Scan App project), 14-Nov-2026 · supersedes v19 (S461) in full.*

---
*SCANAPP_SYSTEM_BOOK — v22 · S597 (the Scan App project), 02-Dec-2026 · supersedes v21 (S466) in full.*

---
*SCANAPP_SYSTEM_BOOK — v23 · S605 (the Scan App project), 05-Dec-2026 · supersedes v22 (S597) in full.*

---
*SCANAPP_SYSTEM_BOOK — v26 · S629 (the Scan App project), 06-Dec-2026 · supersedes v25 (S623) in full.*

---

## §35 · His Procedure room page — a Yuvika slip filled in place (S1133, S633, 06-Dec-2026)

**What a Yuvika paper is (A-D236).** Every Yuvika paper is a handwritten ESTIMATE slip on her printed form — no GST, no number, each dated, lines written "N) item — amount". The slip Shavez scans on the desk has no rates; her WhatsApp month photo is the same slips with the rates written in (often two or three slips in one photo).

**On his page (`/scanapp/procroom`, owner only).** A slip on the desk in Procedure room with no lines saved is "waiting": it now opens in place under its month (`details#w<bill id>`) — each line as read (the panel the desk uses, `panel(owner=True)`; the reader's rate pre-filled where read), the product from his list (pre-chosen when a name or other spelling matches), brand, quantity, unit, a rate box, where it goes, and two spare lines. **Save this slip** posts to `/procroom/s1133/paper`: the desk's own `save_lines(owner=True)` (one save path — a slip saved here is exactly as if saved on the desk) and then `set_rates` for the rates he typed; a blank rate waits for the month bill. Refused in plain words, nothing written: a product with no quantity, a rate that is not a number, a paper not in Procedure room. A month with a waiting slip opens; Start here step 2 says "fill it here".

**Rates on every counted line.** Each counted line of a month shows its rate in a box (his rate, else the one read from the paper); **Save the rates** posts to `/procroom/s1133/rates` — a box left at the paper's own rate changes nothing, a blank goes back to the paper's rate. The old folded "Dealer challans and their rates" form stays.

**Stockinette in 10 m rolls.** The data step (`procroom.py --s1133-data`, once, setting `proc.s1133_rolls`) renamed Stockinette 3" / 2" "(10 m roll)", unit roll; a line kept in metres at a per-metre rate under Rs 100 became rolls (qty ÷ 10, rate × 10); shelf counts and used ÷ 10; reorder ÷ 10 when 10 or more. It added the reader's spellings "glostar N" / "glaster N" to each Fibrecast size. Live (14:36): spellings +8, products 2, lines 2, shelf counts 2.

**Not yet (F-2029, the next kit):** the month photo is still read as ONE slip — read slip by slip, a part per slip joined to its scan, one Save per month; October and November re-read for his Save.

---

## §36 · The month bill read slip by slip (S1137 + S1138, S635, 06-Dec-2026)

**Why (F-2029).** Yuvika's WhatsApp month photo holds two or three handwritten estimate slips, each with its own date. The month end read it as ONE slip: October's three merged under 06-10, November's 13-11 slip lost (Rs 560 shown for Rs 2,000).

**The reading (S1137).** `read_slips()` reads a photo with a prompt for one or more slips (`{"slips":[{"date","items","total"}]}`) through claude_reader's own pieces — its key, on/off state, the day's cap, its models and retries; claude_reader.py is not edited and no paper's reading is touched. `s1137_clean` keeps each slip's day (a day-first date without a year takes the photo's month's year), its lines (a rate worked out from amount ÷ quantity), its total; the reading also keeps the old flat keys (items = every slip's lines, bill_date = the first, total_amount = the sum), so every older reader of a photo works. A photo read before S1137 has no `slips` and keeps its old one-slip screen. An earlier reading is kept in `proc_photo_reread` when a photo is read again.

**The month table.** One row per slip. Until he saves, each slip is joined to a scan by proposal: the same day first, then a day either side (a scan with lines needs a product in common off its day); never one scan to two slips; a scan another photo holds only when the slip fits inside it. The total is the slips; "On the desk, not in these photos" lists only scans no slip took.

**The check screen and the ONE Save.** A block per slip — date, its scan (or "not scanned"), its lines (the scan's own lines with the slip's rates where the scan has lines; else the slip's lines), lines total and the slip's own total — plus "+ a slip the reader missed". **Save the month bill** (`/procroom/month/s1137/save`): per slip, rates onto the scan's own lines when his lines are its lines; otherwise his lines replace the scan's (the old voided, kept); a slip with no scan becomes a photo slip of that date. Refused in plain words, nothing written: one scan for two slips; another photo's scan the slip does not fit; a reading changed while the screen was open; a date missing. At the Save, the photo's earlier result — its one-slip photo slip, an earlier Save's slips — is voided (kept); never before. A part per slip in `proc_photo_part`. Taking a photo off the month voids its slips too.

**The way in (S1138).** At the top of the month page, "Check and save this month's bill" for each photo not yet saved; "Open the month bill · saved ✓" once saved. After a Save the totals line reads "Saved total ₹… ✓"; before, "Read from the photo ₹… · slips total ₹…".

**Live (06-Dec).** October: 06-10 (Elastoplast 4" 2 @200, gloves AMS @320, Fibrecast 4" 7 @230 — two lines corrected by him) · 16-10 on B-0176 · 25-10 — Rs 5,300. November: 13-11 on B-0318 · 16-11 on B-0333 — Rs 2,000. Nothing waiting.

---

## §37 · The desk's renewal line and the renewals mail as a table (S1140 + S1141, S637, 06-Dec-2026)

**The desk's line (S1140, V4b-2).** On the sorting desk, a paper that was READ and speaks like a renewal (policy, insurance, premium, PUC, licence, AMC, subscription, membership, validity, domain, registration / fitness certificate) shows ONE green line above the card when it names one open row of the Renewals list: the row's last 4 at the end of a run of digits read on it, or two words of the row's name at least (the clinic's own words — clinic, hospital, centre, Manoj, Agarwal, Bareilly, Bhawna, pathology, agreement, policy, certificate … — never count). The text is the reader's supplier, number and lines (with make / model / serial / expiry) and the scan's own lines — nothing for a paper not read (A-D226), a pharmacy paper, a patient's paper, a set-aside or joined page, or a paper already kept with any row. A tie between two rows names nothing. `renewals_one.desk_offer` decides it (its own rows and rights: a Personal / Vehicle row to the owner only — Shavez sees Clinic / NK Pathology / Civic); `sorting_desk` draws it (`#rn1140`, `s1140paint`).

- **Yes, mark it done** — a link to `https://followup.dr-manoj.in/scanapp/renewals?all=1&pick=<stamp>&exp=<date>#s1130x<row>`: the row's Done ✓ form opens with "Already scanned — pick it" chosen, the paper's stamp and the expiry read on the paper filled, and a line saying so. Nothing is saved until that form's Save (A-D234).
- **Not this** — POST `/renewals/one/desk/no` (`renewal_desk_no`: the paper's id + created_at, the row, who, when); the line never comes back for that paper. A manager answering for an owner-only row is refused.

**The mail as a table (S1141, V5).** The 08:42 door `GET /renewals/one/api/due` (token) also answers `html`: Status (red "N days over", amber "N days"), What (with its last 4), Expires, Open (the vehicle's own page `…/rm/vehicles/<key>` when the row names one — rm_vehicle's words — else the Renewals list), Done ✓ (`…/renewals?all=1#s1130x<row>`); below, the two addresses; inline styles only; nothing due → no html. The subject, the text and the cadence are unchanged. The personal Janitor's `Renewal_Nag.gs` v6 sends `{htmlBody: d.html}` when it is there, the text otherwise.

---

## §38 · Add the paper, Add it here, Save the date, and Renewals → Vehicles (S1142 + S1143 + S1147, S639, 06-Dec-2026)

**Add the paper (S1142).** Every open row of the Renewals list has **Add the paper** beside its Done ✓ (who may: as Done ✓ — the owner every group; a manager Clinic / NK Pathology / Civic). It unfolds: *Valid till (as on the paper)* filled from the row; **Scan it now** (the scan app's scanner; the upload goes to S1130's paper door; back to the page it was opened from), **Choose a file / photo** (saves on choosing), **Already scanned — pick it** (stamp, B-0412). The paper is kept in `renewal_paper` with the row; the row stays open. A changed date corrects `renewal_item.expires_on` in place, kept in `renewal_fix` (old, new, who, when); the row's `renewal_nag` is cleared so the mail's cadence starts afresh. Doors: POST `/renewals/one/keep/<id>` (`how` scan · file · pick · date; `valid_till`; `back` — a path inside the app only), GET `/renewals/one/keep/<id>/scan?back=`.

**On each vehicle's page** (`rm.py`, S1120's papers box, owner only): a paper with a row shows **Add the paper** + Done ✓ (S1131's link, unchanged); a paper with none shows **Add it here** (+ Renewals ›): the vehicle (its `rm_vehicle` name) and the kind filled in, *Valid till* typed, *Remind me before* (by rule — PUC 7, insurance 30, RC 45 — or 7/15/30/45), the paper now (scan · file · pick) or later; Save makes ONE row `<vehicle name> <RC | Insurance | PUC certificate>` in group Vehicle (RC repeats in 180 months, the others 12), refused when the list already names that paper (`vehicle_rows` = the page's own reading). POST `/renewals/one/vrow/<vkey>`. rm.py draws the cell through renewals_one's jinja readers; without them the old cell.

**Save the date (S1147).** In every Add the paper panel the date box is highlighted with **Save the date** under it — the date corrected alone, no paper (`how=date`).

**Renewals → Vehicles (S1143).** The owner's Renewals list opens with one **Vehicles ›** link to `https://followup.dr-manoj.in/scanapp/rm/vehicles`. (The parent's S1144 added a Vehicles tile in his portal's Assets & papers.)

**One record (A-D243):** the Renewals rows are the one record of a vehicle paper's date; Darpan's monthly check is to read them (F-2045, the parent's).

---

## §39 · Reception's diesel and petrol doors, his fuel & readings table, and "Kab bhara? Aaj / Kal" (S1150 + S1151 + S1153, S642, 07-Dec-2026)

**Reception's doors (S1150).** The genset diesel screen `/rm/fuel` and the bike meter / scooty-bike petrol screen `/rm/vehicles/log` admit role **reception** (every portal staff login, and the shared `reception` login) while the screen's own switch is ON (`rm.diesel_on`, `rm.vehicles_staff_on`), as Shavez's door already did. The six endpoints (each screen, its scanner page, its slip upload) are re-registered at mount with a gate that lets owner and manager through exactly as before and adds reception; nothing else of R&M opens to reception. The shared login is recorded by S441's "Kaun kaam kar raha hai?" picker — "Shivani (Reception)"; the picker is shown on those pages for the shared login only. His Vehicles page line reads "ON — Shavez and reception can open it".

**His table (S1151).** At the top of his Vehicles page, under the page's Month: one row a day from 01-12-2026 (or the month's first day) to today — Scooty petrol (Rs, slip link) · km (the tracker mail; it arrives next day) · Bike petrol · the morning meter · km (this reading less the one before) · Genset diesel litres · Rs (slip link) · tank before → after · who entered. A day with the bike's meter not noted or the scooty's tracker mail missing (before today) is amber. The month's totals and per unit ("Rs 1.9 per km", "Rs 93 per litre", a dash when nothing to divide — S1153). Read only; owner only.

**Aaj / Kal (S1153).** On the staff screen, above "Kaunsi gaadi": **Kab bhara? Aaj · dd-mm / Kal · dd-mm** (English for him: When filled? Today / Yesterday). Petrol is saved for the day chosen; the bike's meter is always today's. A 'kal' entry says "— kal (dd-mm) ka — save ho gaya". `?kab=kal` opens the screen on Kal (the parent's morning card).

---

## §40 · Repairs & upkeep at the top of every vehicle and machine page (S1213, S671, 11-Dec-2026)

**The block.** Every vehicle page (`/rm/vehicles/<key>`, under the title) and every machine page (`/assets/<id>`, first) opens with **Repairs & upkeep**: Next due (amber within 30 days, red when past; its repeat; "on Renewals"), Last repair / service, Open jobs (unpaid R&M jobs) with this year's spend, and one list (8 shown, "older ›") of every entry newest first — R&M jobs (linked, papers, Paid / Unpaid) and the machine page's **Service log** rows (`service_logs`; Paid "—"). "+ Repair / service" opens the job form with the machine chosen (`?machine=`); "All repairs of this vehicle / machine ›" the R&M list filtered to it. Shown to whoever may see R&M (`may_see`). The old bottom sections are gone (the vehicle page's 'Service & repairs' and its wrong "every 6 months" line; the machine page's R&M fold — the genset's Fuel fold stays).

**Service logs on Renewals.** The newest Service log of a machine that names a next due (on or after 01-12-2026) is ONE Renewals item (source `rm_log`; group Vehicle for a vehicle, else Clinic; every N months from the log date to the due), linked in `rm_logrenewal`. A newer log moves it (renew_item); his Done on Renewals is followed; when no log names a date the item it made is closed (only an `rm_log` row). Brought level at start, after each Service-log save (`service_add`, `asset_delete`), and with every R&M save (sync_safe).

**The Vehicles card and his table** count the Service logs: last service, next due, this month's and this year's spend.

**The bike's meter:** the same reading as before is saved (0 km); a lower reading is refused — "रीडिंग X पिछली Y (date) से कम है — सही रीडिंग लिखें।"

**How it is made:** `rm.py` S1213 block, re-bound at load (F-2038); `asset_machine.py` untouched (its `sections` wrapped at init).

---

## §41 · The stationery build and the scan-app home (S1214 – S1217, S673, 11-Dec-2026)

**The Stationery page** (`/stationery`, the owner): every item has a **kind** (numbered · counted monthly · regular) and a **where** (Clinic · X-ray · Lab) in `stk_meta` (no row = regular, Clinic). **1 Numbered** — prints by range (`stk_print`); *In use now* from finance.db's `slip` (series opd / xp, read only); the lab's booking slip and NK receipt book wait for NK's reader; Remaining = printed up to − in use; used a month = slips of the last 30 days. **2 Counted monthly** — `stationery_count` by day (the staff sheet's six counts as history, 'S1214' seed); used last month = the count before + what came between − the last; the X-ray envelopes' *Expected* = the last count − X-ray studies since (slip_item × xf_study: 11x14 → large, else 8x10 → small), amber when the last count is off. **3 Regular** — the stock book as before; *Opening stock* on a date = a count at that day's 23:59:59 IST. **4 The Lab's shelf** (`stk_shelf`, `stk_shelf_count`). **Received without an order or a challan** (`stk_recv`) adds to the stock as a paper's line does (stock_book re-bound); Void if the challan comes later.

**The sets and the demand order** (S1215): `/stationery/sets` — Reception, Sanjeevni, X-ray room, DTH lab (`stk_set`); one Issue tap per month (`stk_set_issue`, all or none; the owner voids it); DTH lab's *This month +*; the Lab: issues this month, its shelf used = last + issued − this. `/stationery/order` — ticked at or below Order at (= the item's low_level); suggested = two months' use − now; a numbered item's next numbers (its last print's size); Copy / Print keep the order (`stk_order`, one per day for the same lines); still to come by item after the order's day. DTH lab is a place (PLACES re-bound).

**The home** (S1216, `scanapp_home.py`, mounted from stationery.py's init): six tiles for the owner (All scans · X-ray · Procedure room · Stationery · Vehicles · Sanjeevni) before S737's Recent scans (`asset_register._s737_home` re-bound); **Go to** in five groups (`sorting_desk._s838_parts` and the heading re-bound — the bar's own items, never a second list; `s1217_jobs` waits for K3); **`/pharmacy-scans`** — lane pharmacy, newest first by IST day, duplicates / pages / set-asides greyed and tagged, *Marg* matched = a `purchase_scan_link` row in finance.db (read only). **created_at is SQLite UTC: read +330 minutes** (S1217, F-2107).

---

## §42 · Supplier statements and the Computers page (S1218, S674, 11-Dec-2026)

**`supplier_statement.py`** (mounted from `scanapp_home.init`, guarded). Tables: `it_machine` (the machines on the Computers page: asset id + fingerprint, short name, group pc / laptop / printer / other), `stmt_paper` (a statement = a paper + fingerprint, supplier, period, brought forward, the pen note, the payment hint), `stmt_line` (n, bill / receipt, day, bill no., item, qty, amount with GST, part kind, warranty months), `stmt_allot` (one live tap per line: asset or battery place, replaced / added, the day, the new row, the old row, undone), `stmt_pay` (one live payment per statement — to become a pointer to the paper's S560 payment, F-2109).

**The one tap** (`/statements/line/<lid>/allot`): a machine → Replaced (the machine's live part of the same kind gets removed_on = the line's day; none recorded → an '(the old one)' row out that day) or Added; an `asset_part` row as asset_machine writes it (fingerprints, bill = the statement paper), reminders through `asset_machine.sync_asset`. A UPS battery → the Batteries page's UPS places → `batteries.save_fit` (the previous battery out the same day), bill link = the statement paper. Undo (the owner): the part's reminder resolved, both rows detached (asset_id = −id, kept); a battery voided by `batteries.fix_fit`. A line's day = its joined bill's date when one of the supplier's papers carries its bill no. and the invoice's total (the bill's date wins; `heal_dates` moves the rows).

**Pages:** `/computers` (the 7th home tile, amber 'N to allot') · `/statements` · `/statements/<sid>` · `/statements/<sid>/pay` · Go to group 3 Computers, group 4 Supplier statements · a statement paper's own line 'Supplier statement — open as statement ›'. Owner always; managers with `s1218.on`.

**The data step** (`data_s1218.py`, once): his 18:46 machines; manojz = the laptop record of Rs 84,000 (#28); B-0432 by stamp + supplier + total.

**The accounts rule (D1363, his words 20:48 – 20:52):** the accountants see the paper and its payment only — the payer's books; internally, the place where an item is installed (Clinic / NK Pathology / Sanjeevni / Home) and Replaced = R&M of that machine, Added = new equipment. S1219 brings the code in line (F-2109 – F-2111).

---

## §43 · The statement's payment is the paper's; places; the supplier's ledger (S1219, S675, 12-Dec-2026)

**The payment (F-2109, D1363).** A statement's payment is the PAPER's single S560 payment: `record_pay` calls `paper_pay` → paid by Dr MK: `sorting_desk.save(db, bill, {dest: pe, who: mk, kind: bill, pay: {...}})` — the desk's own Save files the paper once (My expense — Dr MK, a bill, not a challan) and records its 'Paid?'; paid by the Clinic: `_doc_kind(bill)` + `sorting_desk.record_payment` (the filing stays the desk's). A paper already paid on the desk is pointed at, never paid twice. `stmt_pay.paper_payment_id` (additive column) is the pointer; the account stays on stmt_pay. Removing the payment on the statement voids the paper's payment too (`_s560_void_own`, `_s560_void_allocs`, kept). The statement's closing line follows `sorting_desk.paid_state`.

**Places (D1363, his view only).** A line's place = its machine's entity (`assets.entity_id`; a UPS battery: its UPS's asset, else the place's payer): Clinic · NK Pathology · Sanjeevni (entity 'Sanjeevni Medicos') · Home ('Personal'). Replaced = R&M, Added = new; 'Where the money went' totals on the statement (owner only). '+ another machine' requires `new_place` (F-2111). `auto_will(db, a)`: no UPS place made where `batteries.auto_places` makes one (F-2110).

**The supplier's ledger.** `/statements/supplier/<sid>` — every paper whose supplier matches the statement's (`vendor_like`), not set aside, not a page: what it is, bill no., amount, the desk's payment lines, due. Counted: bills and final challans, NOT a bill joined to a statement line (the statement counts it). Billed · Paid · Balance. Linked from the statement, Supplier statements, Computers and the vendor page (`vendor_view` re-bound at load).

**The data step** (`data_s1219.py` → `heal_s1219`, once; a second run changes nothing): the two moves, the extra place retired (a battery set on it moved to the UPS's own place first), each statement payment carried into the paper's own.


---

## §44 · The repair & maintenance quick log (S1220 – S1228, S676, 12-Dec-2026)

**What it is (D1364, D1366).** A service on any machine, vehicle, UPS or place is one `rm_job` — with no paper (the quick log, `quick=1`) or with its paper (the job form). No second table (A-D275). New columns on `rm_job` (additive): `works` (the ticks), `parts_rs`, `service_rs`, `slip_file` (a quick log's slip under `uploads/rm_quick/`), `quick`, `bplace_id` (a Batteries-page place).

**The doors.**
- `/rm/log` — the quick log (`QUICK_TPL`, standalone): the item list `quick_items` (assets by group read from the NAME first — S1222 — then category; battery records off the list; UPS / inverter places from the Batteries page as items `b<id>`; building places `p<fw>`), works by group (`QGROUPS`), done by (`quick_people`, masked mobiles), parts / service, payer by place (`PAYERS` incl. Sanjeevni), Cash / UPI, slip; ‹ Back + the phone's back gesture. Battery ticked + 'new battery fitted' → `batteries.save_fit` (refusals roll the job back). Who: the owner; Shavez only while `rm.quick_on` = on (`may_quick`; 'Switch on' on the page for the owner).
- `/rm` — the page reworked (`S1221_TPL`, `s1221_model`): totals; Needs attention (unpaid · paper without a job · upkeep due within 30 days, from repeat jobs AND service logs — A-D277); machines by group with inline history (jobs + `service_logs`) and inline entry; tiles; **Batch entry** (POST `/rm/batch`, all rows or none, SAVEPOINT; each row the quick log's own save; date picker; machine type-to-find — S1226). The old page at `/rm?view=list` (its Recurring upkeep adds 'From the machines' service logs' — S1228).
- `/rm/job/new` — the six-step form (S1227: `page_job_simple`, `s1227_save`): machine → the paper (a new scan through the scan app's own `_create_intake_bill`, placed on the job's R&M place by `_place_paper`, or a waiting paper from `loose_papers`) → kind (estimate / bill / receipt → `link_paper`) → works → done by → amount → paid; date / repeat / note folded; `?paper=`, `?again=`, `?machine=` preselect; the full form at `?old=1`. The same saves: `_clean`, `make_job`, `_confirm_line`, `sync_safe`.
- `/rm/api/tile` — the portal tile's line (S1225 / S1226): 'N unpaid · upkeep due dd-Mon · <machine>' (the earliest of repeat jobs and service logs within 30 days).
- The portal tile (S1224, the parent's `portal.py`): 'Repair & maintenance' in Assets & papers for manoj always, shavez while `rm.quick_on` is on.

**The register (D1365, S1223's data step).** Lab machines by lab (NK beside 'Lab PC (NK Pathology)', DTH beside 'DTH lab laptop'), the X-ray family and IFT / Traction under Clinic machine, the ACs named, reagent rows `kind='Consumable'`, a new UPS place with an asset gets its battery fit on the asset's purchase date (`s1223_ups_fits`).

**Marks.** Blocks re-bind at load (F-2038) and carry `K11` S1213 · `K12` S1220 · `K13` S1221 · `K14` S1222 · `K15` S1223 · `K16` S1225 · `K17` S1226 · `K18` S1227 · `K19` S1228 (F-2113: read every mark before taking one).


---

## §45 · Licences on one list · the stationery send · the saamaan desk · the Yuvika order (S1229 · S1235 · S1236 · S1238, S677, 12-Dec-2026)

**Licences & agreements (S1229, D1367, A-D278).** NEW `licences.py`, mounted by `scanapp_home.py` (one guarded mount after S1218's). The list is `renewals_one`'s own rows — no second register: `GROUPS` gains Sanjeevni; a licence's date is `renewal_item`'s only (an asset's expiry is not read as a second date). Tables (additive): `lic_meta` (kind, vendor, how to ask), `lic_event` (asked / renewed / added — the log), `lic_pending` (a paper added 'later'), `lic_done_acct`. Doors: `/licences` (groups, days left in colour), `/licences/<id>` (ask = a `wa.me` or `mailto:` link, logged; **Renewed** → `renewals_one.done_item` + `renewed_on`; Add by file / scan / pick a waiting paper / later), settings; switch `lic.on` (Shavez — OFF). `renew_item` re-bound to carry the meta to the new row; `section_top` and the Go to bar (`sorting_desk._s838_parts`, group 4) carry the link (D1368 — no tile). Data step `heal_s1229` (once): Nagar Nigam 31-03-2027; Envirad NK 31-12-2026 and Clinic 31-03-2027 as two rows; Marg ERP 03-12-2027 under Sanjeevni; Envirad / Fujifilm vendor duplicates marked merged.

**The stationery send (S1235).** `stationery.py` 3 counted edits: the order page's 'Send from the reception phone' is live when Variety Stationers has a number on the Vendors page (`supplier_phone`); the tap keeps the order (`keep('sent')`), then POSTs to Sanjeevni's door `/finance/api/supplier-msg/queue` {kind 'stationery', vendor, to, text} from his browser (the portal cookie), then polls `/finance/api/supplier-msg/status?id=`. The number never leaves the page's own data.

**The saamaan desk (S1236, D1369).** `procroom.py` ONE appended block: the morning screen takes today (`_day_arg`) and one slip (`?slip=<slip id>&back=<safe path>`, saving back to `back`); `GET /procroom/morning/api/day` (owner, or a manager while `proc.morning` is on) → {slips: {id: todo|filled}, todo_n}; `GET /procroom/desk.js` decorates the parent's slips desk rows (`#lx .lr[data-sid]`) with **Saamaan** / **Saamaan ✓** and a strip 'Saamaan baaki N'; the owner's page gains **Fill now** (`s1236_fillnow`). The parent's `parchi_desk.py` carries one include line (planned_S677_desk). The slip link uses the internal slip id, not the printed slip number (by design).

**The order to Yuvika (S1238, D1369).** `procroom.py` ONE appended block: `s1238_order` on his page (after Fill now) when any product in `owner_view(...)["stock"]` is marked to order — under its reorder level. The message: 'Dr Manoj Agarwal Clinic — procedure room order', the date, one line per product with qty = max(1, ceil(2 × level − stock)) and its unit; no rate; editable. **Send from the reception phone** (only if Yuvika — `vendors` name LIKE 'yuvika%' — has a number; else the button is off and says so) keeps the order first (`POST /procroom/order/keep` → `proc_wa_order`, once a day for the same text), then posts to the door with kind 'procroom' and reads its status; **Copy** keeps it as 'copied'. The last five orders are listed. Not built: matching her challan against the kept order.


---

## §46 · Darpan's 'गाड़ियाँ' card · a slip of today always carries Saamaan (S1239 · S1240 · S1241 · S1242/S1243, S679, 12-Dec-2026)

**Darpan's vehicles card (D1370, D1371, D1378, A-D279, A-D284).** Built in THE PARENT'S `/root/finance/month_jobs.py` (the finance app, where Darpan's login and Aaj list live; PLANNED planned_S678_gaadiyan, DONE / RELEASED), three appended blocks: **S1239** — /finance/monthjobs/gaadiyan: the hub (the month's check · PUC · service · repairs), the v4 check (one tap per vehicle 'सब ठीक ✓' / 'कुछ कमी'; 13 items on a car — stepney and jack-paana on every car — 7 on the scooty and bike; a repair box), saved into S687's `mj_vehicle_check` / `_line` (new item keys beside the old), the saved card; table `mj_gaadi_issue` (each shortfall and repair, open until 'ठीक हो गई' by Darpan or Fixed by the owner); doors `api/line` (Darpan's line), `api/owner` (his console), `theek`. **S1240** — `puc` and `service`: each taps `renewals_one.renew_item` (loaded by path through `veh_papers`) on the Renewals row the card showed — a PUC's new date after today and after the old one; a service's next date today + the row's every N months; table `mj_gaadi_done` (old / new date, km, who); his console's 'Closed this week'. **S1242 (record S1243)** — the lists: `aaj_duties.json` darpan.gaadiyan (kind fetch, `api/line`, field n, text) and manoj.gaadiyan (kind sql: open issues + the check not saved by the 3rd); darpan.vehicle_check's SQL and the Kaagaz door go quiet while the switch is ON; `aaj_seed._s1242_place` puts Darpan's line after Gaadi ki jaanch. **The switch:** `mj_setting gaadiyan.on` (absent = OFF; the owner's button on the card's page). Reads the Scan App's `assets.db` read only for the service due (rm_vehicle → rm_job / rm_renewal, rm_logrenewal → renewal_item); writes it only through `renew_item` at Darpan's two taps.

**A slip of today always carries Saamaan (S1241, A-D283, F-2124).** `procroom.py` 3dac2a87 → 8ea29543: `fin_day` wrapped — a slip of TODAY is never judged 'nahi hua' by Docterz's day report (it is the next morning's judge), and a slip whose saamaan is saved is never hidden on any day; earlier days' unsaved slips keep the S637 rule. The desk's door, Kal ke procedures and Fill now all read through it.


---

## §47 · Sukhveer's jobs · Go to's 'Yours only' · every switch on one card (S1244 · S1245 · S1246 · S1247 · S1248/S1251, S683, 12/13-Dec-2026)

**Sukhveer's jobs (D1379; mock-up XA5FWDLgtbYxWQ7YHMdMJK FINAL).** `/root/assetapp/staff_jobs.py`, mounted by one guarded block in `scanapp_home.py`. Tables in assets.db: `sj_job` (the jobs — three seeded: diesel every week by Monday, late after noon; the count and battery care every month by the 5th, late from the 6th; the owner may add tap jobs) · `sj_done` (one row per job per period) · `sj_diesel` (the Monday % per place) · `sj_battery` (per battery place per month: water, terminals, ठीक / समस्या with a line, seen by the owner). Pages: **/staff-jobs** (the owner: due / late / next, diesel by week, battery care by month, problems with Seen, + Add a job / remove, the switch) · **/staff-jobs/mine** (Sukhveer, Devanagari) · **/staff-jobs/ginti** (his count screen: writes `stationery_count` as `stationery.count()` does, and `stk_shelf_count` for the Lab shelf). Battery care with water ticked also writes `battery_upkeep` 'water' (the Batteries page's own record). An unseen problem shows on the Batteries page and the owner's Needs you until he marks it seen. Doors: `/staff-jobs/api/line` (his morning line) and `/api/tile` (the owner's portal tile). **Staff gate:** the portal login named in setting `sj.staff` (default 'sukhveer'), arriving by SSO as a reception user. **The switch `sj.on`** (absent = OFF) governs all of it; switching on writes `sj.since`, and no period before it is late. THE PARENT'S pieces (S1245, PLANNED planned_S683_staffjobs, DONE / RELEASED): portal.py — the owner's 'Staff jobs' tile in Assets & papers; tile_grants v56; aaj_duties.json — sukhveer.staff_jobs (kind fetch); aaj_seed.py — his line placed first; owner_console.py — `staff_jobs.console_line` read S1079-style, one Needs-you line.

**Go to's 'Yours only' (D1380).** The owner's own pages sit in group 5: Licences & agreements (`licences.py`; a manager's link stays in 4) and Sukhveer's jobs.

**The Switches card (D1380).** `/root/assetapp/switches.py`, mounted by one guarded block; it replaces `sorting_desk.switches_card` and the Jinja global `s551_switches_card` and serves the tap through `s551_switch` (owner only). `REGISTRY` lists every scan-app switch by area (scanning · papers & bills · stock & stationery · repair & maintenance · staff), each with a one-line 'what it does'; a later kit adds its own with `switches.register(key, area, label, what)`. **The net:** any setting or code key ending `.on`, `_on` or `.many` (with a dot) that is not registered is listed under 'not yet described' — so a forgotten switch still shows. The finance app's switches for the same work are shown read only with their page (Darpan's `gaadiyan.on`); Sukhveer's morning line is not a separate switch (the panel line is ON and `sj.on` governs it — the row was taken out by S1248, record S1251). Tapping `sj.on` from the card also writes `sj.since`.


---

## §48 · The Lab shelf afresh · numbered stock by its books · the NK Lab set · sets for several months · Namit's insurance WhatsApp (S1259 · S1260 · S1262, S684, 13-Dec-2026)

**The Lab shelf afresh (S1259, data only).** On 13-12 the Lab's own shelf (`stk_shelf_count`, place 'lab') was set to 0 per item; the earlier counts are kept as place `lab_pre_s1259` (reversible by the kit's undo). 'Used last month' starts from the next count. December's Reception / Sanjeevni / X-ray sets have `stk_set_issue` rows with `moves '[]'` — recorded issued, no stock moved, because the opening stock of 13-12 already counts them.

**Numbered stock by its books (S1260).** `stk_print.state`: '' (a book in stock or in use) · 'spare' (numbered below the one in use) · 'used' (finished, for the record). Remaining = the book in use from today's number (the slip book's MAX for its series) + every book above it + each spare's numbers not yet in the slip book; 'used' never counts. A books line under each item shows the in-use book first, then the stock above, then spares. A print entered below the number in use is a spare by itself (the form's 'This book' can say so). Items with no reader (Physio slip, the Lab booking slip, the NK receipt book) list their books; Remaining '—'.

**Sets (S1260).** The Lab (NK) has a set like Reception, Sanjeevni, the X-ray room and the DTH lab. 'for 1/2/3/4/6 months' beside Issue: from the first month not yet issued, each month gets its own issue lines and its own `stk_set_issue` row (one transaction, all or none); a month already issued in the range refuses the whole tap. The button carries its month (`start`): a second tap from the same page is refused; a tap with no month is this month only. 'Issued ahead' months are listed with a void × each (the owner).

**Namit's insurance WhatsApp (S1262).** `renewals_one.py --wa` (cron 09:23–20:23 hourly, `# S1262_RENEWAL_WA`): for the rm_vehicle rows 'scooty' and 'bike', each open insurance row (vehicle_rows 'ins') — '1m' from one month before the expiry, '7d' inside the last 7 days, once each per expiry date (`renewal_wa`); nothing after the expiry; cars never. Sent by `/root/finance/reception_phone_queue.py` (Sanjeevni's S1261): kind 'renewal', vendor 'Variety Stationers', caller 'renewals_one', to the Vendors page's phone (read at run time, never printed). A refusal (hours · busy · off · no_number) records nothing; the next hour tries again. Switch `renewal_wa.on` on the Switches card (Machines, vehicles & repairs) — ON since 13-12 13:25. `--wa-check` reads only.



---

## §49 · Papers to upload · No paper, kept so · the follow-up line (S1265, S686, 13-Dec-2026)

**The box (S1265, D1391).** `licences.py` one appended block, mounted last by one line in `init` (`_s1265_mount`): the list view `s1229_list` re-bound to `s1265_page_list` — the template is S1229's with the old 'Still to add' box replaced (built at mount by exact replacements; if the template is not the one it was built on, the block does not mount and says 'S1265 NOT mounted'). **Papers to upload** lists every open licence whose Paper is 'missing' and every open `lic_pending` row; **Add the paper** opens the row's paper panel, **Add it** the add page for the pending row. **No paper** (the owner only; `POST /licences/nopaper/<item|pending>/<ref>`, on=1/0) writes `lic_nopaper` (kind, ref, why, at, by_whom; an undo sets `undone_at` — nothing deleted); such a licence's Paper reads 'no paper · kept so' and it sits in the folded **No paper — kept so** list with **Undo**. `renewals_one.renew_item` re-bound once more (`s1265_renew_item`): a no-paper mark and any open follow-up go with the licence to its next period. A manager (Shavez, while `lic.on`) sees the box for his groups without the No paper button; his post is refused.

**The follow-up line.** `lic_followup` (item_id, text, at, by_whom, done_at, done_by). The item view `s1229_item` is wrapped: open follow-ups show as an orange line above the date box with **Done ✓** (the owner; `POST /licences/followup/<fid>/done`), and '+ Add a follow-up note' (`POST /licences/<id>/followup`). On the list a licence with an open follow-up has a 'Follow up' tag beside its name, and its group opens.

**The data step `heal_s1265` (once, guarded; installed 16:13 13-Dec, 6 lines).** The NK Pathology cylinder's own row 'Fire extinguisher cylinder refill — NK Pathology' (the clinic's date and period; the clinic's row as it was); Marg ERP (no paper issued), Webuzo (auto-renew off) and the DTH laptop's Labmate pending row (one-time purchase, no AMC) kept without paper; NK Pathology's CMO registration: its follow-up line (the printed end 30-04-2026 to be corrected at the CMO office) and 'Issued by' back to 'CMO Bareilly'.

**Rows added through the page this session (his login, not a kit):** 47 NK Pathology registration CMO/UPMC (5-yearly, to 06-06-2030) · 48 / 49 the Pollution Board biomedical-waste authorisations (one-time; to 2050) · 50 Labmate AMC — lab PC (yearly, 01-08-2026 → 31-07-2027, from the pending row). Papers kept on rows 1, 10, 11, 13, 14, 15, 47, 48, 49, 50.

**Next (D1392, 689):** papers kept with a licence — a set per period (the CMO 2025 submissions, each paper 're-use' or 'fresh in 2030'; Nagar Nigam's 3 bills + 3 receipts a year, read on scan exactly as printed).



---

## §50 · Paper sets · reminders by pattern · the Nagar Nigam page · the due door (S1270 – S1292, S689, 13-Dec-2026)

**The due door (S1270).** NEW `due_door.py`: `due_items(db, role, on)` gathers what is due from the licences, the renewals list, R&M upkeep and Sukhveer's jobs, each source loaded by path under a private name, `assets.db` opened `mode=ro`; numbers masked; `--json` for the parent's console ('Due soon').

**Paper sets (S1273, S1275).** `lic_set` (item_id, title, portal_url, portal_label) and `lic_set_paper` (name, fresh, file, sort; voided_at). On a licence's page the sets show above its settings; '+ Add papers', 'add the file' (only an empty line), 'fresh in <year>' marks what needs a new copy at the next renewal; the CMO sets carry 'Open the CMO portal' (`https://janhit.dgmhup.in/online`). Sets follow the licence on renew. S1275 split the combined lines one paper per line.

**Reminders by pattern (S1279).** `lic_plan` (item_id, plan, wa_stages, wa_name, wa_label). `plan`: std (the renewals list's own pace) · fire (gap 7 while more than 15 days are left, then 1 — so 30 · 23 · 16 then daily) · weekly (gap 7; daily once overdue). `RN.due_list` is re-bound so the 08:42 mail uses each row's pattern; a row without a plan keeps the old pace exactly. **Vendor WhatsApp:** a licence set to Automatic with WhatsApp, its vendor's number on the Vendors page, stages '1m' / '1m,7d'; `licence_wa.py --run` hourly (cron `# S1279_LICENCE_WA`, 09:28–20:28, ALL_OFF guard) queues through Sanjeevni's `reception_phone_queue` (kind renewal, caller renewals_one), each stage once per expiry date in `renewal_wa` (shared with S1262); a late '1m' is followed by '7d' only after 3 days; the wording counts the days left. Switch `renewal_wa.on`, on the card as 'Insurance WhatsApp to the agents' (S1292, set after every mount and once more before the first request).

**The Nagar Nigam page (S1285, S1287).** On the Civic row 'Nagar Nigam municipal taxes': `lic_prop` (prop_no unique, ward, address; voided_at) and `lic_prop_rcpt` (period, receipt_no unique, txn, demand, rebate, paid, mode, paid_on, file; one per property and year). '+ Add a receipt' saves the file, reads the PDF's own text in a separate python with a 30 s limit (`parse_receipt`, S1287: no word boundary assumed — the box's pypdf runs words together), and shows every figure for checking; Save keeps it (a new number makes the property; only a file uploaded in that reading is attached). The year due is Y–(Y+1) for a row due 30 June Y; earlier years a property has not paid are shown red; when every property has paid the year due and owes nothing earlier, the row is renewed to the next 30 June in its own transaction (a refusal keeps the receipt and says so). 'Remove' takes a sold property off the list (its receipts kept). 'Pay on the Nagar Nigam portal' → `https://ptms-citizen.nagarnigambareilly.com/`.

**Data through his pages (his login):** 48 CMO papers; GST row 52; three Nagar Nigam receipts (…417N, …418R for 2026–27; …393N for 2025–26). S1290 renamed the HICL vendor to Rajesh.



---

## §51 · The e-NagarSewa receipt (S1296, S696, 14-Dec-2026)

**Why.** The Nagar Nigam's own portal (`ptms-citizen.nagarnigambareilly.com`) showed a lapsed certificate; he paid on the state portal e-NagarSewa. Its receipt prints Property ID, Transaction Number, Transaction Date (dd-mm-yyyy), 'E-NagarSewa Ref No.' (PT + the city's 3 digits + 'YYyy' + …) and 'Fees(Rs.)' — no tax year, no tax or rebate.

**What S1296 appended to `licences.py`** (399d505e; one block, nothing above changed): `parse_receipt` hands an e-NagarSewa text (labels matched with any spacing — the box's old pypdf splits words) to `parse_enagarsewa`: property, date, fees as paid, the reference as the receipt number and the year from it ('2627' → 2026-2027, also across a century), the transaction number, mode ONLINE; the owner's name and mobile are never read. `receipt_note` names the portal and says 'check it' for a year from the reference. `s1285_box`: an empty year is filled with the property's oldest unpaid year (`oldest_unpaid`: arrears first, else the year due) and said so; a year from the reference that is not the oldest unpaid one is flagged ('check which year was paid'). `keep_receipt` normalises '2026-27' / '2026–27' / '2026/27' to 2026-2027 (anything else is refused as before). The box: **Pay on e-NagarSewa** → `https://e-nagarsewaup.gov.in/` (its login page refuses a direct link: 'Invalid Referrer'), the login steps beside it (Citizen Login · Proceed to Citizen Login · mobile and password, Register the first time — Nagar Nigam, Bareilly · View Your Property Bill & Pay Online); the Nagar Nigam's own portal the second link; a receipt line without tax or rebate shows only what was paid.

**Data through his page (his Chrome):** …393N's 2026–27 receipt (PT1372627N…, ₹757.00, 13-12-2026, ONLINE) kept 01:52; all three properties paid 2026–27; the year due 2027–28 (by 30-06-2027).



---

## §52 · The Portal home bar · 'What went out' · a notice opens its page (S1324 · S1325 · S1347, S700, 14/15-Dec-2026)

**The Portal home bar (S1324, widened by S1347).** NEW `portal_bar.py`, mounted by one guarded block at the end of `scanapp_home.init` (after S1247's switches). One `after_request` hook: for a login named in the setting `portal_bar.who` (comma or space between; absent → the default nine: bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky; an empty setting → nobody), on a 200 `text/html` answer with a `<body>` and no bar yet, it puts a style block, the fixed green bar (house icon, **Portal home** → `/portal/`, 'Scan App', 64 px, z-index 65) and a 64 px spacer right after `<body>`; `.s440bar` (the scan flow's sticky BACK bar) moves to top 64 px. Every other login, JSON, file, redirect, error and encoded answer passes byte for byte; a fault leaves the page as it was. Portal staff arrive as synthetic reception logins (`_sso_user`, no local row) and are read by `username`. VERSION stays 'S1324'; `S1347 = True`. Not on the Switches card (a list, not a switch).

**'What went out' (S1325).** `switches.sent_rows()` reads Sanjeevni's `supplier_msg` in finance.db read-only (mode=ro): kinds `renewal` (insurance and licence reminders — renewals_one / licence_wa), `stationery`, `procroom`; the last 30 days by `queued_at`, newest first, 20 at most; each row date (sent_at when sent) · vendor · what · sent (green) / waiting (amber) / not sent (red) / skipped (grey). Never `to_number` or `body`. No finance.db or no table → the card exactly as before. On his card only (the month page and the scan-app home); VERSION stays 'S1247', marker `S1325`.

**A notice opens its page (S1347).** `reader_watch.py`: `URL = /scanapp/admin#claude-reads`; the push payload carries `url` and `data.url`; the ntfy copy carries `Click` = the full address. The cron (every 5 minutes) takes it at its next run.



---

## §53 · Stationery orders · the procedure room's orders and defaults · automatic X-ray film orders (S1356 · S1357 · S1362 · S1364 · S1365, S711, 15-Dec-2026)

**The stationery page (S1356, then S1357).** `stationery.py`, appended blocks behind two scan-app settings. `stationery.page_on` (ON 08:08): the owner page — four buttons (Issue something · Monthly sets · Received · Demand order), four boxes, one stock list with tabs (numbered · printed · register · lab) and folds; `?view=old` the old page always. `stationery.order_on` (ON 09:16): the laptop 'Stationery issue' screen `/scanapp/stationery/diya` — Issue on regular items, Order on every item (stock-nil ones greyed with Order), numbered items in books left (400 a slip book, 100 a booking / receipt book; the lab's books are NK's); 'Order banao' → `/scanapp/stationery/order/<id>` with its steps (send from the reception phone; the scanned challan or bill checked on S674's form at `/scanapp/stationery/check/<paper>`; the order closes itself when its lines are received). The Physio slip's number in use and its 30-day use come from Bhati's register (finance.db `physio_session`, slip_no and day only, read only); OPD and X-ray slips from their own records. Console door `/scanapp/stationery/api/console` (owner/manager, lines: stock nil, order waiting, shortage) — the parent places them on his console.

**The procedure room (S1362).** `procroom.py`, one appended block behind `procroom.new_on` (ON 11:45). `/scanapp/procroom/stock` — every item with days left (under a month in days), Order on every item, 'received without a challan' for top-ups; the order to Yuvika with its steps; her handwritten challan's check filled in from the order (the desk's own save_lines). `/scanapp/procroom/defaults` — his default per procedure (the 32 procedures of his rate list, finance.db owner_service read only): pack size once per item (proc_pack), each line 'filled in' or 'only when used', copy from another procedure; a rate-list tick whose name fits no product asks which product. The slip's Items panel starts from the procedure's defaults (pack units shown), changed for the patient by him or Shavez; gloves come from the set procedure's own list. Every procedure-room page in simple English. Tables proc_order · proc_order_line · proc_order_paper · proc_default · proc_pack. Console door `/scanapp/procroom/api/console`.

**X-ray envelopes (S1364, placed, not installed at S711).** `stationery.py` 7087e5ff → 826eb68b: one envelope per X-ray slip — large when any study is 11×14, else small; 'used a month' from the X-ray records (last 30 days), stock = the last count + prints received − X-rays since; low under a month; the demand order suggests 250 (one print run). Door `/scanapp/stationery/api/envelopes` (owner/manager); a console line; registers the switch `xray.auto_order` ('Automatic X-ray film orders', area Stock & procedure room, default off) on his Switches card.

**Automatic X-ray film orders (S1365, installed, OFF).** NEW `/root/finance/xray_order.py` (the parent's folder, PLANNED line), mounted from `xray_film.init` by one guarded block. A tick (cron `*/30 8-20`, `# S1365_XRAY_AUTO_ORDER`, stop file `/root/finance/_off/S1365_OFF`) reads `xray.auto_order` from assets.db (mode=ro): when xray_film says a size is due and no order is open for it, it keeps a 1-box order and queues the message to the films supplier (xf_contact role films_supplier) through Sanjeevni's reception_phone_queue (kind xray_film, caller xray_order — added to supplier_msg's local lists by the data step); Awdhesh (role xray_tech) is told when it goes and when the films come; pushes to manoj + shavez. Film bills (xf_purchase) are joined to the oldest open order and close it. Reminders: no bill in 3 days → him and Shavez daily; a bill not checked by 17:00 → Shavez; not sent → him. Pages under `/finance/slips/film/order/` (the order, check, close, resend, new); his X-rays page shows the settings / who-hears-what card and the envelope line; Shavez's morning film page a status line. Console door `/finance/slips/film/order/api/console`. Tables xo_order · xo_alloc · xo_note.



---

## §54 · One stationery page · Yuvika's challans come home · the owner's tiles · a machine's AMC from its paper (S1371 · S1372 · S1396 · S1406 · S1410 · S1415, S713, 16-Dec-2026)

**Stationery (S1371, S1396).** `stationery.one_page` (his) and `stationery.one_page_staff` (Shavez's `/scanapp/stationery/diya`), both ON: one page, the Issue / Order side panel, every section folded; issues by issue (a place and a day) or by item and date; 'Who uses what' keeps the name a place knows an item by. `ENV_PRINT_S1364` = 500, both envelope sizes. `?view=old` is the old page.

**The Procedure room (S1406, S1410).** A Yuvika paper that has no bill number and sits on the pharmacy lane is moved to the Procedure room by itself — after the reading, and when the page opens. A person's own move stands; the challan's check page has a send-back button. A Yuvika paper with a bill number stays with Pharmacy. The owner's page opens with six tiles (spent, revenue, procedures done, Fibrecast in stock, waiting, the morning screen) and the financial year folded under the stock, computed by the old page's own functions; the manager's page has no rupee. `?ym=` / `?fy=` open the old page.

**A machine's AMC (S1415).** `asset_machine.py`: on a bill's page under 'Machine', 'File as a machine's AMC' — a button when the paper's words say AMC, CMC or a maintenance contract, a link otherwise; none on pharmacy, rejected, copied, page or patient papers. `/scanapp/bills/<id>/cover` is one form (machine, kind, company, from, till, cost, remind days) saved through the machine page's own `cover_add`, so its checks, reminder and audit are the same; one paper is never two covers on one machine, and can cover a second machine with its cost left blank. The bill's lane, amount and status are not touched. The manager only while `machine.on` is on. Known: a name written as one word ('MiniVIDAS') is not matched (F-2237); the reminder is the Renewals page's, with no phone message.

**His console's R&M line (S1372, S1415).** `rm.console_line` (read by path, read only, by the parent's console): next upkeep = the earlier of the repeating jobs and the Service logs; next renewal = the nearest of the Renewals list and the machines' AMC / CMC / insurance. Of one machine only the cover that runs longest counts; a warranty is not a renewal; a cover ended over 60 days ago is not named.


---

## §55 · The OT system — the drums, the OT store and kits, the OT tiles (S1562 · S1564 · S1563 · S1568, S745, 23-Dec-2026)

**Where it lives.** Two modules of the asset app, each mounted by one guarded block at the foot of `asset_register.py` (S1562, S1564), each with its own tables and its own door (`may_open`: the owner always; a manager or a login on the module's own list while its switch is ON — `otd.on` / `ots.on`, both on the Switches card). Neither uses the reception allow-list.

**The drums (`ot_drums.py`).** Tables `otd_drum`, `otd_item`, `otd_pack_item`, `otd_check`, `otd_mark`, `otd_autoclave`, `otd_people`. Six drums seeded from his template with his corrections (Manman: drill handpiece 2, K-wire handpiece 1, cable 1, drill chuck key (चाबी) 2; the Manman SAW pack). The team: `/scanapp/ot/drums` (autoclave today — one select-all tick, any unticked), `/scanapp/ot/drums/<id>?mode=refill|check` (one item at a time with its photo, ✓ / कम है / टूटा; a pack's lines ticked). His: `/scanapp/ot/drums/admin` (every line, pack lines, photos, the period, each drum's own period, who opens). A refill must mark every line; a pack ticked ok with a line unticked is short.

**The OT store and kits (`ot_store.py`).** Tables `ots_item`, `ots_move`, `ots_receipt`, `ots_kit`, `ots_kit_item`, `ots_kit_log`, `ots_tpl`, `ots_people`. Places: लोहे वाली अलमारी (3 × 3: बायाँ / बीच / दायाँ × ऊपर / बीच / नीचे; the lower two hold implants and instruments), OT वाली अलमारी (ऊपर / बीच / नीचे), Injection बॉक्स (19 lines, minimum 1). 146 lines seeded (OT MEDICIN DTH, the sutures, ALL TYPS WIRE, the injection box). The team: home `/scanapp/ot/store`, find by shelf / category `/find`, the weekly count shelf by shelf `/count` (the number and the nearest expiry; the first count records the shelf; 'यहाँ नहीं' takes a line off a shelf), a paper in `/in` (photo + lines; the nearer expiry kept while old stock remains), used in a case `/use`, the kits `/kits` (make: every line ticked, the linked lines off the count; give: one fewer ready). His: `/scanapp/ot/store/admin` (laptop and phone: the drums table, to order by supplier, expiry, kits, settings — autoclave days, count days, expiry warning — who uses what, every line, the last 40 changes) and `/scanapp/ot/store/admin/kits` (add and edit kits; his old lists offered, applied only by his tap).

**The portal (S1563, the parent's file).** 'OT drums' and 'OT store' in Surgery: his open his pages; Shavez and the logins on each list see theirs while the switch is ON (read read-only from `assets.db`); an OT-only login is not shown S444's 'no work'. **Shavez's home (S1568, the parent's file):** OT store / OT drums in his Assets & papers box.

**Next (763, D1632):** a case on 'used' and on a kit given (TPA / Paying / Package / Ayushman, added by clinic ID); the DTH pharmacy borrow record and its open list; the pack pick lists and the K-wire / implant stock checked against the sheets (the parent's 15:15 note); his own two portal tiles off (F-2405). The master OT medicines list (the parent's) is read when it is live.


---

## §56 · Papers read by themselves, the desk on phone, the OT store tied to the master list, Round 2, the one-time count (S1570 · S1571 · S1576 · S1577 · S1581 · S1584 · S1585 · S1586 · S1588 · S1589 · S1591 · S1592, S763, 23/24-Dec-2026)

**Other-document papers (S1571, `otherdoc_read.py`).** A paper on the Other-document lane is read like a bill (supplier, number, date, amount) by a crontab line (`# S1571_OTHERDOC_READ`); nothing is moved off its lane by the reading. **The X-ray Go to (S1570):** one line on the scan app menu to the parent's `/finance/slips/xray`.

**The desk on phone and Fold (S1576, `desk_mobile.py`).** His FINAL: a back button and the phone's Back to the list, the scan full width, the choices below. It reads the desk's own page; `sorting_desk.py` untouched. Switch `desk.mobile` (the owner always).

**The store and the parent's master list (S1577 `ot_library_link.py`, S1592 in `ot_count.py`).** Each `ots_item` carries `lib_item_id` and `lib_how` (`auto` / his own). `sync_links` runs before every library or counts read: merges followed (`otl_merge`), the parent's `otl_store_link` (`ots_key` = `ots:<id>`) applied where the link is not his own, then `auto_link` by name. All reads of `finance.db` are mode=ro. His page `/scanapp/ot/store/admin/library`. **The counts door** `GET /scanapp/ot/store/api/counts` → `items[{item_id, name, unit, have, nearest_expiry, places, lines}]` and `own[{key, name, cat, have, nearest_expiry, place}]` — the parent's case pack reads it; its field names are a contract (a change is a board line first).

**Round 2 (S1581, `ot_cases.py`).** Tables `ots_case` (clinic ID, the name shown, TPA / Paying / Package / Ayushman) and `ots_borrow` (from the DTH pharmacy: what, how many, who, when; settled in kind or to his DTH account). The name comes read-only from `finance.db` `patient_ref` (merged ids followed); `assets.db` keeps only the clinic ID and the name. Switch `ots.case` OFF. `ot_store.py` is wrapped, never edited.

**The one-time count (S1584 · S1585 · S1586, `ot_count.py`).** `/scanapp/ot/store/count` (save `/scanapp/ot/store/count/one`): four sections — sutures (fixed in the suture box), injections, the injection box (fixed, box B), OT items; how many and the nearest expiry first; the shelf by a 3 × 3 drawing (शेल्फ 1 ऊपर / 2 / 3 × बायाँ / बीच / दायाँ); a second pass lists what has no shelf; implants not in it. Switch `ots.count1` OFF (the owner always); `ots.count1_since` marks the start.

**The names (S1588 · S1589, data).** Each line named as he identified it, the generic in brackets; double lines folded (kit lines re-pointed); every step has its backup JSON on the box and an undo.

**The Switches card (S1591_SWITCHES_SHORT, `switches.py`).** OFF switches first, each area folded, a tap changes a switch in place.

**Open:** Sceptre unknown; F-2405 (his own two portal tiles); the 'by the same name' label counts automatic links (cosmetic, F-2418).


---

## §57 · The count's split by expiry; stationery numbers asked on a challan; the books that last came; the Booking slip read from NK's records (S1596 · S1625 · S1626 · S1628 · S1629 · S1630, S768, 24/25-Dec-2026)

**The count's split by expiry (S1596, `ot_count.py` dfe1c309).** On `/ot/store/count` each line takes up to 8 count-and-expiry pairs ('+ दूसरी expiry', a ✕ to take one off, 'कुल N' when more than one). Saved as `{lots:[{q,e}]}` to `/ot/store/count/one`; pairs of one expiry are added together; a pair with an expiry and no count is refused. Table `ots_lot(item_id, qty, expiry, at, by_whom)`; `ots_item.qty` = the total, `ots_item.expiry` = the nearest dated part — so the counts door's `nearest_expiry` is read exactly as before. The one-expiry save works as before and keeps the split in step; the page shows the split only while it adds up to the line's count (a use or receipt after the count changes the count, not the split).

**Stationery numbers (S1625 · S1626 · S1628, NEW `stk_numbers.py`; `stationery.py` 7cc31178 mounts it last).** A Numbered item's stock is its ranges (`stk_print`); a sorted challan line only adds books. 'Numbers to enter' stands at the top of `/stationery`, `/stationery/diya` and `/stationery/sort` (the owner, and who may sort — `stationery.may_sort`; staff words in Devanagari): every line of a numbered item on a live stationery paper — the clinic lane by `_paper_sql`, or an all-NK paper on `lab_purchase` by the account's own rule (S1626) — sorted on or after `stationery.numfor_since` (default 2026-12-14) with no range yet. From = printed up to + 1, To = From + books × the book's size − 1. Up to 6 ranges a line (S1628); a range that wholly covers an earlier print not yet tied to any paper takes it (said in the answer); a part-overlap, a print tied elsewhere, or ranges overlapping each other are refused. Save → `stk_print` rows on the paper's day, note `challan <no> · <stamp>`; `stk_numfor(line_id, print_id, how)` and `stk_numfor_part(line_id, print_id, new/taken)`. 'This is it' takes a print typed by hand that day; 'No numbers on these' closes a line. Door: POST `/stationery/numbers/save`.

**The count of a numbered row with no in-use reader (S1629 · S1630).** `stationery.s1357_issue_rows` is re-bound: where the count would be '—', the Booking slip (src `lab_booking`) shows its books LEFT read from NK's `/root/labdata/lab.db`, mode=ro — a printed 100-book is out once any of its numbers is on a sample or a collection not cancelled, or on `lab_slip_cancel`, or the book is registered in `lab_book`; the line says the books out, the number last used and the slips used in 30 days. Any other such row (the NK receipt book, the clinic's receipt book once printed) shows the books that last came ('10 books (25-12)') and 'number in use not read yet'; the Booking slip falls back to that when `lab.db` cannot be read. The NK receipt book's numbers are recorded nowhere (F-2439).


---

## §58 · The item history; the NK receipt book given book by book (S1633 · S1634 · S1635, S778, 25/26-Dec-2026)

**The item history (S1633, NEW `stk_history.py`; mounted from `stk_numbers.py`).** On the one Stationery page (`#s1371`, the owner's `/stationery` and Stationery diya), every item's name in the Regular and Numbered folds is a button (role=button, keyboard Enter/Space) that opens a side panel: the name, its kind and place, four facts, filter chips (Everything / Came in / Went out / Counts — Prints and Numbers used for numbered books), then every line newest first, under month headings with the month's in and out. Lines: a challan line counted into the stock (`stationery._counted_sql`: the paper, its rate, who sorted, the paper's date when it differs; a link to `/bills/<id>`) · received without a paper (`stk_recv`, its note) · an issue (`stationery_move`; a monthly set marked through `stk_set_issue.moves`; the staff sheet's lines by `HISTORY_BY`) · a count (found, the book's figure, the difference; the opening count) · a print (`stk_print`, its range and books; tied to its challan through `stk_numfor` / `stk_numfor_part`) · the staff sheet's day notes (`stk_hist`) · voided lines kept, struck, '—' after them. Numbered items' challan lines are not shown (their print stands for them). For the **Booking slip** NK's `/root/labdata/lab.db` is read read-only (`mode=ro`, numbers and days only): each 100-book opened (its first number's first day, or the lab's own book list) and the numbers used each day for the last 60 days. **The stock after each line** is replayed in each record's own moment by `stock_book`'s rules (a count sets it; papers and no-paper receipts add; issues take away; voided lines skipped); counted items show '≈' between counts; the walk holds the last line equal to `stock_book`. The door: GET `/stationery/history/<int:iid>` (JSON) — the owner, or who may sort (`may_sort`: a manager while the desk is on); anyone else 403; an unknown item 404. Simple English for every login (S1634; his rule of 15-Dec).

**The NK receipt book given book by book (S1634 · S1635, NEW `stk_give.py`).** For the active numbered items with source `nk_receipt`, the Numbered fold's row gets one button, **Give next book to NK: <range>** — the next free book of the printed ranges in number order, split by the book size (100). POST `/stationery/books/give {item, from}`: `may_issue` (the owner; a manager while 'Stationery diya for managers' is on) and the switch `stationery.give_books` ON (absent = OFF; registered on the Switches card at mount); `from` must be the book the screen offered, else 409 and the screen reloads (a second tap or another phone). A row in `stk_book_issue(item_id, print_id, from_no, to_no, place 'lab', day, ts, by_whom, at, voided_at, voided_by)`. 'Saved.' with Undo until the page is left; POST `/stationery/books/undo {id}`: the giver the same day, the owner any time (Void on his page, 'Last given: …'). The row (rebinding `s1357_issue_rows`, only while ON): 'N books left' and 'Old book still in use at NK' until the first book is given, then 'With NK now: <range> (given dd-mm)' · printed up to. **The start (S1635):** giving begins at the first number of the lowest print tied to a challan (`suggest_from`); books printed before it count as used. The number is written ONCE into `settings` as `stationery.give_from.<item id>` = '<first> <day>' at the scan app's start (`mount_db`, INSERT OR IGNORE; never moved). For the NK receipt book: 10301 (challan 2990, 25-12); 9201 – 10300 (11 books since April) counted as used — one line in its history. Every book given is a line of the history (−1, the books left after it).


---

## §59 · The stock counts right (S1642, S782, 26-Dec-2026)

**NEW `stk_counts.py`, mounted LAST from `stationery.py` (one guarded block after S1625's).** It re-binds stationery's functions by name — every reader looks them up when called. **The stock's one rule (`_counted_sql`):** a clinic-side line on a live Stationery & packaging paper (S568's `_paper_sql`, as before) OR an NK-side line of an item kept at the lab (`stk_meta.place='lab'`) on a live Stationery paper or a live NK Pathology paper (`lane='lab_purchase'`); never a line on a paper that is a live supplier statement's bill (`stationery_stmt.bill_id` / `nk_bill_id`). `account_rows` drops a statement's own bill. **A listed supplier's bill or estimate** sorted into Stationery (`save_lines`) gets no stock lines — its goods are its challans'; lines it had are voided with the words. **The line's clock:** triggers `s1642_line_day_ins` / `s1642_line_day_upd` on `stationery_line` set `ts` to the noon (IST) of the line's `day` when that day is earlier than the sort day — both write paths (the Stationery page's sort and the desk's `_s715_day`) set the day after the save, so the rule sits in the database. **Never issued:** `issue` refuses a counted or numbered item; `s1215_sets` shows such set lines inactive ("counted monthly, not issued") and the set editor lists regular items only. **Orders:** `_s1357_order_state` / `s1215_kept` count a receipt as 'came' only when its paper was first sorted (MIN of its lines' `at`) after the order's own `at`; a numbered item by prints made after it or tied (`stk_numfor_part`) to a line sorted after it; `s1215_order_rows` suggests books × the book's size of the last challan line. **Counts:** `count` and `staff_jobs.save_count` delete today's earlier count of the item (audited) before writing — a second count the same day replaces the first (the Lab shelf too). **Packets:** `to_sort` pre-fills an item kept in packets of N with the unit read from the paper, so `pack_check` asks; the sort save (`s674_sort_save`, re-pointed) shows the Check to the staff login too, in English. **`item_used`** also counts prints, no-paper receipts, set lines, use names, shelf records, books given, day notes. **Set issues:** unique index `s1642_set_once` (one live issue per place and month). **The data step** (`stk_counts.py --data`, once; `--undo` puts every value back from `stk_s1642_undo`; `--look a --after b` prints the stock that changes): the triggers, the index, the lines re-stamped, the same-day count pairs merged (the later stands with the first one's opening and 'book said'), the Ayushman pad's B-0235 line lifted as NK dated 26-Oct (his word 07:07).



---

## §60 · The numbers, the sets and the words right (S1646, S1648, S1649, S784, 26-Dec-2026)

**The mount chain:** `stationery.init` → `stk_numbers.mount` (→ `stk_history`, `stk_give`) → `stk_counts.mount` → `stk_books.mount` → `stk_sets.mount`; each re-binds stationery's functions by name, so every reader gets the last one; each guarded — if one cannot load, the chain before it stands.

**`stk_books.py` (S1646).** *The number in use* (`s1214_slips`): for OPD and X-ray, the highest slip of state ok / missing in the open book — the parent's `slip_book.book_id` (S1644) — inside its range; with no slip yet, its start − 1; the 30-day count of live slips. A finance.db without S1644's key reads exactly as before. *The books line* (`s1260_books`): the desk's books (`slip_book_log`) are matched to the prints they came from — for each stretch of numbers a book shares with a print, the print among those holding it that was made last on or before the book began, else the oldest; an ended book's highest number marks its print's numbers up to it as gone; the print holding the open book is 'in use' (its numbers after the number in use left); a print with nothing used is stock; one below the open book with numbers left is 'spare'; a print marked 'used' never counts. Physio keeps the S1260 rule with its used numbers read from `physio_session` (`s1260_used_in`). *Remaining for the lab* (`s1214_model`): the Booking slip = books left (`stk_numbers.booking_state`) × 100, the NK receipt book = books not yet given (`stk_give.state`) × 100; `lasts`, `is_low`, `low_n` from them — the order list, the home tile and the console read them; the one page (`s1357_issue_rows`) keeps its own words (a flag around its call). *Ties:* `save_lines` moves a line's tie (`stk_numfor`, `stk_numfor_part`) to the new line of the same item on a re-save; a numbered line no longer on the paper, or a paper taken out of Stationery (`void_lines`), lets its own new prints go (voided), refused while a book of them is given out; the print void (k1) unties its line (it asks again) and voids the books given from it. *Orders:* a numbered line typed '2 books' or '200' wants that many numbers. Data step: 'Receipt book — Clinic' retired; a tie stranded on a voided line moved to the paper's live line; undo in `stk_s1646_undo`.

**`stk_numbers.py` (S1646, written once from six patches).** The card asks by the paper's first sort (A6); a line in pieces is numbers (B7: more than 100, or a unit naming numbers); a long range is not pre-filled; a new print below the number in use is 'spare' (B6); a 'used' print is never a book left or offered (B3); English for every login (B9); the owner's card lists 'No numbers on these' lines of 30 days with Undo (`POST /stationery/numbers/undo`, owner only). **`stk_give.py`:** the books counted as used before giving began are the untied prints below the lowest tied one (B4); one live book per first number (index `s1646_give_once`, B13). **`stk_history.py`:** a 'used' print adds no book; old books from `stk_give.old_books`; a Booking book used only by a cancelled slip is dated by its print; the NK receipt facts follow the giving switch; 'No numbers entered' lines shown.

**`stk_sets.py` (S1648).** The set issue view (`s1215_issue`) wrapped: a set issued for a month after the day it is made gets its lines' `day` = that month's first day (their `ts` unchanged, so the stock is as before); `_s1215_use30` and `_s1356_used30` stop at today; the set void (`s1215_unissue`) replaced by one that says, line by line, stock back or 'the count stands'; the one page's never-touched regular items say 'not counted yet' (and leave the console's nil line). Data step: earlier set issues made ahead dated to their month (undo `stk_s1648_undo`); the look counts two live set lines for one place and item (C17).

**The words (S1649, `stationery.py` 4b37e1c0, `stk_counts.py` 06072f94).** Every word selector serves its English half to every login; the one-item screen, its count card (GINTI_TPL's anchor 'Count'), the many-items screen, the S1356 issue screen, the staff sort page (STAFF_WORDS), `issue()`'s refusals (DTH named), OFF_LINE and the screens' flashes are English. The sort page's answer is the full answer for every login; a product made from an unmatched name is named in it. `clinic_papers._page_ok` is re-bound at init: a challan of a listed supplier with live stationery lines may not become a page of another paper.


---

## §61 · The X-ray envelopes, one 30-day window, the AMC form's joined name (S1651, S1654, S786, 26-Dec-2026)

**The mount chain** gains its last link: `stationery.init` → `stk_numbers.mount` (→ `stk_history`, `stk_give`) → `stk_counts.mount` → `stk_books.mount` → `stk_sets.mount` → `stk_env.mount`; each guarded.

**`stk_env.py` (S1651).** *`s1214_xrays(after, upto=None, cut=None, cut_to=None)`* re-bound: one envelope per X-ray slip (state ok); a study's size is its newest `xf_study` row (the parent's table keeps every change, as `xray_film` reads it); a slip with any 11x14 study is large, every other slip small — those whose studies have no size are counted small and returned as `unsized`; a Free X-ray (`xray_noslip_answer` kind photo act free, or Check karein's `record_check` 'free X-ray' on a `pg:` photo) is one small envelope, returned as `free` (inside `8x10`; `''` is always 0). The window: after `cut` (a count's `ts`, IST) — a slip of the cut's own day counts only when its `logged_at` is later — up to `cut_to`; a plain day cuts at that day's end, so an old call reads as before. `stationery.s1214_model`'s two envelope calls pass the counts' `ts`; S1364's own reader takes the two extra arguments and ignores them, so the page stands whole if `stk_env` cannot load. *`stk_history._facts`* re-bound: for an envelope (stk_meta src `env_large` / `env_small`) 'In stock now' is the page's row `now`, with 'less N X-rays since dd-mm' (and 'N without a film size, counted small', 'N free X-rays' when there are any).

**One 30-day window (S1651).** Every reader of 'the last 30 days' takes `day > today − 30` (and, where it matters, `day <= today`): `stk_sets._s1356_used30`, `stk_give.state` (n30), `stk_history._facts` ('Went out'), `stk_numbers.booking_state` (month) moved from `>=`; the rest already were.

**The AMC form (S1654, `asset_machine.py` 2effeec5).** `s1415_joined(name, flat)`: two or more of the machine name's words in a row, written together on the paper (six letters or more, every space and sign taken out), count as those words; `s1415_machines` scores the union of the whole-word match and the joined match (+5 for the serial, as before). One name word inside a longer word still counts nothing; a tie still picks none.


---

## §62 · Stationery and R&M written once, the no-words mails, the totals line (S1656, S1662, S1667, S1668, S789, 26-Dec-2026)

**`stationery.py` written once (S1656, 70960f84).** `init` is ONE function: the S568 mount, then each later layer's part under `# was S1214: …` in the order they ran (S1214 K1 posts · S1215 K2 pages · S1216 scanapp_home · S1260 two posts re-pointed · S1356 the switch's words · S1357 the order doors · S1364 the envelopes door · S1371 the new doors · S1625 stk_numbers · S1642 stk_counts · S1649 the join guard); `ensure` likewise (S568 DDL + S674 · S1214 tables · S1215 DDL · S1260 stk_print.state · S1371 stk_use + use_word). Every other re-bound function is bound once: each earlier step carries the name the next step calls (`_s1214_stock_page_old`, `_s1356_stock_page_old`, `_s1371_stock_page_old` → `stock_page`, and so for `many_page`, `s1214_model`, `stock_book`, `issue`, `add_item`, `resolve_product`, `inventory`, `item_post`, `may_sort`, `_back`, `s1214_print_post`, `s1214_slips`, `s1215_order_rows`, `s1215_sets`, `s1356_rows`, `s1357_console_lines`). VERSION "S1371"; PLACES with the DTH lab; SETS_S1215 with the Lab (NK); ENV_PRINT_S1364 500. `S1214_STOCK_TPL`, `S1214_TOP_TPL`, `SETS_TPL_S1215`, `S1371_CHECK_TPL` are literal final text. The `stk_*` modules re-bind the same names at mount as before.

**`rm.py` written once (S1662, 8dad6c31).** `init` ONE function: S1059's mount (its not-mounted return stays), then each layer's part under `# was the layer over _init_…` (S1120 vehicles · S1124 staff screen · S1126 tracker door · S1150 the six reception doors re-pointed · S1213 machine block · S1220 quick log · S1223 UPS rule + batteries hook · S1221 batch · S1225 tile · S1227 the simple job form); `ensure` likewise. 22 functions bound once the same way (`_vctx`, `_ctx`, `menu_items`, `qgroup`, `quick_items`, `quick_save`, `page_main`, `sync_safe`, `machine_folds`, `console_line`, `s1221_model`, …); TABLES once (12 tables); `tile_line` is S1228's. `MAIN_TPL`, `JOB_TPL`, `QUICK_TPL`, `S1221_TPL`, `VEH_TPL`, `VONE_TPL`, `FOLDS_TPL`, `S1151_TPL` literal final text; the ten `S…_PLACED` flags are True.

**Renewals mails (S1667, `renewals_one.py` 70ff84e2).** `intake_mail` stores a mail with none of `MAIL_WORDS` as status `no_words` — kept (the mail key stops a second copy), never on 'Found in your mail', never counted, cannot be answered. `renewal_mail_s1667(id, at)`: the mails the data step set aside.

**The machine page's totals line (S1668, `asset_machine.py` 47f9bf05).** `totals_line` adds the machine's R&M jobs — `rm.jobs(db, owner, ' AND asset_id=?')`, the ones made on this machine (`asset_created_at`), for a login that `rm.may_see` — to the Service-log count and spend. Without rm.py running, the line is as before.


---

## §63 · R&M Paid? on the sorting desk; Done on Renewals makes the job (S1671, S1672, S793, 26-Dec-2026)

**`rm_pay.py` (NEW, S1671, 7b25cd62) and `rm.py` (f6bff762).** `rm._s1671(db)` runs `rm_pay.sync_all(db)` after `make_job`, `update_job` (when something changed), `link_paper`, `left_rm` and `post_void` — inside the caller's transaction (it begins one when none is open, so a savepoint's RELEASE never commits by itself), each job in its own savepoint; a fault prints `S1671 rm_pay …` and the R&M save goes on. `sync_all` brings level every job that is Paid or whose payment R&M wrote. `plan(db, jid)`: the job's papers on R&M (`papers_of`), role `bill` first, else `estimate`; a paper with any live allocation of another payment, or `bills.paid_on`/`paid_amount` noted, is left alone ("already paid on the desk"); the money = `rm.spend(job)` (final, else printed) handed out in paper order, each capped by `sorting_desk._s560_outstanding`. The record: `sorting_desk.record_payment(db, None, allocs, (paid_on, amount, mode, 'RM-000n'), note)` once; then `_s560_update_payment` in place; Not yet / a voided job / nothing left → `paper_payment` voided + `_s560_void_allocs` + `payment_voided` audits. `rm_desk_pay(job_id, payment_id, made_at, made_by, snap, voided_at, voided_by, why)`: one live row per job; `snap` = the job's paid line; a payment voided on the desk by a person (`why` 'voided on the desk') is not written again while `snap` stays the same. `rm_pay.line(db, job)` — the card's line under Paid on, read only (no table made on a GET). `data_s1671.py` (beside the real app): every Paid job once; `--undo` voids every payment R&M wrote.

**`rm.py` (S1672, f6bff762).** `_s1672_done_again(ro, db, j, l, it)`: in `sync_renewals`, where the job's link points at an item a person has since replaced, the chain from the link's item to the open one is walked; each step whose new row's `source` is not `rm` (typed, done, mail) is one renewal → one `make_job(... again_of=prev)` with `work_date` = the old row's `renewed_on`, the fields `title, trade, place, person_id, asset_id, asset_created_at, for_whom, repeat_months` copied, `final_amount` = `renewal_done.paid` of the new row, `paid_mode` '', a note; audit `done_from_renewals`; the old link voided, a new one from the last job to the open item. The open item's expiry is the person's (source not `rm`, so `sync_renewals` never rewrites it). `_s1213_after` also runs `sync_safe` after `s890_renewed`, `s1130_done`, `s890_mail` POSTs that succeed.


---

## §64 · The Procedure room written once; his pages answer the browser's boxes (S1677, S1680, S794, 26-Dec-2026)

**`procroom.py` (S1677, b2489024).** `init(ar)` is ONE function: S634/S831's routes, S1133 and S1137 mounts, `MOUNTED`; then under `# was the layer over the init before it:` S1236 (the day door, desk.js, `s1236_fillnow`), S1238 (the keep door, `s1238_order`), S1362 (`s1362_ensure_path`; `vf["s634_page"]` wrapped by `s1362_page` while the new room is on; the S1362 routes; `s1236_js` → `s1362_desk_js`; `_s1362_reg()`), S1406 (`ar._bg_extract` wrapped once — `was` — so a reading's slip goes home; `s1406_can_back`; the back door; the switch registered), S1410 (the tiles' globals; `vf["s634_page"]` wrapped by `s1410_page` — its saved page is `was_l6`, its own name since S1406's wrapper holds `was`); `return VERSION`. Each chain's earlier step is a def under the name the next step calls: `_s1236_day_arg_was`, `_s1236_page_was`, `_s1362_morning_page_was`, `_s1236_save_was`, `_s1362_morning_save_was`, `_s1362_save_morning_was`, `_s1362_morning_view_was`, `_s1241_fin_day_was`, `_s1362_in_unit_was`, `_s1406_waiting_was`, `_s1362_menu_was`, `_s1137_taken_scans_before`, `_s1137_month_view_before`, `_s1138_month_view_before` (was `_s1137_month_view`), `_s1137_remove_photo_before`, `_s1137_month_page_before`; `read_photos`, `taken_scans`, `month_view`, `remove_photo`, `month_page` stay bound once to their S1137/S1138 versions. `VERSION` "S1362", `PAGE_TPL`, `MORNING_TPL` (S1362's English wrap included), `S1362_CHECK_TPL`, `S1362_STOCK_TPL` are their final text; `S1362_MORNING_EN`, `S1410_TOP`, `S1410_YEAR`, `_S1406_A/B`, `_S1410_A/B` are gone. Tools: `03_WORKING_PAPERS\S794\tools\` (`fold_pr.py`, `cmpcode.py`, `mutate_pr.py`, `runmut_pr.py`).

**`owner_boxes.py` (NEW, S1680, a271014c) and `switches.py` (690fce30).** `switches.init` mounts `owner_boxes.init(ar)` in a guarded block (a fault prints `S1680 owner_boxes NOT mounted` and the app runs as before). `init` loads `/root/portal/home_frame.py` (env `HOME_FRAME`) by path as `home_frame_s1680`, requires `dialogs`, hangs `_after` on `ar.app.after_request` once. `_after(resp)` = `HF.dialogs(resp, request, _who)`; `_who()` = `'manoj'` when `g.user['role'] == 'owner'`, else `''`. `dialogs` itself is the parent's (S1661): a GET 200 text/html answer for 'manoj' gains `<script id="s1661dlg">` right after `<body>`, once; the switch `/root/finance/_off/S1661` (env `S1661_OFF`) turns it off for every app. If the parent changes `dialogs()`' signature or `OWNER`, this file follows.


---

## §65 · The OT store page v2, the opening stock, Licences written once, the archive folder, Back / Home / Forward (S1689, S1690, S1692, S1693, S1697 — S805, 27-Dec-2026)

**`ot_store.py` (S1689 → S1693, 2bd5d19a).** His page `/ot/store/admin` is `ADMIN_TPL` + `admin_view` as the S803 FINAL: the blue band, six status cells, the contents as JSON in `<script id=o2data>` drawn by the page's script (by category / by place; filters all · to order · expiry due · not counted · no shelf, their counts equal `summary()`; a row opens one panel — history newest first, the first 20 inline, "all N rows →" from `GET /ot/store/admin/item/<id>/history` (owner only, read only) — beside its edit form). The OT almirah's 3 × 3 cells (`GRID`, `SHELF_CELLS`, `shelf_parts`, `shelf_en`, `_in_cell`) are stored like the iron almirah's (`L-T` … `R-L`); `shelf_ok()` keeps the suture box on save (F-2502). `ref_view` masks a case's clinic ID to its last 4; `fold_moves` shows a re-type within a minute as one row. S1693: `opening_marks(db, rows)` — a line's first `count` move at or after `ots.count1_since`, carried through the same person's re-types within 60 s, is its opening count; `history_rows` tags each row `open` / `old` / `''` (8 fields); the page shows "opening stock: N" (no change figure) and folds the older rows under "▸ before the opening count · N rows". Nothing stored changes for this.

**`ot_count.py` (S1689 → S1693, ec4afe6d).** `count_move()` writes ONE `ots_move` per settled value (the same person's own count of the line within `FOLD_SECS` 60 is brought up to date; a count that changes nothing writes no row); `_stamp()` reads the app's minute stamps and second stamps (F-2501). S1693: step 1 lists each section's lines still to count first (the order fixed when the page opens), the heading "d / n हो गए · m बाकी".

**The data.** S1689: 13 expired lines → 0 (one `out` move each), Rubber sheet + Surgical sheet; undo `.s1689_data_undo.json`. S1693 (`data_s1693.py`): every active line not counted since `ots.count1_since` (implants left out) with a stock or expiry → both NULL, its lots deleted, one move ("set to blank for the one-time count"), `counted_at` untouched; marker `s1693.data`; undo `.s1693_data_undo.json`. Blank, not 0: `all_items` reads NULL as "uncounted" (never "out", never on `to_order`, no staff alert) — D1727. A team count after it becomes that line's opening stock.

**`licences.py` (S1690, 9e4493f3).** Written once: one `_s1265_mount`; the item route ONE view; `_RN_RENEW`, `_RN_TOP`, `_SD_PARTS`, `_RN_DUE_LIST`, `_ITEM_BASE` in place of the old `OLD[...]` dict; `S1292_MOUNTED`; `FOLDED = "S1690"`; `VERSION` stays S1229. Every page and `licence_wa.py --check` as before.

**The archive folder (S1692).** `/root/assetapp/_archive_S1692/` holds the seven unused files (its `FILES.md5`); nothing imports them.

**`portal_bar.py` (S1697, d2d52ba8).** Loads the parent's `/root/portal/home_frame.py` read only by path (`HOME_FRAME`): for a login on the bar's list the green bar gains `nav_pair` Back / Forward (Hindi Wapas / Aage; Dr Bhawna English) and `nav_js` (the tab's trail in sessionStorage, paths only, shared with the finance pages); any other logged-in login but the owner gets the `s1697nav` pill (Wapas · ⌂ · Aage) at the foot-left, never on paper, removed inside a frame, the page's foot padded 72 px. The owner's pages get the parent's own pill (`s1694nav`) through `owner_boxes._after` → `home_frame.dialogs` → `owner_nav` — loaded at the app's start, so a restart after a home_frame change brings it. Off: `/root/finance/_off/S1694` (the parent's switch). home_frame missing: every page as before, one log line "S1697 back/forth NOT on". The parent's 05:45 login walk reads a page's way back (`s1694b`, `s1694nav`, a ← link).


---

## §66 · Four files written once (S1717, S1719 — S806, 29-Dec-2026); the scanner's next step

**The method (S1717, S1719).** A name defined again later, the earlier one kept under a saved name and called by the new one, is written once by giving the earlier body the name its next layer already called and deleting the saving line (`_s1142_row_was = _s1130_row` gone; the first `def _s1130_row` is now `def _s1142_row_was`). Every body keeps every byte; the proof compares each module's functions by byte code, constants, names and defaults (`eq_s1717.py`, `eq_s1719.py`), every other value by equality, then walks the real app. A tuple or string rebuilt from itself (`DDL = DDL + (...)`) holds its final value where it is first set.

**`renewals_one.py` (1cb01039).** `section_top` (S1143's Vehicles link over `_s1143_top_was`), `init` (S1262's switch words over `_s1262_init_old`), `_s1130_row` / `_s1130_come` (S1142's Add the paper over `_s1142_row_was` / `_s1142_come_was`), `_keep_form` (S1147's Save the date over `_s1147_form_was`); `DDL` holds renewal_desk_no (S1140) and renewal_fix (S1142); `TABLES` seven; `KEEP_HOW` with "date"; `CSS1142` the two style blocks; `FOLDED = "S1717"`; `VERSION` S890. `every_word(1)` → "1 month" (F-2106(b)). The parent's path imports (`vehicle_rows`, `fix_expiry`, `add_vehicle_row`, `VPAPER`) unchanged.

**`sorting_desk.py` (f33c0fd2).** `waiting`, `_hint`, `covers`, `save` over `_s1106_*_before`; `paper_json` S1140 → `_s1140_paper_before` (S1106) → `_s1106_paper_before` (the first); `DDL`'s last line the credit_note table, `S835_DDL = DDL[-1]`.

**`/root/shared/scan_checks_s441.py` (ea5866cb).** `answer` S1101 → `_s1101_answer_before` (S1091) → `_s1091_answer_before`; `_refused_pair` → `_s1091_refused_pair_before` (asset_register still calls it by that name: the first body); `s1091_apart` → `_s1101_apart_narrow`; `s1091_settle` → `_s1101_settle_1091`; `settle_differing_s826` → `_s1101_settle_826`; `VERSION = "S441.3"` once; the `pass` / `s1101` command lines each bind `_db` and `r` in their own branch.

**`claude_reader.py` (8ee6317a; S1439 Sanjeevni's, told first).** `clean` S1017 → `_clean_before_s1017` (S973) → `_clean_before_s973` (S835) → `_clean_before_s835`; `clean_summary` S1091 → `_clean_summary_before_s1091` (S754) → `_clean_summary_before_s754`; `_post` S783 → `_post_before_s783`; `clean_pharmacy` → `_clean_pharmacy_before_s783`; `read_pharmacy` S1439 → `_read_pharmacy_before_s1439`; `PROMPT` = `_S835_PROMPT_BEFORE` (the first text) with S835's kinds and rule; `SUMMARY_PROMPT` = `_S754_SUMMARY_BEFORE` + S754's keys. **Kept as it was:** the pharmacy prompt's guarded chain — `PHARMACY_PROMPT` and the max-tokens fallback `_S783_PROMPT_BEFORE` re-bound in step by S841, S973, S1017 (each only when its anchor is found; `S841_READY`, `S973_READY`, `S1017_READY`), then S1439's rule. `FOLDED = "S1719"`; `VERSION` S550.3.

**The scanner, next (D1754).** His report of 20:45 (Shavez's S21 FE, NK bills) and his word of 20:46 — rebuild the phone scanner on Adobe Scan's flow; the mock-up on Fable (session 821) after c2f (820). Today's widget: `#vid{max-height:55vh}` inside the page; the Smart scanner (`scan.cv`, OpenCV) ON; one capture per page, a small list; `scanner_widget.js` b936f0f3 shared by seven surfaces. Papers: `03_WORKING_PAPERS\S806\S806_SCANNER_PHONE_NOTE.md`.


---

## §67 · The app's reading step written once (S1729 — S820, 30-Dec-2026); the scanner v3 as FINAL

**`asset_register.py` (421aaeac; 7,526 lines).** The same method as §66. `_s550_claude`: the first body → `_s550_claude_before_s750`, S750's → `_before_s754`, S754's → `_before_s841`, S841's → `_before_s973`, S973's → `_before_s1106`, S1106's → `_before_s1109`; S1109's keeps the name. `_bg_extract`: the first body → `_bg_extract_before_s618`; **S618's layer keeps the name `_bg_extract`** — `procroom.init` (mounted at line ~5450, between S618 and S754) wraps `ar._bg_extract` at import (S1406: her slip goes home after a reading) and S754's `_bg_extract_before_s754 = _bg_extract` then captures procroom's wrapper; so the chain is S1109 → S1106 → S973 → S841 → S754 → procroom → S618 → the first, and the proof shows `_s1406_bg` True with `_bg_extract_before_s754.__module__ == "procroom"`. S754's → `_before_s841`, S841's → `_before_s973`, S973's → `_before_s1106`, S1106's → `_before_s1109`. `_dup_by_triple`: the first body (never called — S1091's replaced it before any caller ran) removed; S1091's → `_s1101_triple_before`. `_dup_after_ocr`: first → `_s1091_dup_after_ocr_before`, S1091's → `_s1101_dup_after_ocr_before`. `_mark_maybe` → `_s1101_mark_maybe_before`; `_pass_s441` → `_s1101_pass_before`; `_create_intake_bill` → `_create_intake_bill_before_s973`; `_s601_asked` → `_s601_asked_before_s731` (S1571's guarded layer inside its try block left); `_s973_heal` → `_s973_heal_before_s1052`, and the start heal at S973's end calls it by that name. Left as they were: the guarded menu layers of S1562 / S1564 (`_s559_items` inside try blocks), S1571's `_s601_asked` / `_s737_where_fn`, the `ASSET_BILL_SCHEMA` and `_SSO_SECRET` guards. `FOLDED = "S1729"`.

**F-2011 closed.** `S1729_PLACEHOLDER`, `s1729_placeholder_name` (a name with no letter or digit, or one that reads unreadable / illegible / not legible / unclear / unknown / cannot read / not clear with or without item / line / text / name / product / description round it, or na / nil / none / null / blank), `s1729_drop_name` = number-only or placeholder; `_s1109_filter`'s default test and `_s1109_after`'s row test use it. The reader's guard before save and the sweep after the fill both drop such lines; the audit row `s1109_number_line` carries them as before.

**The proof's shape (for the next fold anywhere).** `eq_s1729.py` loads each file in its own process on one made-up root path with `PYTHONHASHSEED=0`, fingerprints every module attribute (functions by code object less names and line numbers; Flask proxies by kind; patterns by text) and compares; `walk_s1729_app.py` makes threads and timers synchronous, fixes `secrets.token_hex`, replaces the network with a made-up reader, draws its scans with zlib + struct (no PIL — F-2544) and masks the admin page's token and the thumbnails.

**The scanner v3 (D1766; his FINAL 09:03 on mock-up v5.1).** The specification is the mock-up (`https://claude.ai/artifact/3pcMqhZqdyGWAhA677Qa6z`, version 1798601542-a9d4); the build plan `S820_SCANNER_V3_PLAN.md`; the numbers `S820_SCANNER_ANALYSIS.md` (485 scans: pharmacy 394 — 7 in 10 clean, mostly landscape half-sheets; clinic 56 — half saved as the whole photo; lab_purchase 28 — a quarter; the cause: the finder needs desk round the sheet and an A4 held close runs off the frame). The flow: the intake's card (month line, then "Yeh kaagaz kiska hai?": Clinic / **Sanjeevni** / NK Pathology / Other document / Personal expense → Dr MK / Dr Bhawna) — a lane tap opens a full-screen camera; the outline live (yellow moving, **red + "Thoda peeche — poora kaagaz dikhao" when a corner is off the frame, no capture**, green steady); auto-capture after 1.2 s steady (the shutter always); pages into a counted stack; **Save from the camera** = today's Save and stamp, the stamp card over the camera; the review (tap the stack): Kinare / Ghumao / Phir se / Pehle / Hatao, + Camera se / Gallery se; **Challan hai? / Summary hai? chips** on the camera and above Save (Summary on Sanjeevni only; one cancels the other; reset after Save — today's `_challanSet` / `_summarySet`); **Gallery** tile bottom-left while the stack is empty; **File** icon top-right → the phone's picker → the stamp (today's PDF button). No page size ever chosen: the lane's `expectAspect` (1:1.41, A4 and half-A4 alike) stays the second opinion only. Built as NEW `/root/assetapp/scanner_full.js` beside `scanner_widget.js` b936f0f3 (untouched; its seven surfaces run as today), the intake under switch `scan.v3` (+ `scan.v3_auto`, `scan.v3_old_link`) installed OFF; the OpenCV helpers, the blur stop and the S441 upload queue copied byte-equal; proof by a jsdom camera-stub walk and the intake walk; 10 real S21 FE photos before staff use; roll-out his login → reception → a week with "Purana scanner".


---

## §68 · S826 — the new phone scanner, the expense doors, the OT store's new screens (30-Dec-2026 → 1-Jan-2027)

**The scanner.** `scanner_full.js` 2c63b66a (served at `/scanapp/scan/full.js`) beside `scanner_widget.js` b936f0f3, which its seven surfaces still use unchanged. The intake chooses by switch: `scan.v3_me` (his login), `scan.v3_shavez`, `scan.v3` (everyone), `scan.v3_sanj` (Sanjeevni's lane; OFF by his word), `scan.v3_auto`, `scan.v3_old_link`. Shavez is known by the portal's sign-in name (`_is_shavez_s1749`): the scan app itself sees him as the shared `manager` row. A hidden corner under a stapled fold is worked out from the other sides (S1738). `/intake?new=1` opens the new page for a login that has it.

**The expense doors** (`expense_doors.py`, read-only, paise): `/scanapp/procroom/api/fy`, `/scanapp/papers/api/lanes?ym=`, `/scanapp/stationery/api/month?ym=` → lanes / apart / rows / waiting. Read by the parent's `expense_feed.py` and NK's `lab_expense.py`; a field renamed there breaks them — tell both first.

**The OT store's new screens** (`ot_flow.py`, mounted last). Laid over the old endpoints: `ots_home`, `ots_find`, `ots_use`, `ots_in`, `s1581_dth`, `ots_kits`, `ots_kit`, `ots_admin` serve the new page on GET to the owner always and to the team while `ots.flow` is ON; every POST and `?old=1` is the old page; `?all=1` his full page (`&q=<name>` opens a line, `&show=changes` the last 40). New: `/ot/store/place?p=main|rack|sbox|box&c=<cell>`, `/ot/store/thing/<id>`, `/ot/store/thing/new?name=&at=`; doors `thing/save`, `place/ok`, `used/save`, `came/save` (POST). Writes go through `ot_count.save_one`, `ot_store.save_in / save_out / give_kit`, `ot_cases.new_case / save_borrow`. Its own tables: `otf_shelf` (a shelf said to be all correct, who and when; the tick lasts the count period) and `otf_once` (a Save arriving twice is written once). 'All correct' writes counted_at and no change row. A use of a line never counted is logged with the count left unknown. A receipt keeps two expiries apart in `ots_lot`. A case saved here: the patient's name, no clinic ID, ctype '—'. Implants are not counted there.
