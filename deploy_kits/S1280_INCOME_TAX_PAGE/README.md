# S1280_INCOME_TAX_PAGE — his income tax page (the parent, S693, 13-Dec-2026)

His FINAL mock-up (https://claude.ai/artifact/1s71bDmJMPRyckgMd2v4SV, "looks okay" 20:31 IST 13-Dec) and his rulings of 13-Dec (memory `areas/income-tax.md`).

**What he sees — https://followup.dr-manoj.in/finance/packs/tax** (the new tile **🧾 Income tax**, last in his *Accounts & month-end* folder; his login alone — every other login 403)
- The header: the tax year, the next due date chip (red inside 7 days or when something is overdue), **Pay on the Income Tax site ↗** (https://www.incometax.gov.in/iec/foportal/ — e-Pay Tax; the Income-tax Act 2025 applies to Tax Year 2026-27; the four dates and shares verified on the department's pages, s.408: 15-Jun 15 % · 15-Sep 45 % · 15-Dec 75 % · 15-Mar 100 %; presumptive income — his own, old 44ADA, now s.58(2) — may be paid in one by 15-Mar, said on his card).
- *How it flows* — the five steps as on the mock-up.
- *Accountants — updated accounts to you*: one chip a month from April; **Mark <month> received** / undo. Months whose nudge date was before the page began read *before this page* (grey, never nudged).
- A card each for **Dr Manoj Agarwal · Manoj Kumar Agarwal HUF · Dr Bhawna Agarwal**: this instalment (the first unpaid one that is due, or the overdue one), its amount (the CA's figure, or *awaiting CA* — never guessed), the status line, **Pay ↗ · CA's figure received · Mark paid**, and the strip of the four dates. *CA's figure*: an amount typed once (changeable, clearable). *Mark paid*: account (Yes Bank savings default, ICICI savings in the list), date (today by default), amount (the CA's figure pre-filled), challan optional (kept as an *Advance tax paid* file). *Undo paid* exists. No yes/no pop-up anywhere (two taps instead, as on his other pages).
- *Who is nudged, and when it stops* — his cadence in words, with each line's last nudge; the three contacts (Accountant 1 — Hemant's number from the packs page until he types one here; Accountant 2; the CA) — a name and a number typed once, answered as the last 4 only.
- *Tax files — per person, year by year*: this year and last, six kinds (Computation · ITR filed + ack · 26AS / AIS · Advance tax paid · Self-assessment · Notices / audit); tap a cell to see and open its files or add one (PDF, photo, Excel, JSON, zip, Word; 12 MB); any other year through *Another year*.

**The nudges (the 10:00 run, `# S1280_TAX_DAILY`; nothing is sent twice on one day)**
- Accountants: every month from the 10th of the next month until he marks that month received; in a due month (Jun/Sep/Dec/Mar) from the 1st — *update last month's entries by the 5th and present the accounts to the CA*. One WhatsApp a day to each accountant naming every pending month.
- The CA: in a due month on the 7th, the 9th, then daily from the 10th, while any card still awaits his figure; for an overdue instalment daily up to 21 days past the date, then only the owner is reminded. Stops when the figure is typed or the tax is marked paid.
- Him: once a CA figure is in and unpaid (or an instalment is overdue) — one ntfy a day (the GST reminder's channel) until marked paid; red on the page after the due date. The console's *Due soon* sixth source comes in its own kit.
- WhatsApp goes ONLY through the reception phone's S1261 door (`reception_phone_queue.queue`, kind `tax`, caller `income_tax`; board line `planned_S693_tax`) — never `supplier_msg` directly. No number is set → the line says so and nothing is sent.

**Files**
- `/root/finance/income_tax.py` — NEW (the whole page, its doors, the daily run; its own `tax_*` tables, made on the first request).
- `/root/finance/finance_app.py` 15f6b32b → TO: one guarded mount block before `__main__` (a fault in the module is printed; every other page keeps serving). Not shipped in `to/`: built on the box from the live bytes by `make_s1280.py` and pinned in `TO_PINS.md5` as `built/finance/finance_app.py` (the repository's number gate objects to arithmetic in the file's own selftest).
- `/root/portal/portal.py` a423c409 (S1273's TO) → TO: one block before `__main__` (the tile; granted by name to manoj, also in the fallback dict; his folder's line). `/root/portal/tile_grants.json` v56 cd58f026 → v57.
- Data (`data_s1280.py --apply`, reversible with `--undo`): the `tax_*` tables; `supplier_msg.local_kinds` + `tax`, `supplier_msg.local_callers` + `income_tax` (appended, nothing removed); `tax.since` = the install day. The folder `/root/wa/casepack/tax_files` (inside the tree the nightly encrypted state backup carries).
- `clinic-finance` and `clinic-portal` restarted (seconds). One cron line.

**One server line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1280_INCOME_TAX_PAGE/install_S1280_INCOME_TAX_PAGE.sh
```
**Undo:** the same script with `--undo` (the three files back, income_tax.py set aside, the cron line out, the door's lists as before; his tax data stays).

**Proof (the device VM, the 13-Dec bundle + the newest TO bytes):** `walk_s1280.py` 24/24 twice (the page, the gate, the CA figure, mark paid with a challan, the months, the contacts, the files, the daily run on 13-Dec / 10-Jan / 3-Mar / 7-Mar / 8-Mar / 9-Mar / 11-Mar / 30-Mar / 10-Apr through the REAL S1261 door — refused before the data step, queued after it, never twice a day; last year's unpaid 15-Mar carried into April; the months still owed carried into May); its control on today's files 0/24. `walk_s1280_portal.py` 10/10 on the real portal (nine made-up logins; every other home byte-for-byte as today; a lost grants file); its control on the live code 5/10. Rehearsed on a made-up root (dry · install · again · undo · install · undo · red at [6/7] · red at [4/7] · drift · a corrupt kit folder). Cold review by a sub-agent (NOT SAFE on the first pass — last year's unpaid 15-Mar vanished on 1-Apr; that and nine SHOULDs applied, then walked again; see the close report).

S1280_INCOME_TAX_PAGE · the parent S693 · 13-Dec-2026
