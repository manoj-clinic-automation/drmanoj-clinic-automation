# NK Pathology — Lab data plan v2 (S365, 08-Dec-2026)

*Owner: the NK Pathology chat. Status: PLAN v2 — v1 reviewed by Fable (26 findings, §12), every MUST built in; nothing built, nothing live changed. Supersedes the order of work in the Runbook §2N and `S351_NK_PC_SPREADSHEETS_ROUTING.md` §7A/§9 where they differ. No patient name or number appears in this paper.*

## 1 · What the owner asked (his words, 07–08 Dec 2026, condensed)

- Labmate's data, cleaned and checked, becomes **the one source of truth**. Every report the lab needs — the DTH Pathology statement, the Ayushman/TPA discharge register, the 1 NKP month, the doctor statements, UPI and cash registers, the patient-wise working sheet, the balance register — is generated from it, never typed again.
- **Staff enter each thing once.** Deficiencies are asked for on a staff screen the next morning, in a staff-friendly way. Nobody chases corrections later.
- **Reception is not burdened with lab data entry.** Their paper register is replaced by an app only in a later release, and only where the app saves them writing.
- **Pilot first:** the old Excel sheets continue in parallel until a month matches.
- All rate lists, report times (TAT) and test packages — website, clinic Drive spreadsheets, Labmate — go into one master.
- One clubbed, quick but safe rollout, reviewed by Fable before building.

## 2 · Facts verified on the data (not assumed)

Source: Labmate `lab.mdb` copy of 11-Jul-2026 (F:\ClinicBackup), the DTH Pathology statements Jun–Dec 2026, the old Ayushman/TPA discharge file; read only on the owner's PC (device VM), never in the cloud workspace except one connector slip (§11).

| # | Fact | Evidence |
|---|---|---|
| F1 | Labmate numbers bills 1, 2, 3 … each day; the bill number is date + day serial (e.g. 2606010001). Reception and the lab register use the same day serial. | `patient.srlno`, `patient.refno`; owner 08-Dec |
| F2 | Every bill's tests are in Labmate (`resultvalue1`, 84,725 test lines, joined to the bill by refno); the test master has 976 tests with rate and report days. | tables read 07-Dec |
| F3 | Report times are recorded: "reported" on 464 of 477 June bills, "printed" on 463. Bill→reported: median 20 min, 75 % ≤ 1.7 h, 90 % ≤ 15 h, 31 bills > 24 h. Labmate's "promised delivery" and "delivered" fields are unused. | June 2026 |
| F4 | The typed June DTH statement can be rebuilt from Labmate: cash receipts 58 of 59 found (32 by the receipt number in Labmate, 26 by date + amount), credit lines 78 of 80 by date + amount — ~98 %. 6 June DTH bills (₹7,300) are on no statement (possible missed claims). | June 2026 match |
| F5 | IPD/UHID: the typed statement carries IPD + UHID only in its "Others" list (0–3 lines a month). The discharge file holds IPD + UHID per admission (Sep-2023 → Jul-2026, 1,497 rows); Labmate DTH Ayushman bills matched to it 60/68, Cashless 9/10. | 07-Dec |
| F6 | **IPD numbers restart on 1 April** (financial year). IPD + financial year identifies one admission in 1,359 of 1,368 cases (9 look like typing errors). | 08-Dec |
| F7 | DTH IPD bills Mar–Jul 2026: 159 — 80 carry only an IPD no., 34 only a receipt no., 45 neither, none both (Labmate has one "other ref no." field). | 08-Dec |
| F8 | Labmate's "other ref no." is typed in many shapes (`IPD-`, `ipd-`, `IP[D`, `R-15..`, `RNO=`, `R.NO`, `r-15..`). | June 2026 |
| F9 | Labmate's booking-slip field reads "No" on every bill (never used). Mobile number on 2 of 2,365 bills of 2026. | S351, 25-Oct |
| F10 | The old discharge file: its first sheet repeats 101 rows of later months (often with a different payment month); 9 discharge-before-admission; 46 UHIDs under two names; 191 admissions (₹3,81,530) with no payment month. It stops at 31-Jul-2026. | 07-Dec |
| F11 | The lab PC agent (S655) already sends `lab.mdb` + `Captdata.mdb` to the server at switch-on and every 3 h; NK ICICI POS UPI payments already reach the server daily. | S655, S351 |

## 3 · The rules the owner set (binding for the build)

1. **Who pays is the Labmate company.** 1 NKP = the patient pays (whoever referred, DTH doctors and the owner's own DTH patients included). DTH OPD / DTH IPD / DTH Ayushman / DTH Cashless (TPA) = DTH. A DTH doctor's name never makes a bill DTH.
2. **Required numbers in Labmate's "other ref no."** (typed in any shape; the server reads them):

   | Company | Required | Kept if typed |
   |---|---|---|
   | DTH OPD (cash) | DTH receipt no. | — |
   | DTH IPD (paying) | DTH receipt no. | IPD no. |
   | DTH Ayushman / Cashless | IPD no. | — |
   | 1 NKP | — | a DTH number here → "check the company" |

   The missing-receipt flag for DTH paying patients applies **from bills of 01-Nov-2026** (his word); November–December's backlog is asked as a one-time backfill batch, not as a morning flood. Earlier months are only back-filled silently from the typed statements (one-to-one date + amount; ties marked ambiguous, never guessed).
   **Reading the field:** both numbers are parsed from the one field; a number with no IPD/R prefix is never guessed — it goes to the to-fix list.
3. **UHID is never typed in Labmate.** It is given once per admission (on the lab staff screen, from the DTH paper). **Joining a bill to an admission:** IPD + the admission whose date window (admission → discharge, or open) contains the bill date; a bill near 1 April whose IPD fits two admissions, or an IPD seen under two different names, goes to the to-fix list and is shown on the discharge summary. Never a silent join.
4. **Discharge** is filed by lab staff: type IPD → tap Discharge → date defaults to today, selectable → the patient's summary (dates, every lab bill, total) → confirm → a **plain stamp number** (147 …) that **restarts each 1 April** (series by filing date), written on the physical discharge record. Numbers are issued by the server only (online), never on a phone offline. A cancel within 24 h marks the number cancelled; never reused. A lab bill dated after the discharge is flagged "billed after discharge" and the summary gets a new version (v2) with the difference shown.
5. **Corrections** are made on the server, not in Labmate, for everything that is not money: IPD, UHID, receipt no., referring doctor, name spelling, age/sex. **A company change (1 NKP ↔ DTH) changes who owes**, so staff propose it and the owner approves it with one tap; it is blocked when the bill already has a Labmate receipt. Every correction keeps who, when, old and new; if Labmate later changes the same field, the bill is flagged "conflict". **Money** (amount, discount, receipt, refund, cancel) is corrected in Labmate only.
6. **Balance register: no DTH entries.** A centre is identified from Labmate's own collection-area / referring-doctor fields (exact field confirmed on the live copy at build; Labmate has `collection` and `Collection_Area_charge` tables). Walk-ins and the doctors' collection centres (DS Mehta, JK Bhatia, Anju Agarwal, Renuka Agarwal, Harshit Agarwal) and "via DTH lab staff" (paying patients whose samples come from DTH). DTH's dues live in the DTH statement and the discharge register's pending-payment view.
7. **Doctor statement:** two sections per doctor — walk-in / 1 NKP, and DTH (by class) — each with its subtotal.
8. **Closing:** the closing report keeps today's Labmate day-report layout, generated from the system's data with the checks, and prints the copy time and the last day serial it saw. Bills after it are marked "after closing". **Through the pilot, Labmate's own day report stays the official closing.** The morning page is built from the first copy of the next day, so it is always complete.
9. Reception keeps its paper register through Release C; the morning carry-forward of undelivered reports is printed for them, never copied by hand.

## 4 · Data sources

| Source | Holds | How it reaches the server |
|---|---|---|
| Labmate `lab.mdb` (lab PC) | bills, tests, receipts, report times, companies, doctors | the S655 agent (change-triggered sends, §5 A1) |
| DTH laptop Labmate (second subscription) | DTH Ayushman bulk sugar tests | the same agent, second key — before the pilot month counts. **Every row is keyed by source + bill number** (both installs number 1, 2, 3 daily). |
| NK ICICI POS feed | UPI payments | already on the server |
| DTH Pathology statements (typed, Drive) | DTH receipt numbers not in Labmate; the pilot comparison | read monthly during the pilot |
| New discharge register (S365) | IPD/UHID/dates per admission to Jul-2026 + Aug–Dec lines | loaded once as the register's starting data |
| Price, TAT and package files (§6) | rates, report days, package composition | loaded once into the master, then kept on the server |

## 5 · The rollout — three clubbed releases

Each release: built offline on copies → walked on a made-up root with a control that goes red → a live-shape walk on a copy of the real data → every owner-facing page as a mock-up he approves → his publish + one server line → read live. The manual way stays through all three.

### Release A — the pilot set (server reads Labmate; lab staff answer one morning list)

*Fable's re-cut: A must be self-contained — the corrections and UHIDs it needs cannot wait for a later release.*

| Part | What | Owner sees |
|---|---|---|
| A1 Labmate read | Agent sends when Labmate changed, at most hourly, plus fixed sends 20:45 weekdays / 14:20 Sundays. **Every copy is verified** (size and hash stable twice; row counts never shrink without a cancel) or discarded and retried. Rows keyed by source + bill number. Month-end copies kept permanently; the last copy of each day for 30 days. The day page goes red when no good copy for 4 working hours. | — |
| A2 Master (parallel) | §6 — Labmate's own test master is **the billing rate of record**; the combined master runs alongside with effective dates, DTH and centre rates, package rules; disagreements listed once. A does not wait for it. | differences list |
| A3 Morning day page | built from the next morning's first copy; Labmate register layout; DTH by class; doctors; walk-ins; UPI vs ICICI POS (one-day window); cash shown "per Labmate, unchecked" until Release C; the to-fix list (§7) | his page (mock-up v1, corrected for rule 1) |
| A4 Closing report | rule 8 | printable |
| A5 DTH statement | DTH's layout, month to date; **issued months are frozen**; later Labmate changes to a frozen month appear as "adjustments"; a **supplementary claim list** for DTH bills on no statement (June: 6 bills, ₹7,300; Jul–Nov checked the same way) | his page + Excel |
| A6 Discharge register | admissions by rule 3; UHID and admission date asked on A7; pending payment by month. The Aug–Dec 2026 lines are loaded once from the S365 file **and** their missing UHIDs are asked a few a day on A7 (one route, not two). | his page + Excel |
| A7 Lab staff morning list | (was B1) per missing item one line: receipt no. (DTH paying, from 01-Nov-2026), IPD no. (Ayushman/TPA), UHID + admission date (each new IPD), name/age/sex doubtful; company change proposed → owner approves (rule 5). Per-staff login, Hindi. | his approvals |
| A8 Owner correction page | the same corrections for him, with the audit trail | his page |
| A9 Month reports | 1 NKP month; doctor statements (rule 7); UPI and cash registers; patient-wise working sheet | Excel |
| A10 Balance register | built, **compared against the manual balance register for the pilot month**; printed for reception only after it matches | his page |
| A11 Reception's morning sheet | in A: **reports due / not yet printed** only (Labmate knows printing, not delivery); the balance half added after A10 matches | — |
| A12 Overdue reports | reports past the master's report days (averages deferred) | on the day page |

**Pilot (December 2026), with a pass rule.** Matching is one-to-one; ties are "ambiguous", never guessed. A register **passes** when its class totals equal the manual record to the rupee, every line difference has a stated reason, and the owner signs it off. Compared: DTH statement vs the typed sheet; discharge register vs the S365 file; balance register vs the manual balance register; 1 NKP month and doctor statements vs Labmate's own company-wise report; UPI register vs ICICI POS. January goes to DTH from the system only if December passed.

**Before A goes live:** the server store (corrections, UHIDs, answers) is in the nightly backup, and one restore drill is done.

### Release B — discharge and closing (lab staff)

| Part | What |
|---|---|
| B1 Discharge | rule 4 (mock-up: 3 phone screens); an IPD with no discharge after 7 days appears on the morning list |
| B2 Monthly backfill | on the 1st, last month's open items |
| B3 Closing button | tells the lab PC to send now → closing report in ~5 min |

### Release C — its own plan, later

Reception app, collection staff app, the next-morning match of counter entries against Labmate, receipt-book and booking-slip tracking. Planned separately after A and B are proven. Fable's caution recorded: the reception app re-enters payment and discount, which is deliberate as a cash control, but it must stay taps only.

## 6 · The price, TAT and package master (Release A2)

**Sources:** Labmate's test master (976 tests: rate, report days); the clinic Drive files — `NK_Pathology_Master_FINAL_May2026_3.xlsx`, `NK_Pathology_Comprehensive_Package_Master.xlsx`, `NK_Pathology_Package_Correlation_Review.xlsx`, `FINAL WEB HEALTH PACKAGES 2025 MAY WEBSITE.xlsx`, `FINAL HEALTH PLAN JULY 2025.xlsx`, `HEALTH PLANS NEW ADD PRASHANT.xlsx`, the 2020/Sep-2025 rate lists and the DTH 2021 rate list (S351); the live packages on nkpathology.com.

**Carried from the May-2026 package survey and the owner's rulings then:** 40 website packages against the July-2025 plan's 23; 6 price mismatches and 20 issues listed; the **website price is final** wherever they differ; LFT basic and KFT basic marketed aggressively against the aggregators' parameters and prices; VBHP, PP3 and A1+ are for his own patients and are not marketed openly; thyroid standardised to TSH + FT4 across packages; the rate list is the MRP anchor and never appears in patient-facing marketing. The S351 review found two "current" rate files that disagree and DTH-rate differences (B12, semen, Coombs, BT/CT).

**Output:** one master per test — walk-in rate, DTH rate, report days (TAT), department; per package — its tests, price, who may sell it, marketed or not. Every disagreement between sources is listed once for the owner / Dr Bhawna; nothing is chosen silently. **Uses:** report due times (A10, C1); each bill's charge against the list (an unlisted discount is flagged); the packages finder and the website later.

## 7 · The daily checks (A3, answered on A7)

DTH paying bill without receipt no. (from 01-Nov-2026) · Ayushman/TPA bill without IPD no. · a DTH number on a 1 NKP bill or a receipt no. on an Ayushman/TPA bill · the same receipt no. twice · gaps in the DTH receipt series (OPD + IPD, one book) · IPD + financial year under two UHIDs · same name billed twice on one day · walk-in bill with no payment · title vs sex · stray characters in a name · no age · discount above the limit or below the list rate · no company · balance older than 7 days · report overdue · UPI per Labmate vs ICICI POS · the day not complete in the copy · **a bill vanished or changed after closing · a gap in the day serial · an IPD under two names · billed after discharge · a correction in conflict with Labmate.**

## 8 · Ownership and files

NK Pathology owns `/root/labdata/`, `/root/finance/lab_door.py`, the lab PC agent (`deploy_kits/S655_LAB_PC_AGENT`), Drive `FromLab`/`ToLab`, the DTH laptop. New NK files for this plan live under `/root/labdata/` (the reader, the store, the reports) and the lab staff screens. **The parent's files** this plan touches — `finance_app.py` (blueprint mount, the health row), the portal tiles and grants, any DUTY_MAP line — get a PLANNED line on `board/_numbers` first and are named to the parent at the close. Patient data stays on the server, the clinic Drive and the owner's PC (device VM); never in the repository, a project document or the cloud workspace (D656, F-185).

## 9 · What the owner does

- Approves each mock-up (A3 day page, A5/A6/A10 pages, the A7 staff list, B screens) and the company changes staff propose.
- One server line per release (the first installs the Labmate reader) and his publish double-click.
- Drags the new discharge file into the Drive folder of the old one (done or pending).
- Tells the lab staff the one Labmate rule: type the receipt no. (DTH cash and paying IPD) or the IPD no. (Ayushman/TPA) in "other ref no." (the slip number comes with Release C).

## 10 · Open questions (only he can answer; none blocks Release A)

1. The overhead percentages on hospital work (for his monthly net figures).
2. Did DTH pay the undated ₹550 TPA line that recurs in the typed statements (seen Feb–Aug 2026)?
3. Does DTH need UHID on its statement, or only IPD?
4. The discount limit for the flag (the mock-up guessed 15 %).

## 11 · Risks and safeguards

- **Labmate's file changes shape** (an upgrade): the reader refuses a copy it does not recognise and the day page says so; reports keep the last good day.
- **Matching by date + amount picks a wrong bill** (back-fill only): back-filled numbers are marked "back-filled", never used to flag staff, and the pilot comparison shows each one.
- **The lab PC is off at the fixed send:** the next switch-on copy settles the day; the page says which copy it used.
- **Staff skip the morning list:** open items carry forward with their age; the owner's page shows the count.
- **Privacy:** per-staff login and role (lab staff see only their queue; a doctor statement shows only that doctor's patients); who-did-what on every answer; printed sheets shredded after the day.
- **Patient data in the cloud:** reading Drive files through the connector can save text in the cloud workspace (it happened once on 07-Dec — moved to the PC and deleted within the minute; an F at the close). The build reads patient files only on the server or the owner's PC.

## 12 · Fable's review of v1 (08-Dec-2026) — what changed

14 MUST, 8 SHOULD, 4 NICE. Built in: source keys (1); verified copies (2); morning page from the next day's first copy, Labmate's day report official in the pilot (3); frozen months, permanent month-end copies, new checks (4); the staff morning list and owner corrections moved into A (5, 6); the IPD join by date window (7); the two-number field and no guessing (8); bills after discharge, server-issued stamp numbers (9); balance print held until proven (10); A prints only "due / not printed" (11); company change = owner approval + audit (12); the pilot pass rule (13); backup and restore drill before go-live (14); Labmate's master is the rate of record, A not blocked by A2 (16); pilot comparisons for every register (17); cash "unchecked", UPI one-day window (18); centre field (19); supplementary claims (20); privacy (21); staleness red (22); Release C split off (23); slip / receipt-book tracking moved to C (24); averages deferred (25); hourly sends (26). **Not taken:** (15) — the 01-Nov-2026 start is the owner's word; the backlog becomes a one-time batch instead.

*S365 · NK Pathology chat · 08-Dec-2026 · v2.*
