# S658 — NK Pathology: what goes into the lab database, from where, and what keeps it fed

*NK Pathology chat, session 658 (Fable 5.1), 08-Dec-2026 ~15:30 IST. Analysis only — no live file changed, no kit built. Follows `S365_NK_LAB_DATA_PLAN_v2.md` (the plan) and the S657 decision A-D258 (one server database, Excel only as a download). No patient name, number or ID appears in this paper; every patient-bearing file is loaded on the server through Drive (F-2070), never through the cloud workspace.*

> **Superseded in part by `S658_NK_BUILD_PLAN_FINAL.md` v1.1 (owner's rulings 15:19–15:21):** table 7 (typed DTH statements) is NOT loaded — only December's sheet is read once as the pilot comparison; receipt numbers before 01-Nov-2026 are never back-filled or asked; admissions are derived from Labmate first and enriched from the discharge Excel; the website's individual-test list comes down and is not a side column; Screen 4 = ₹2,950; DTH pays the walk-in card. §4 and §7 stand as the record of what was found.

## 0 · The answer in five lines

1. **The database is `/root/labdata/lab.db`** (SQLite, NK's own). It holds twelve tables (§1). Four are *seeded once* from files that already exist; five are *fed continuously* by feeds that already run or are one kit away; three are *born empty* on the server (corrections, UHID answers, stamp numbers).
2. **The only data that is not yet on the server is 2024–2025 Labmate** (old `.mdb` files on the lab PC, F-2073) and the **new discharge workbook v2** (on his PC; one drag to Drive). Everything else — Labmate 2023 + 2026, the typed DTH statements, UPI, bank NEFTs, the rate lists, the TAT sheet, the package masters, the website — is reachable now.
3. **Rates:** Labmate's own test master stays the billing rate of record (plan A2). The "hundreds of Labmate tests not relevant to us" are handled by an **active flag** — a test is *active* if it was billed at least once in the last 24 months of Labmate data; dormant tests are kept but never shown. The count comes from the server at build.
4. **TAT:** the sheet he meant is **`OUTSOURCE LIST.xlsx`** in the SHAVEZ Drive folder — 11 in-house report times on sheet 1 and 31 outsourced tests (SRL code, sample, reporting time, MRP) on sheet 2. Labmate's `report days` field is the base for every other test. The website's "24 hours" on every item is a placeholder, not a source.
5. **Packages and the website disagree with the May-2026 master in 15 places** (§4). Nothing is chosen here; the list goes to him and Dr Bhawna once.

## 1 · The tables, their seed and their feed

| # | Table | Seeded once from | Rows (known) | Fed by | Key |
|---|---|---|---|---|---|
| 1 | `bills` | Labmate `patient` table from every server copy (`/root/labdata/incoming/labpc_*.zip`: bills of Jul–Dec 2023 and 2026) **+ the 2024 and 2025 files** from `E:\Labmate982\*.mdb` on the lab PC, sent once by a signed job (F-2073, S1190 step a) | server copy: 2023 part-year + 2026 (Mar 485 · Apr 643 · May 565 · Jun 477 · Jul 524 · Aug 586 · Sep 664 · Oct 322… per S351); 2024–2025: unknown until the old files are read | S655 agent: at switch-on and every 3 h; plan A1 adds change-triggered sends ≤ hourly + fixed 20:45 / Sun 14:20; every copy verified before it is read | `source` + `refno` (both Labmate installs number 1, 2, 3… daily) |
| 2 | `bill_tests` | Labmate `resultvalue1` + `TEST` (84,725 lines in the July copy, F2) | as above | same copies | `source` + `refno` + test code |
| 3 | `receipts` | Labmate `receipt` table (mode: Cash, Paytm, Card, GPay, PhonePe, UPI, Cheque) | as above | same copies | `source` + receipt id |
| 4 | `upi_pos` | NK ICICI POS feed — **already on the server** since 09-Jun-2026 (S351) | daily | the parent's existing feed (read-only join, no copy) | date + amount + ref |
| 5 | `admissions` | **`AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx`** (S657; on his PC, to be dragged into the Drive folder of the old file): 1,382 admissions Sep-2023 → Jul-2026 (the 114 repeated copies of the old file's first sheet already removed) + 184 patient-month lines Aug–Dec 2026 from the DTH statements. Columns: FY, Ayushman/TPA, IPD, UHID, name, admission and discharge dates, amount, payment month. **Optional back-fill to 1-Apr-2023:** `DTH IPD RECORDS APRIL 2023 ONWARDS.xlsx` and `ay tpa april 23 to SEP 23.xlsx` (Drive, SHAVEZ 2022 folder) cover the five months before the discharge file starts — a complete FY 2023-24 if he wants it | 1,382 + 184 | (a) new IPD numbers parsed from Labmate's `Oth_refno` (every shape in F8); (b) UHID + admission date typed once per IPD on the A7 staff morning list; (c) discharge filed on B1; Aug–Dec 2026 IPDs taken from Labmate | IPD + financial year (IPD restarts 1 April, F6); a bill joins on name + IPD inside the admission's dates; name-only → "check" (A-D258) |
| 6 | `dth_payments` | the old file's *payment month* per admission; cross-checked against `MKA DTH TPA AY CHEQUE CLEAR DETAIL APRIL 2025.xlsx` and `AYUSHMAN TPA PENDING AS ON 31 MAY 2025.xlsx` (Drive, SHAVEZ 2024 folder) | per admission | DTH's monthly NEFT in the Yes Bank statements already in the parent's statement store (₹1,22,742 on 17-Aug, ₹99,352 on 14-Sep 2026 seen at S351) + a staff tick on the pending-payment view | admission + month |
| 7 | `dth_statements_typed` | the typed monthly workbooks, Drive `NK PC 2025\DTH PATH STATEMENTS` (≈60 files Sep-2021 → Oct-2026) + `Clinic Data Archive\FromLab\monthly\2026-11\DTH PATHOLOGY STATEMENT NOV 2026.xlsx`. **Load Jun–Nov 2026 only** (6 files): June proves the match (F4, ~98 %), Jul–Nov give the receipt-number back-fill (plan rule 2, silent, one-to-one date + amount) and the supplementary-claim list (A5). Older months on demand | 6 months now | monthly, read during the pilot only; retired when December passes | month + list (PAID / CREDIT / OTHERS) + row |
| 8 | `test_master` | **Labmate's own test master** (976 tests: code, name, rate, report days, department) — the rate of record. Plus, as *side columns* with their source named: the walk-in rate card (`Pathology Rate List 1 MAY 2020new.xlsx`, sheet 3, 89 priced lines, newest edit 07-Oct-2026 — identical to `PATHOLOGY RATE LIST 2025 SEPTEMBER.xlsx` except HPLC ₹1,250 added and Troponin T ₹1,200 dropped; sheet 1 of the same file carries the **Labmate CODE per test**, the join key); the DTH list (`Pathology Rate List_8th Sept 2021 for DTH.xlsx` = the Bareilly Pathologists' Association list of 1-Jun-2020, 78 lines (numbered to 79) + a POP package ₹1,850, with a NEW STAFF RATE LIST sheet of Oct-2022); the package-builder test list (`NK_Pathology_Master_FINAL_May2026_3.xlsx` sheet 5: 54 tests with machine and reagent cost); the website's 104 individual tests + 5 profiles (read live today) | 976 Labmate + 89 + 78 + 54 + 109 | Labmate master re-read from every copy (a rate change in Labmate appears next copy, dated); the side lists are frozen snapshots re-loaded only when a file changes | Labmate test code; others matched by name once, the match table kept |
| 9 | `test_active` | derived: billed ≥ 1 in the last 24 months of `bill_tests` | from the server | nightly | test code |
| 10 | `tat_master` | Labmate `report days` per test (base) **overridden by `OUTSOURCE LIST.xlsx`** (Drive, SHAVEZ 2024 folder, Aug-2026): sheet 1 — 11 in-house report times (RA-M 2 h · PP3 2 h · Vit D 1 h · Vit B12 2 h · ANA IFA 4 days · ACP 1:30 · VBHP 2:30 · TSH 1:30 · ESR 1:20 · VD+ 1:30 · A1+ 1:30); sheet 2 — 31 outsourced tests to SRL with test code, sample type, reporting time (same day → 5 days) and MRP (₹500 → ₹5,200) | 976 + 42 | measured actual (bill → reported, F3: median 20 min) kept beside it; averages deferred (plan §12-25) | test code |
| 11 | `packages` | `NK_Pathology_Comprehensive_Package_Master.xlsx` sheet 1 (30 packages, "website price = authoritative", 21-May-2026: name, category, MRP, offer, test count, reagent cost, tests included, status) + the live website (35 packages + 5 profiles = 40, read 08-Dec) + the correlation review's open issues | 30 master / 40 website | re-read of the website on demand; the master edited only by him / Dr Bhawna through a page later | package name (a match table website ↔ master) |
| 12 | `doctors`, `companies`, `centres` | Labmate's `doctor`, `company`, `collection` / `Collection_Area_charge` tables; companies in use: 1 NKP, DTH OPD, DTH IPD, DTH AYUSHMAN, DTH CASHLESS; centres per plan rule 6 (walk-in, DS Mehta, JK Bhatia, Anju Agarwal, Renuka Agarwal, Harshit Agarwal, via DTH lab staff) | from the copy | every copy | Labmate ids |
| — | `staff` | not a lab table: the lab staff and their timings are **already in the parent's attendance / staff register**; the A7 morning list needs only a per-staff login on the portal (the parent's grant) | — | — | — |
| — | `corrections`, `uhid_answers`, `stamp_numbers`, `discharges` | born empty on the server; written only by the A7/A8 screens and B1 (who, when, old, new) | 0 | the screens | — |

Also present on Drive but **not loaded** (dead or covered elsewhere, S351 §4): the 2022 patient register and its copy (patient data; the copy was opened on the PC this morning — nothing to do), LAB STATEMENT FORMAT 2023, SAMAN, X-ray register, Darpan template, the field-work and camp sheets, the Sanjeevni files, the NEFT ADVICE folder (pharmacy, Sanjeevni's). `N.K DISCOUNT CARD DETAIL.xlsx` (card holders, 2024) becomes a server-side load only if the privilege-card rule is built (the discount flag can read it then).

## 2 · The seed sequence (what S1190 and the next kits load, in order)

1. **Old Labmate files → server** (F-2073): a signed lab-PC job lists `E:\Labmate982\*.mdb` (name, size, date; extension checked, count capped), then one job sends the files holding 2024 and 2025 as `labpc_<past date>_….zip` so the newest-copy logic never takes them. Each is read into `bills`, `bill_tests`, `receipts` at once. *Nothing for him to do.*
2. **Every server copy already held** → the same three tables (keyed `source` + `refno`; a later copy of the same bill replaces the earlier row and the change is logged — bills vanish or change after closing, plan §7).
3. **`test_master`, `doctors`, `companies`, `centres`** from the newest copy; `test_active` derived.
4. **`admissions`** from `AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx` once it is in Drive (read on the server by `/root/finance/records_drive.py` with the box's service account, as S657 planned). The join to bills runs on load; name-only joins marked "check".
5. **`dth_payments`** from the same file's payment-month column; the two 2025 cross-check files read the same way.
6. **`dth_statements_typed`** Jun–Nov 2026 → the June proof, the Jul–Nov receipt back-fill, the supplementary-claim list.
7. **`tat_master`** = Labmate report days + the OUTSOURCE LIST overrides. **`test_master` side columns** from the three rate files and the website list. **`packages`** from the master + the website read.
8. **The disagreements list** (§4) written once for him / Dr Bhawna; nothing chosen by the loader.

Feeds after the seed: the S655 agent (3-hourly today; plan A1's change-triggered sends are the next agent kit), the ICICI POS feed (parent's, running), the bank statements (parent's, running), the staff screens (A7/A8/B1, to build), the monthly DTH statement read (pilot only), the website re-read (on demand).

## 3 · What is NOT in any file and must be born on the server

- **UHID** — nowhere in Labmate (F9/S351); only in the discharge file for past admissions. Asked once per new IPD on A7.
- **DTH receipt numbers for Jul–Oct 2026 bills** where staff left `Oth_refno` blank — back-filled silently from the typed statements by date + amount (ties → ambiguous, never guessed); from 01-Nov-2026 bills they are asked on A7 as a one-time batch.
- **Discharge dates for Aug–Dec 2026** — the 184 patient-month lines carry no dates; the admission window opens at the first bill and closes on B1's discharge.
- **The company corrections** (43 bills in 1 NKP carrying DTH numbers; 171 with no company, S351) — proposed by staff, approved by him (rule 5).
- **Stamp numbers, corrections audit** — B1/A8.

## 4 · Disagreements found today (for him and Dr Bhawna; nothing chosen)

**A. Website vs the May-2026 package master** (website read live 08-Dec, 35 packages + 5 profiles; master 30):
1. **Screen 4: website ₹2,500, master ₹2,950** (the master calls ₹2,950 "FINAL" and the website price "authoritative" — they cannot both stand).
2. Screen 2, Screen 3, Screen 4, Essential 2: the website shows **MRP = offer** (the crossed-out price is missing), so the "you save ₹…" line is blank for the four lead packages.
3. **LFT Basic and KFT Basic: website ₹600 each (profiles), master ₹499 "aggressive"** — the May decision is not on the site.
4. **Ten website packages are not in the master:** Fever Panel 3 (₹500 / MRP 1,100), Fever Panel 4 (₹650 / 1,550), Diabetic Care Panels 1–8 (₹100–600; MRP 200–1,550). The DCP 1–8 look like the DTH sugar-test bundles — to be confirmed as real offerings or retired.
5. Vitamin D Panel MRP: website ₹2,300, master ₹2,200. Bone & Joint MRP: website ₹2,950, master ₹3,250. Elderly Male MRP: website ₹5,450, master ₹4,200. Ante Natal MRP: website ₹2,710, master ₹2,210. Pre-Marital MRP: website ₹3,650, master ₹3,340. Young Adult MRP: website ₹2,950, master ₹2,900. Vitamin+ MRP: website ₹2,950, master ₹2,900. (Offers equal in all seven.)
6. Thyroid Panels 3 and 4 still T3/T4 on the site; the master says upgrade to FT4 and MRP ₹1,500 for Panel 4 (website MRP 1,300).
7. Every website item says "Report Delivery Time: 24 hours" — a placeholder; the master markets "same day 2–4 h".

**B. Website individual tests vs the walk-in rate card** (104 website tests vs 89 card lines):
8. **Fasting Blood Sugar: website offer ₹1.00** (MRP 100) — a typo live on the booking page. **Albumin: ₹0.**
9. Vitamin B12 website ₹1,000, card ₹1,100 (DTH list ₹1,000). Semen: website ₹400, card ₹500, DTH ₹350. Calcium: website ₹300, card ₹350. Cross matching: website ₹100, card ₹200. Coomb's (direct / indirect): website ₹500, card ₹600, DTH ₹500. Acid phosphatase: website ₹350, DTH ₹600 (card: none). Bone marrow: website ₹2,000 / ₹2,500 (card: none).
10. The package-builder list (sheet 5) vs the card: Blood group ₹100 vs ₹80; HIV ₹500 vs ₹350; HBsAg ₹300 vs ₹350; Typhidot ₹350 vs ₹450; Dengue ₹600 vs ₹1,200; PT/INR ₹400 vs ₹350; Thalassaemia ₹700 vs website ₹860; TSH alone ₹350 (the card prices only T3T4TSH ₹750 and FT3FT4TSH ₹950).

**C. DTH list (2020/2021) vs walk-in card:** B12 1,000 / 1,100 · semen 350 / 500 · Coomb's 500 / 600 · BT/CT 200 / 100+100 · iron + TIBC 350 each / iron studies 700 · TSH 350 / — (S351 named four of these). Whether the Association list is still DTH's rate of record is his to say.

**D. Rate files:** two "current" files, `… 1 MAY 2020new.xlsx` (edited 07-Oct-2026) and `… 2025 SEPTEMBER.xlsx`, differ only by HPLC ₹1,250 vs Troponin T ₹1,200 — the 2020-named file is the newer one (S351). The loader takes the newer by edit date and names it.

## 5 · Rules the loader follows (so nothing is chosen silently)

- Labmate's rate is the charge of record; a bill's charge below the list rate is flagged, never corrected (plan A2, §7).
- A side-list rate that differs from Labmate is shown as "list says ₹X" beside it — a difference, not an override.
- An inactive test (not billed in 24 months) is hidden from every picker and report but never deleted; the window is his to change.
- A TAT from the OUTSOURCE LIST overrides Labmate's report days for those 42 tests; everywhere else Labmate's figure stands until the measured actual (F3) is proven.
- A website price is a snapshot with its read date; the master's price is the lab's word; the two are listed side by side until he or Dr Bhawna picks one on the page (A2's differences list).
- Every patient-bearing file is read on the server from Drive by the service account; this paper and the repository carry none of it (D656, F-185, F-2070).

## 6 · What needs him (two things, both one action)

1. Drag `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S657\AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx` into the Drive folder of the old discharge file (already on his list from S657).
2. Later, one server line to install S1190 (the lab database reader + the Excel download), after the mock-up.

Not needed from him: the old Labmate files (a signed job), the rate / TAT / package loads (Drive + website, read by the server), the staff list (attendance already holds it).

## 7 · Questions only he can answer (none blocks the seed)

1. Screen 4 — ₹2,500 (website today) or ₹2,950 (May master)?
2. The ₹1 Fasting Blood Sugar and ₹0 Albumin on the site — fix now (his web vendor) or leave until the packages page replaces it?
3. Diabetic Care Panels 1–8 and Fever Panels 3–4 — real offerings to keep, or retire?
4. Is the 2020 Association list still DTH's rate of record, or does DTH pay the walk-in card?
5. The 24-month window for "active" tests — fine, or 12?
6. Load the pre-Sep-2023 admissions (Apr–Aug 2023, two Drive files) so FY 2023-24 is complete?

## 8 · Own slips this session (an F at the close)

- The board read whole once at the take (F-2072 family) instead of a `where` probe.
- One Drive full-text search for the TAT sheet returned content snippets of the follow-up tracker's daily workbooks (patient names, mobiles) into the cloud workspace — F-2070 family. Every later Drive search ran with snippets off. The TAT sheet was then found by reading the SHAVEZ folder's files by name.

*S658 · NK Pathology chat · 08-Dec-2026.*
