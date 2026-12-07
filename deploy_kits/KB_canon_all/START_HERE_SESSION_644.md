# START HERE — SESSION 644 — written at the S643 close (the Sanjeevni chat), 07-Dec-2026 08:1x IST

**Project: Sanjeevni — Pharmacy & Marg. Session 644 is RESERVED for this chat — OPUS: the 08-Dec proofs (or, if opened on 07-Dec after 17:00, Monday's order day live first), then SJ-6. Row 8 of `S617_BUILD_SEQUENCE.md` is DONE: S643 moved the last two pages (S1158 the Expiry watch's Out of stock · S1159 Darpan's print sheet); `book.pages` = 'wa,darpan,reception,owner,hub,item,sysorder,expiry,print'. Next rows 9 → 10 → 14 → 15. Each kit by his publish + one server line, backup + undo, proven on a copy and side by side with the live version (plan v2 rules 0.1 – 0.9; compares under `PYTHONHASHSEED=0`).** Counters at this close: `D1304 · F-2048 · A-D246 · kit S1160 · session 645`. The session number is the chat's FIRST act (one read of `_numbers`; every later write pinned). **Probe a counter with `>`, never `!=` / `==` (F-2046); reserve = the `session_next` you read, then move it by one (F-2047).** A kit number is taken on the board BEFORE its folder is named.

0. **The open:** `OPEN_ROUTINE_v1` — the folders; the day page (`python D:\Downloads\_kbtools\day_open.py --read`; re-run if not today's or after a publish); a RED gate row re-read before believed (F-1940). **Never `git` in the device shell, not even `git log` — read `.git` as files (F-2047).** The cold kit is next due 14-Dec.
1. **The 08-Dec copy (`D:\Downloads\_kbtools\vps_code\`, after 01:35 08-Dec):** CONFIRM stock_watch f6da2cf1 · purchase_statement d83e6cbd · item_ledger 1877ec5b · order_rules 1371589b · expiry_watch 87fe4b70 · order_sheet_pdf bc50e1d8; `book.pages` in the database copy; the 00:20 `doctor_run` — S1157's three "the order list counts … / does not count it" ORDER_AGREE lines gone; the 07-Dec 23:57 Expiry run — every `stock_expiry_line` of section 'oos' carries `info.book` = 1; F-1991: the `order_day_watch` row for 07-Dec.
2. **Monday 07-Dec's order day:** opened the same evening → his built-in browser, read only (`whoami` first):
```
https://followup.dr-manoj.in/finance/porders/flow
```
```
https://followup.dr-manoj.in/finance/porders/s454/order
```
```
https://followup.dr-manoj.in/finance/darpan/kal/api/order
```
```
https://followup.dr-manoj.in/finance/porders/s454/sheet.pdf
```
— the three screens agree; the sheet's NAYA lines are the Marg list's, its PURANA lines the book's open lines before today (read the PDF's text by fetch, digits masked). Opened later → read the day's record in the copy. Space fetches ~3 s apart.
3. **SJ-6 (K4b-2):** the duties + his console on the book — PLANNED lines on the parent's `DUTY_MAP` / `aaj_seed` first (F-1024 REWRITE fit); read each reader whole first; a mock-up only if a screen he sees changes. SJ-7 (K4c) is for a fresh session.
4. **Data:** the newest `finance_nightly.db.gz` + `code_nightly.tar.gz` in the device VM only (`$HOME`, never the cloud; D656); a spine from `D:\Downloads\margsync\MargArchive` (`spine_evidence.py` until "read 0", then `spine_build.py`); flask by `pip install --user --break-system-packages flask`. The device shell stops at 180 s — walk in chunks (`W_ONLY=`); every walk removes its own temp folder; a walk of a sheet / page that reads the book sets the book's run time fresh in its copy.
5. **Out:** the kit(s) in `deploy_kits\`; the board lines (TAKE, kit, PLACED, INSTALLED — short, key-only merges); the brief; EOS on his word.

**State left by S643:** `book.pages` = 'wa,darpan,reception,owner,hub,item,sysorder,expiry,print'; the system order still held (D1240); F-2032 open; VM scratch `$HOME/s643` removed at the close.

**Close:** `CLOSE_ROUTINE_v1` — copy `03_WORKING_PAPERS\S643\close_parts\mk_close_s643.py` and change what changed; `close_build.py` with `TZ=Asia/Kolkata`; `--place` (finish by `finish_place_s643.py`'s way on F-1940 flakes); one board batch; project knowledge by file; the publish named once.
