# S1071_PHYSIO_IN_RECORD — kit S1071 (the parent's session 598, 02-Dec-2026)

K3 of `S593_PHYSIO_PLAN_FINAL` (D1220): "the data links to the patient's record".

- `/root/finance/patient_events.py` 5c77bf96 → TO_PINS — **Sanjeevni's file** (PLANNED line on the board, D646): one appended block.
  The ONE reader's `events()` adds every physio session Bhati wrote for the clinic ID (clinic and home visits, not voided) as one line
  per day — "Physiotherapy" / "Physio — home visit", the sessions, the amount, cash / UPI — placed after a procedure, before a blood
  report. The Hub panel and the records page both read it. Without physio_book's tables the record is exactly as before.
- `/root/finance/records.py` f402a4ec → TO_PINS — one appended block: a "N physio sessions (n at home)" chip in the banner.

The amount is in the words ("· ₹500"), not the money column: physio is its own money rail, so the page's day total and the
patient's money chip stay the clinic's. A home visit names no payment mode (it is paid on its course, physio_payment).

Read-only: no table, no setting, no crontab line. **Proof** — walk 10/10 on the 02-Dec copy (old vs new modules side by side: the rest of a
physio patient's record unchanged, a non-physio patient's record and page byte-for-byte unchanged), control red at W01, 4 mutants killed,
rehearsal 10/10 on a made-up root; cold review: 1 MUST (home visits read 'not paid yet') + 3 SHOULD (day total, half-merged
record on error) built in. **Undo** — `bash undo_s1071.sh`.
