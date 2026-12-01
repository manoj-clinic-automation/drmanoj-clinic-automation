# S1045_AMIR_BWS_CARD — Amir's bill-wise card made plain (01-Dec-2026, Sanjeevni session 585)

**The owner (14:36 IST), on Amir's Marg sudhar card:** the month is not named ("should specify Nov 2026"); YUVIKA bill 803 shows "File mein
hai, Marg mein nahi" though the bill IS in Marg (Rs 1,380) and only the amount differs (paper Rs 1,410) — "very confusing"; and Amir should
be told exactly which purchase report to export for which period.

Cause: reception wrote it with "+ फ़ाइल में है, लिस्ट में नहीं" (typed 'Yuvika', 803, Rs 1,410) instead of marking bill 803's amount.

`finance/purchase_statement.py` (S1044 TO de818834 → TO), one block before main:
* settle(): an open "in the file, not on the list" mark whose bill number matches ONE bill of the month's list from the same dealer (same key,
  same strict name, or the same first word as typed — 'Yuvika' = YUVIKA SURGICALS) becomes that bill's own mark: amount differs (or date),
  audited 'auto' (bws_audit bws_extra_is_bill). The same figure, two candidates, or a bill already marked: left as written.
* amir_card(): "Bill-wise milaan — November 2026: Marg mein theek karein · n"; each line: "Marg mein kaagaz jaisa kijiye (or: yeh bill
  daaliye), phir Step 4 mein 01-11-2026 se 30-11-2026 ki Bill-wise purchase report export kijiye — usmein sahi aate hi yeh line khud hat jayegi."

Walk 10/10 on the 01-Dec copy (control red); rehearsal 9/9. Installs after S1044 (FROM = S1044's TO).
