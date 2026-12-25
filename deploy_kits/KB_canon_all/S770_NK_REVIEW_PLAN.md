# NK PATHOLOGY — THE WHOLE-SYSTEM REVIEW — PLAN (S770, 25-Dec-2026) — for session 771 on FABLE

*His ask (12:33): a thorough analysis, review and testing of the system to find flaws like the missed entries, and any hidden elsewhere. This is NK's Stage 4 of the clinic doctor (CLINIC_DOCTOR_PROTOCOL_PROPOSAL_S770), started early because NK asked first; its checkers are written in the doctor's shape so they plug in at Stage 2.*

**Model:** Fable for steps 0, 2, 4 and judging findings (reading code whole, seeing what is missing). Opus for the fix kits. A second reader that did not write the code reviews each fix batch.

| step | what | output | his part |
|---|---|---|---|
| 0 | The parent's error watch found HTTP 500s: POST /finance/lab/subah/api ×5 (lab_staff.py, 15–21 Dec), GET /finance/api/lab/msg/next ×2 (lab_msg.py, 23–24 Dec). Read the tracebacks from the gunicorn error log; fix | a kit | publish |
| 1 | The small kit: "bills not entered" → "patients not entered"; the report page open to Shavez; book 8401–8500 dated from 24-Dec (8401–8404 counted) | a kit (Opus) | publish |
| 2 | The map: every NK page × role (owner, Dr Bhawna, Shavez, reception, Sandeep, Surendra, DTH), every job and its time, every table, every road (lab PC, DTH laptop, Drive FromLab, ntfy, WhatsApp) | `S771_NK_SYSTEM_MAP.md` | none |
| 3 | Read-only checkers in the doctor's shape: Labmate bill ↔ reception entry; critical value ↔ alert ↔ acknowledged; report ready ↔ handed over; slip numbers continuous; 06:00 report made; device heartbeats; lab 500s. First run over the last 30 days | a kit; findings list | publish |
| 4 | File-by-file code read, most-changed first (lab_bhawna_pages 14 changes since read whole, lab_activity 7, lab_master 5, lab_collect 5, lab_day_report, lab_journey, lab_journey_web) — wrong joins, silent catch-alls, date edges, two-sample cases like IPD …6185 | findings | none |
| 5 | Role walks on iPhone 390 and Fold 840 widths from each login; Hindi words read | findings | none |
| 6 | Edge tests on made-up data: month end, midnight, two samples one bill, refund, book change, holiday, device offline | findings | none |
| 7 | One findings register; fixes in batches of 3–5 by severity (S1 first) | kits | publish each |

**Order:** 0 and 1 first (known faults), then 2 → 3 → 4 → 5 → 6 → 7. About 4–5 sessions. What he or the staff report wrong in between is repaired first.
