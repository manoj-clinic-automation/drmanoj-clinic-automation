# D11 — THE SCAN APP DEEP REVIEW: what can break silently in the papers, stock and machines lanes

*The parent · S791 · Fable 5.1 · 26-Dec-2026, 14:5x–15:2x IST · read-only; nothing built, nothing run on the box. Under D1659. Evidence: the 26-Dec 01:35 code bundle (`/root/assetapp/*`, `/root/shared/*`, `/root/state_backup/assetapp_backup.py`, `crontab.txt`), the Scan App's own technical review (`S724_TECHNICAL_REVIEW.md`, 20-Dec) and stationery review (`S780_STATIONERY_REVIEW.md`, today), its three watch-lists to the doctor (`scanapp_S768/S778_to_parent_doctor`, `scanapp_S786_to_parent_f2464`), and eleven of the live app's pages and doors opened from his login at 14:5x (whoami manoj). The Scan App's own builds of today (S1656, S1662 and the stationery kits) were read as placed, not re-reviewed.*

## 0 · The answer in five lines

1. **The Scan App is the best-watched of the four by its own hand**: the paper reader's stop is told to him within five minutes (`reader_watch`, since F-1404), its backup is verified three ways every night (integrity check, every member read back, Drive's own md5), every page answered 200 from his login today, its six cron lines carry the pulse mark, and its own reviews of 20-Dec and today list its open faults by name. **No S1, nothing broken today.**
2. **What is outside the card is, again, a watcher that talks to him directly** — `reader_watch` pushes to his phone and writes no finding; a push that fails, or a day he does not look, leaves no trace. It becomes the doctor's `scan-reader` check (§3 A).
3. **The Renewals page's mail-finder cries wolf**: it lists **20 mails "to look at"**, the first of them Medscape newsletters picked up with *"words found: none"* — a mail with no matching word should not reach his list at all. His eye on that card is being spent on nothing (§3 B).
4. **Three small silences in the data, each a cheap read-only check**: a numbered stationery line waiting for its numbers more than 3 days; the Booking slip's count falling back silently when NK's `lab.db` cannot be read; the NK receipt book's start setting vanishing (the button would then offer a used book) — all three named by the Scan App itself (§3 C).
5. **The backup is verified but never drilled**: finance, the code bundle and the state bundle are pulled back from Drive every Sunday and opened; the asset archive (assets.db + the uploaded photos, ~365 MB) is not. One more Sunday line, the parent's (§3 D).

**Confidence:** high — every statement above is a live reading or the Scan App's own written finding; nothing here rests on inference about code not read.

## 1 · The map — the running parts

| part | what | how often | watched by |
|---|---|---|---|
| **asset app** `/root/assetapp/asset_register.py` + 40 modules (`assetapp.service`, gunicorn :8030, `/scanapp/*`) | the sorting desk (papers in → lanes), clinic papers, supplier statements, stationery, procedure room, R&M, vehicles, machines/AMC, batteries, renewals, licences, OT store/drums/cases, staff jobs, switches, the admin | per tap | `sites`/`services` (up), `errors` (refused/failed pages), `crawl` (addresses), `logins` (from 27-Dec) |
| **scanner_widget.js** (one file, seven surfaces) | the staff's scan button: camera → upload → the reader | per scan | nothing executes it: `crawl` and `logins` fetch pages, they do not run the script |
| **the reader** `claude_reader.py` (+ `claude_free_pass.py`, `claude_reread.py`; `/root/shared/scan_checks_s441.py`, `scan_quality.py`, `sarvam_ocr.py`) | reads each scanned paper (the Claude road; the Sarvam OCR worker "arrives in v1.2.1" — today OFF by his switch: "when OFF, only Claude reads") | per paper; `otherdoc_read.py tick` */10 for other documents | **`reader_watch.py tick` */5 → his phone (push, else ntfy)** when `state()` is `stopped:<why>` or `no key`; nothing on the card |
| **renewals / licences** `renewals_one.py` (02:45 state; `--wa` :23 9–20), `licence_wa.py` (:28 9–20) | due dates, his and Shavez's WhatsApp nudges; the mail-finder (Gmail read) proposing renewal mails | daily / hourly | `jobs` (ran / exit); the console's `due_door` lines (`/scanapp/api/due`, token-gated; the Needs-you lines on his console) |
| **the console doors** | `/scanapp/stationery/api/console`, `/scanapp/procroom/api/console`, `/scanapp/rm/api/tile`, `/scanapp/staff-jobs/api/tile`, `/scanapp/ot/store/api/counts`, `/finance/slips/film/order/api/console` | per console build | his console draws them; a door that dies shows as a missing line, not a finding |
| **backup** `/root/state_backup/assetapp_backup.py` 02:30 | assets.db (SQLite backup call + integrity check) + uploads → `.tar.gz` read back member by member → Drive slot, Drive md5 = local md5; a small `assets_nightly.db.gz` slot too (K4) | nightly | leg *asset app archive* (age); `jobs`; **no Sunday drill** (finance, code and state have one) |
| **switches** | `/root/finance/_off/ALL_OFF` (the `--wa`, `licence_wa`, `otherdoc_read`, `xray_order` lines), the Switches card (`switches.py`: rm.quick_on, stationery.give_books, ots.*, reader_watch.on …), the reader's own switch on the admin page | — | the Switches card shows them; a switch left OFF by mistake is nobody's finding (by design: his tap) |

## 2 · Step 0 — what was measured (from his login, 14:5x; all 200)

| what | read | value |
|---|---|---|
| `/scanapp/healthz` | — | ok |
| the stationery console door | `/scanapp/stationery/api/console` | 1 flag: stock nil — Cheque book folder |
| the procedure room door | `/scanapp/procroom/api/console` | 1 flag: stock nil — Betadine lotion, Betadine scrub, Savlon (carried in START_HERE 788) |
| R&M tile | `/scanapp/rm/api/tile` | upkeep due 09-Jan · Scooty; unpaid 0 |
| staff jobs tile | `/scanapp/staff-jobs/api/tile` | all done, 0 |
| OT store counts | `/scanapp/ot/store/api/counts` | answers; items with have 0 and no expiry (not yet counted) |
| the film order door | `/finance/slips/film/order/api/console` | [] (nothing waiting) |
| the admin page | `/scanapp/admin` | Sarvam reader OFF (his tap; Claude reads); Document text (OCR): pending 2, skipped 28 — "the Sarvam worker arrives in v1.2.1" |
| Renewals | `/scanapp/renewals` | "Due soon" card; **Found in your mail: 20 to look at** — the first rows Medscape newsletters, "why it was picked up: words found: none" |
| Licences | `/scanapp/licences` | 1 due inside 30 days; **5 without the current paper** (Papers to upload: fire extinguisher refill till 01-04-2027, …) |
| home bar | every page | Sorting desk 0 · Bills awaited 9 |
| the Doctor card, project scan | `…/api/doctor?project=scan` 12:58 | S1 0 · S2 0 · S3 3 (the three install read-backs, F-2464 — accept by rule) |
| the backup | `assetapp_backup.py` read; leg *asset app archive* | verified three ways; Drive copy 21 h old at 03:25 (normal); no restore drill in the crontab |
| the Scan App's speed (its own review, 20-Dec) | S724 §5 | 107 addresses, median ~100 ms; nothing over 0.4 s |

## 3 · What can break silently — the findings

**A · The reader's stop is told outside the card.** `reader_watch` is right and fast (a push within 5 minutes, once per stop); but it is a second road to his phone beside the doctor's, writes no finding, and the morning line never says "the reader stopped for 21 hours last week". **Check `scan-reader`** (the parent's `doctor_core.py`, read-only): `claude_reader.state()` through the app's own table or `reader_watch show` — `stopped:*` or `no key` → **S2** (his phone already rung by reader_watch; the card and the morning line now too); `off` by his tap → nothing; documents `pending` older than a day (`otherdoc_read`) → S3; `reader_watch`'s own state file older than 15 min while the switch is on → S3 (the watcher itself asleep). `reader_watch` keeps pushing — in addition, as the ladder says.

**B · The Renewals mail-finder lists mails with no matching word.** Twenty mails "to look at", the first ones Medscape newsletters whose own note reads *words found: none*. Either the picker falls through to "show everything from a known sender" or its word list is empty for that sender; either way his card asks him to judge mails the system itself says match nothing. **The Scan App's own small fix** (`renewals_one.py`'s mail pass): a mail with zero matched words is not offered; the sender list reviewed. Until then a check is pointless (it would only count the noise). S3, his time.

**C · The Scan App's own three watch items** (its messages of 25/26-Dec, taken as written):
(1) **a numbered stationery line with no number range** more than 3 days after its paper was sorted (`stationery_line` of a numbered item, day ≥ `stationery.numfor_since`, no `stk_numfor` row) → S3 "Numbers to enter";
(2) **the Booking slip's silent fallback**: when NK's `lab.db` cannot be read, the row shows "books that last came" without saying so — compare `stk_numbers.booking_state()` is None while the page shows a count → S3;
(3) **the NK receipt book's start setting** `stationery.give_from.<item id>` (= '10301 <day>') missing from settings → **S2** (the give button would offer the oldest printed book, 9201, already used); and two live `stk_book_issue` rows with the same `from_no` and `voided_at=''` → S2 (a book given twice; the door refuses it by 409, so this is the belt to its braces).
All four are one read-only pass on `/root/assetapp/assets.db` (mode=ro) + NK's `lab.db` (mode=ro) in the parent's `doctor_core.py`: **check `scan-stationery`**.

**D · The asset archive is verified, never drilled.** `assetapp_backup.py` proves the night's archive on the box and on Drive (md5); nothing ever pulls it back and opens it, as `verify_restore_code.py` / `verify_restore_state.py` do on Sundays for the other two bundles. The photos of every scanned paper live there. **One Sunday line, the parent's** (`/root/state_backup/verify_restore_assets.py`, 02:40: the newest Drive slot pulled to `/tmp`, the tar read, `assets.db` opened with `PRAGMA integrity_check`, one count compared with the box's; its log line read by the doctor's `jobs` as every other drill) → **check `jobs`** (no new check).

**E · The scanner widget is executed by nobody.** `scanner_widget.js` is one file on seven surfaces; `crawl` and `logins` fetch pages but run no script, so a JavaScript error in it (a typo in a fold, a browser API change) would show only as "staff cannot scan" — the S559 double-stamp found by staff is the precedent. **Cheap first step (the parent's `doctor_core.py`, check `scan-widget`, S3):** the file answers 200 with its version string, each of the seven surfaces still carries its `<script src=…scanner_widget.js…>` tag, and the file parses (`node --check` on the box, as S1660's walk does). A real execution walk (jsdom, a camera stub) is the Scan App's own, with the next widget change.

**F · Designed noise already on the card.** The three S3 "a visit to an address that only saves" rows are the Scan App's install read-backs (F-2464): **accept by rule** — a GET to a save-only door within 2 minutes of an install line of the same kit = the install's read-back; the Scan App's installs now prove doors with OPTIONS (its word). In the parent's rules, with DOCTOR_PHARMACY_1 (D10 §5 K) — one kit for both.

**G · What the Scan App's own reviews already carry (not repeated here):** F-2106 (a/b), F-1956, F-2011, the 409-px intake page on a 390-px phone, a machine's AMC with no phone message — in its backlog with dates; the stationery lane's nine faults of this morning (F-2446 … F-2453) closed by its three kits today, read live on the stationery page; F-2439 closed. Nothing of these is the doctor's to build.

## 4 · The checks, in the protocol's shape

| check | reads | S2 | S3 | owner |
|---|---|---|---|---|
| `scan-reader` | the reader's state (its own table / `reader_watch show`), `otherdoc_read`'s pending, `reader_watch`'s state file | stopped / no key | pending > 1 day; the watcher asleep > 15 min | parent |
| `scan-stationery` | `assets.db` (mode=ro) `stationery_line`, `stk_numfor`, `settings`, `stk_book_issue`; NK's `lab.db` (mode=ro) through `stk_numbers.booking_state` | `give_from` setting gone; a book given twice | numbers to enter > 3 d; the Booking slip's silent fallback | parent (reads the Scan App's tables; no Scan App file touched) |
| `scan-widget` | `scanner_widget.js` (200, version, `node --check`), the seven pages' script tags | — | the file refused / a surface without the tag / a parse error | parent |
| `jobs` (existing) | + the Sunday asset drill's mark | a failed drill (as the other drills) | — | parent |

No new S1; no page or staff flow changes; every row writes through `doctor_core.reconcile()` with `project='scan'`.

## 5 · THE FIX LIST — in order

1. **Kit PARENT `DOCTOR_PHARMACY_1`** (D10 §5, Opus) **gains the Scan App rows**: `scan-reader`, `scan-stationery`, `scan-widget`; the F-2464 accept-by-rule. One kit, one install, `doctor_core.py` read whole first (it is at the drift line). **check: scan-reader, scan-stationery, scan-widget.**
2. **Kit PARENT `ASSET_RESTORE_DRILL`** (Opus, small): `verify_restore_assets.py` + one Sunday crontab line with the pulse mark; proven by its first Sunday (28-Dec 02:40) on the card.
3. **The Scan App's own: the mail-finder's zero-word mails** (B) — one rule in `renewals_one.py`'s mail pass; told on the board.
4. **Later, the Scan App's own:** a real widget walk (jsdom + a camera stub) with its next change of `scanner_widget.js`.

Order and clubbing: 1 (with D10's checks — one Opus session builds both), then 2 the same session if time; 3 and 4 are the Scan App chat's backlog.

## 6 · What this review did NOT do

Nothing run on the box; `assets.db` not opened (no copy of it reaches the device VM yet — the K4 slot exists on Drive but manojz's step A does not fetch it, as S616 noted; a line for that is still the parent's, low); the widget's script not executed; the Scan App's today's kits (S1656 stationery fold, S1662 R&M fold, the stationery kits) read as placed and live, not re-walked. The Scan App's own technical review (S724) stands as the code-quality paper; this one is the doctor's.

*D11_SCANAPP_REVIEW · the parent · S791 · 26-Dec-2026. Three small checks and one drill; the Scan App watches itself well, and only the reader's stop lives outside the card. The next paper is D12, the parent's own review.*
