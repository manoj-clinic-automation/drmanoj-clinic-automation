# START HERE — SESSION 675 — the Scan App chat (RESERVED at the S674 close, 11-Dec-2026, 21:0x IST)

*Written by the Scan App chat's S674 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **675 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key, ifVersion = the version read).
2. Before ANY counter take: read the counter first (F-2043).
3. Connections · the day page (the 11-Dec nightly on manojz did not run — see whether 12-Dec's did) · the canon gate (re-read each FAILED line: F-1940) · the last publish landed.
4. **Pins:** `/root/assetapp/scanapp_home.py` **f88c1fec** and NEW `/root/assetapp/supplier_statement.py` **a65baa9a** — DECLARED-PENDING to the 12-Dec bundle: confirm both (with S673's `stationery.py` 460d3792, `scanapp_home` chain, `rm.py` 0c130ac0).
5. Messages and tracker (tracker `kecc41peboxa0bevroxl` is DONE for S1218; the fixes below are its follow-up).

## 1 · The work — his word 20:53: "build in a fresh session" (agreed 20:48 – 20:52, D1363)

**One kit (S1219), no mock-up needed (the rule is his words; the screens are S1218's with these changes):**

1. **The accounts (F-2109):** the statement's payment is the PAPER's single payment — written through `sorting_desk.record_payment` (S560 `paper_payment`, proof the statement paper, allocation to it). The paper B-0432 filed ONCE on the desk under whoever paid (Dr MK → `pe`, who mk), as a bill-type paper (the statement stands for its 8 bills) — never a challan, never on Bills awaited; its page and All papers show Paid 04-12-2026 · cheque …0799 · MKA YES SAVINGS. The statement's closing line follows the payment ('Paid 04-12-2026 — nothing due'). Data step: the S1218 payment (stmt_pay #1) carried into paper_payment once; stmt_pay kept as a pointer (A-D275). The monthly pack is the PARENT's: tell it — read the paper's payment (who paid, from which account) only; no split (D1363).
2. **Internal, his only (D1363):** each line's place = the machine's place (Clinic / NK Pathology / Sanjeevni / Home); Replaced = R&M of that machine (shown on its R&M history and the place's R&M total — read rm.py: an R&M entry per replaced part, or a read-only line in the machine's R&M section; decide after reading, rm.py has drift 3); Added = new equipment of that place. Show the four totals on the statement (Clinic R&M 3,050 · NK R&M 2,650 · NK new 4,200 · Sanjeevni new 450 for B-0432).
3. **F-2111:** '+ another machine' asks the place (Clinic / NK Pathology / Sanjeevni / Home) — never defaulted. Data step: LAB UPS SMALL 2026 → NK Pathology; the Medical PC → Sanjeevni (an entity row 'Sanjeevni Medicos' if none; read entities first).
4. **F-2110:** never make a battery place where `batteries.auto_places` makes one (the machine's name says UPS / inverter); the data step retires S1218's extra place 'LAB UPS SMALL 2026 UPS' (active=0, kept).
5. **The BL Computers ledger** (his 20:32): /statements/supplier/<vendor> — every paper of the supplier (bills, challans, statements), each payment (paper_payment), the balance; linked from the statement, Supplier statements, the Computers page; the vendor page (asset_register's) gets a link by re-binding at load, not by an edit.

Read whole before editing anything in it: `sorting_desk.py` (over its drift line). The walk: the S1218 walk + new checks for each item; the desk's own walks (S838 / S560 / S1106 ones in deploy_kits) on the new files.

## 2 · Then

- K3 — Sukhveer's screens (mock-up XA5FWDLgtbYxWQ7YHMdMJK FINAL; endpoint `s1217_jobs` placed in scanapp_home.GROUPS).
- PC details (his 18:49): a read-only job through each PC's agent (reception = the parent's, medical = Sanjeevni's, lab = NK's — PLANNED line + the owner chat told); an About screenshot for the DTH laptop, the chamber laptop, manojz; printers from their stickers.
- Warranties: 1 of 9 set on B-0432 — his, when convenient.

## 3 · What S674 left (live)

- **S1218** (20:05): `/scanapp/computers` · `/scanapp/statements` · `/scanapp/statements/1` (B-0432, 9 of 9 allotted, paid 04-12-2026 by cheque …0799 MKA YES SAVINGS, Dr MK) · the 7th home tile · Go to 3 / 4 · the paper's line. Shavez off (`s1218.on`).
- Machines: Medical PC (58), Lab PC (NK) (59), the five laptops incl. manojz (28) and his X RAY LAPTOP (68), five printers, his LAB UPS SMALL 2026 (69).
- Working papers: `03_WORKING_PAPERS\S674\S674_BLCOMP_MOCKUP_v1.md` (the findings and his words), `_EVIDENCE\S674\S1218_EVIDENCE.md`.

## 4 · Carried

F-2109 · F-2110 · F-2111 (this kit) · F-2106 · F-1956 · F-2011 · the lab's numbered items wait for NK's reader · 'Send from the reception phone' waits for Sanjeevni's door.

## 5 · Never (this work)

- keep a second copy of a fact the app already holds (a payment, a battery place, a machine's place) — A-D275;
- show the accountants anything but the paper and its payment (D1363);
- touch the monthly pack (the parent's) — tell it; touch Shavez's month list (the parent's) without a PLANNED line;
- ask him a technical question; type a date the statement or bill already gives.
