# S1735_REV_EXPENSES_AUTO — the revenue page's expenses that work themselves out (Sanjeevni, session 825, 30-Dec-2026)

His word 09:29: *"gst paid calculate from sales for now · stationary and carry bags keep at 5500 per month"*. One file, Sanjeevni's own.

- `/root/finance/sanjeevni_revenue.py` c63ac460 (S1720) → TO_PINS.
- **GST paid** = the month's counter sales less returns × the composition rate, by itself, every month from April. Base and rate are `gst_draft.py`'s own (settings `gst.rate_cgst`, `gst.rate_sgst`, 0.5 + 0.5 when not set). A challan typed in under GST takes its place in the months it covers — never on top.
- **Stationery & carry bags** = 5,500 a month for the two together, one line, every month from April. Neither is offered in the Add box; a bill typed earlier stays listed and is not added on top.
- The month's profit, The year, the Excel and the parent's `/api/month` follow (same shape; `expenses_p` and `profit_month_p` change).
- No table, cron line or other file changed. The nightly's switch stays `/root/finance/_off/S1720_SANJ_REVENUE`.

Proof: `walk_s1735.py` — S1720's twenty checks kept + G1–G8; control (the live file) red. check: none — a reading page (crawl).
Undo: `bash undo_s1735.sh`.
