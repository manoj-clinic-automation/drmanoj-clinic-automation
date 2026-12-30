# S1737_REV_BACKFILL — the yearly fees counted from April (Sanjeevni, session 825, 30-Dec-2026)

His word 09:41, on S1735's page: *"april to november , backfill with same"*. One file, Sanjeevni's own: `/root/finance/sanjeevni_revenue.py` e303b0d9 (S1735) → TO_PINS.

- Marg ERP licence, Accountant (GST filing), Chartered accountant: the months from April 2026 before the first 12-month payment typed carry that payment's monthly share, and the line says "carried back to April (your word)".
- No payment is written: `sanj_expense` holds only what he typed. A real payment typed for an earlier month takes the backfill's place there; taking the yearly payment back takes its backfill with it. No other head is carried back.
- The year, the profit, the Excel and `/api/month` follow. No table, cron line or other file changed.

Proof: `walk_s1737.py` — S1735's 28 checks kept + B1–B5; control (S1735's live file) red. check: none — a reading page (crawl). Undo: `bash undo_s1737.sh` (undo S1737 before S1735).
