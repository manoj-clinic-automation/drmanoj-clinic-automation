# S666 — NK Pathology: the lab flow rules the journey build follows (owner's inputs, 09-Dec-2026) — v2 at S668 (10-Dec-2026, §8 his rulings)

*Owner: the NK Pathology chat. Status: RULES OF RECORD for the A-D265 journey build (mock-up v5 → v6). Supersedes mock-up v5 where they differ. No patient name or number in this paper.*

## 1 · Who uses which screen (his word 12:41)

| Part | Users |
|---|---|
| Reception — sample received, slip no. + Lab No., urgent, report handover | **Shivani, Alisha, Shavez** (clinic reception logins) |
| Lab — report ready, check OK / Not OK, to reception | Ranjit, Sukhveer |
| Pathologist desk, alerts, PS log | Dr Bhawna |
| Entry from outside | DTH lab staff, collection-centre staff |
| Snapshot, late reports first | the owner |

## 2 · What identifies each patient entry (his words 13:21, 13:24)

| Kind (Labmate company) | Key | Booking slip | Money at the counter |
|---|---|---|---|
| **DTH OPD** | booking slip (DTH OPD book 7700–7799) in Labmate **Req. No** | yes | as Labmate |
| **DTH IPD cash · DTH Ayushman · DTH TPA / Cashless** | **IPD number** in Labmate's Ref. No + the panel company | **none per sample** | none expected (billed to DTH / the scheme) — never flagged |
| **Lab counter (walk-in, 1 NKP)** | booking slip (lab book 8200–8299) in Req. No | yes | as Labmate |
| **Collection centres** (Dr Bhatia 7500–7599 · Dr Mehta 7900–7999 · Dr Anju 8000–8099 · Dr Renuka 8300–8399) | booking slip of the centre's book | yes | as Labmate |

- A missing slip is flagged ONLY where a slip is expected. A DTH IPD / Ayushman / TPA entry is checked for its **IPD number** instead (the lab staff's morning list already asks for a missing IPD number the next morning).
- **Ayushman entries carry their own Lab No. series from 7001** (seen 09-Dec: 7001–7005), separate from the daily 1, 2, 3 … — the screens treat a Lab No. as unique within its series and day. *(S668: the year's data says Ayushman's regular series is the 8000s, restarting at 8001 each month, and the 7000s appeared only on 09-Dec — see `S668_LABMATE_STUDY.md` §1.1 and §4; his word decides which series Ayushman keeps.)*
- Example of 09-Dec: 5 DTH Ayushman random blood sugars referred by Dr Sagar Agarwal (₹0, no slip — correct) and 1 DTH IPD entry (₹100 due, no slip — correct).

## 3 · The two admission books — TPA 6601–6700 and Ayushman 7800–7899 (his word 13:24)

These are **admission slips, not sample slips**: one slip per Ayushman / TPA hospitalisation; the staff add each day's tests to it across the stay; it is finalised at discharge; its top copy reaches NK from the DTH lab; the DTH discharge and the Ayushman / TPA discharge Excel entries are made from it. The build:

1. Daily samples of these patients are keyed by the IPD number only (no slip per sample).
2. **At discharge**, the lab staff's discharge step (live, with its stamp number) also takes the **slip number from the top copy**, and shows beside it every test Labmate holds for that IPD across all days — the paper slip is compared with Labmate before it is finalised.
3. The discharge register line is made from Labmate's own data — nothing typed into Excel again. The register stays the record; the slip number is stored in it as the link to the paper.
4. Flags: a discharge with no slip number · one slip number on two admissions · gaps in each book.

## 4 · The clinic ID (his word 12:22)

The number staff write in brackets after a Labmate name is the patient's **clinic ID**; Docterz files the blood report into patient history by it. Staff keep writing it so. The server keeps it as its own field (S1210, live 12:54: 446 patients). **Later:** blood results into patient history by the clinic ID.

## 5 · Already in place (foundation, 09-Dec)

Lab PC copy every 15 min by content (S1209) · Req. No kept, a late entry caught (S1207) · clinic ID kept (S1210) · today's counts in the reader's health file (S1210) · the interim reception page /finance/lab/aaya (S1208) — unused; the reception build replaces it, and its owner check stops listing IPD cases as "no slip".

## 6 · Build order (his word 12:39 — my sequence; live when I decide, one install)

Reception → Lab → Dr Bhawna → DTH / centre entry → his snapshot → results into patient history. Mock-up v6 carries these rules for his look before reception is built. Paper registers stay until a month matches.

*Written at S666, 09-Dec-2026 ~13:3x IST, from the owner's words 12:22, 12:39–12:41, 13:21, 13:24 and the lab PC read j_today_S666 (13:01, no names).*

## 7 · Added at the S666 close (16:3x)

- **His word 14:15:** the clinic ID is with the name; brackets may be missing — S1211 reads any bracket, an unclosed one, or a bare number at the end (463 patients).
- **His words 15:13 + 16:13:** study the minuteness of Labmate's data before building the screens — session 668 on Fable; then mock-up v6.
- **His word 16:10:** he hands over the DTH laptop on Sunday 13-Dec for setting up.

## 8 · His rulings of 10-Dec 06:48 (S668, after the Labmate study)

- **DTH OPD's "R-" number is the DTH receipt number** (not a registration number). DTH OPD entries in Labmate's Ref. No carry it on 95 % of bills.
- **Logins:** `AAR` = the default staff login (shared); `BHA` = Dr Bhawna; `MGR` = the owner. The need: **monitor unauthorised activity under BHA and MGR**, plus the relevant actions under AAR (edits after print, deletions, receipt changes, large discounts, late hours).
- **Reception app, DTH flow (his design):** one tap "DTH" opens four buttons — TPA · Ayushman · IPD cash · OPD. Indoor kinds (TPA, Ayushman, IPD cash): staff enter the **IPD number**. OPD: the **R number (DTH receipt) and the booking-slip number**. The day's Lab No. (serial) is the additional joiner in every kind.
- **DTH lab staff's app:** the same DTH entry flow — four kinds to tap, IPD number or R number with the booking-slip number — and the sample is logged in the system at DTH before it reaches NK; they may use the DTH laptop for this and track DTH reports there.
- **Nothing built** at S668; the analysis is `S668_DTH_FLOW_ANALYSIS.md`; the study is `S668_LABMATE_STUDY.md`.

**His rulings of 07:14 (same session):**
- **The 7000- and 8000-series are the Ayushman sugar-testing bulk entries.** They stay in Labmate only — **no reception or app entry for them, no camp button** (staff ease). The Labmate data file lists them; anomalies in them are caught from the Labmate copies on the server, not at a screen. The 7000s used in December is exactly this use. The §2 line "Ayushman entries carry their own series from 7001" is to be read so: the *bulk sugar* entries carry the 7000/8000 series; ordinary Ayushman admissions sit in the daily series with an IPD number.
- **The DTH laptop's Labmate is used mainly for the same bulk entries** — a second Labmate data file, to be copied from the laptop as the lab PC's is (the Sunday 13-Dec set-up).
- **Logins:** a **curated monitoring system** is wanted — timely cross-checks of BHA / MGR (and the relevant AAR actions) as they happen; the past data serves only to analyse possible misuse.
- DTH flows stand as designed at 06:48, minus any camp button.

**His replies of 07:29 to the not-possible list (S668):**
- (1) **Reception gets the DTH slips.** Entries not made at DTH are made at reception from the slip; reception **verifies the IPD / receipt number with a check button** — checked state, colour change, and the option to correct it there. Labmate's entry is the third record. All three come from the DTH slip, so the trail is clean; **any mismatch is flagged and matched with the physical records**. **IPD numbers run incrementally** — an out-of-sequence number is monitored and flagged as a wrong entry.
- (2) Physical records exist for back-filling and later needs.
- (3) Own Labmate logins per staff: **not needed for now.**
- (7) Activity history before the server's own copy: **not needed.**
- (9) **Find a quicker way than the 15-minute copy** — a push triggered by Labmate activity, in place of or in addition to it. Decision (S668): a 2-minute incremental push of the small tables (bills, activity log, receipts) when the file has changed; the 15-minute full copy stays as the fallback and the results' road. A build for a later session.
- (10) Agrees DP = reprint, D = bill deleted, DR = receipt deleted; he confirms the codes with Labmate — message given to him at S668.
- **07:42:** the Labmate message carries point 1 (the log codes) only. Labmate has a **definable authority checklist** per login (he can share a screenshot — wanted later, for the monitor's "which actions need BHA/MGR"). **Receipts are not made per patient in Labmate — only money totals are logged** (the receipt table's 96 rows in 60 days are day totals, not patient receipts; the bill's own receipt/balance columns are the per-patient money). Labmate's test master is a **group → subgroup → test hierarchy** (codes G01S01T22); the group and subgroup names are in their own tables — a next read job finds them, no screenshot needed.
