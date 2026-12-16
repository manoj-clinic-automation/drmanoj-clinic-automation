# START HERE — SESSION 728 — written at the S725 close (the NK Pathology chat), 16-Dec-2026

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 728 is RESERVED for the NK Pathology chat** (take it on `board/_numbers` by a pinned write as the first act; print the counters of the document just fetched, then write — F-2255). First line of every reply: **NK PATHOLOGY chat · S728**. Never run `git` in the device shell.
2. **Pins to confirm in the 17-Dec bundle or later:** `lab_journey` **0fbe0ef0** · `lab_journey_web` **fd19a4d4** · `lab_bhawna` **411642bf** · `lab_critical` **b6ce552d** · `lab_collect` **66256b5c** · `lab_activity` **9fcf07f5** · `lab_staff` **8a26f7d6** · `staff_home` **81e571f3** (the parent's) · `lab_look` ad4af587 · `lab_alerts` 5eaef7a4 · `lab_staff_fast` 0b2fa3b9 · `lab_staff_push` 4747f00a · `lab_masters_page` f12e0749 · `lab_door` 4d37eb9a. BLIND: `lab_reader` de9d69b8. LABPC `lab_delta.py` dcb10b80.
3. **Read first:** the Runbook **§2N**, the Book **v14**, F-2260 and F-2263 in the Fault Register. **`lab_journey_web.py` and `lab_bhawna.py` are read WHOLE before their next change** (drift 9 and 10).

## 4 · The work

**A · First the repair (F-2260).** "दी ✓" on a bill with a culture or an outside test asks; a wrong OK loses the test. Labmate's `lm_results` shows whether a result is held: none → that test stays on the older-reports list by itself, without a question. In the same change: what was sent out is marked by TEST, and to which lab. **Ask him / Sukhveer:** the bill of 16-Dec, Lab No. 2 — which test was sent at 17:30, and where (before 18:05 "Agilus" was the only button); reception was asked to put it back on the list.

**B · Dr Anju's outsourced tests and Agilus, in the system (his 18:25 on 16-Dec, noted only).**
- **Dr Anju:** some tests she requisitions are outsourced; their details are in the clinic's Google Drive, in an Excel sheet.
- **Agilus:** samples go with a requisition form filled by hand; a number is written on that form. Also in Google Drive.
- **Wanted:** the collection person at Dr Anju's, or reception, can tell the patient everything about an outsourced test that was advised. **One search box** → the sampling details, the reporting time, the payment, all that is held. For Agilus **the number comes up with the test**, to be copied onto the hand-filled form.
- **The Agilus rate list** is a PDF on the desktop of the lab PC, with all the details.

| Source | What is known | State |
|---|---|---|
| `OUTSOURCE LIST.xlsx`, Drive, SHAVEZ folder, 25-Aug-2026, id `12cfyD2TwQ6HgXOLTjXiLeyMG0Nk02Nal` | S658: sheet 1 = 11 in-house report times; sheet 2 = 31 tests outsourced to SRL (now Agilus): code, sample, reporting time, MRP | likely the Agilus list, perhaps also Dr Anju's: **confirm by reading it** |
| Dr Anju's own sheet | no separate file found by name (Anju, outsource, Agilus, SRL, requisition) | look inside the folders, else ask him its name |
| The Agilus rate list PDF, LABPC desktop | not seen | fetch by a signed read-only job (a price list, no patient data) |

- **To build on:** the masters' SRL flag and report times (`tat_rules`, `/finance/lab/masters`); the place and expected day (S1421 – S1423; setting `lab.out.labs`); the pages of those who need the search: `/finance/lab/c` (Alisha, Shivani at Dr Anju's) and `/finance/lab/r`.
- **To settle:** which lab each test goes to; whether the form's number is the test code or another; the price for Dr Anju's patients. Where sheet and PDF disagree, one list for him and Dr Bhawna. A mock-up first. The expected day then fills itself when a sample is sent.

**C · Then:** F-2246 (two figures on the balance line; tell the parent) · the DTH laptop (F-2263: its Drive opened by a person, then `S1420_LAB_DELTA_FAST`'s job signed again) · Ranjit's and Sukhveer's pages read from their logins · Dr Bhawna's word: limits for CSF and other fluid counts.

5. **Waiting on people at the close:** reception — Lab No. 13 of 4-Nov put on the older list; Lab No. 9 of 14-Dec given or not · the lab — FNAC booked in Labmate on Lab No. 7 of 15-Dec (no test, ₹0) · Dr Bhawna — two critical values, the PS sheets' first issue (15 used, none entered), one spoilt sheet.
6. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace; no name in the repository; a staff login is used to READ only, nothing tapped in another's name; staff screens Hindi, his and Dr Bhawna's pages English; nothing on the parent's files without a PLANNED line; a kit is tested from its copy outside the repository (F-2247); keep chat short; no technical questions to him. The packs page reminder every session (D713).

*Written at the S725 close, 16-Dec-2026 ~19:2x IST.*
