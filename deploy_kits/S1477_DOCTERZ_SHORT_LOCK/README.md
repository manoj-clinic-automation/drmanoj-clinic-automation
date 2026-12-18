# S1477_DOCTERZ_SHORT_LOCK — the finance pages no longer hang every ten minutes (the parent, S736, 18-Dec-2026)

The owner's word 19:22, on Sanjeevni's finding (board: sanj_S718_parent_ten_minute_lock).

**One file:** `/root/finance/docterz_ingest.py` (4c7c055e before). No cron line, no table, no setting. New memory file `/root/finance/docterz_seen.json`, made by its first run.

**Two faults, one job:**
1. It held the write lock of finance.db from its first changed day to its end, through every later download from Drive. Now it reads everything first and writes all days in one short transaction.
2. Six days have two files each (20-06, 07-10, 09-10, 10-10, 17-10, 09-12). Only the one taken last was known, so the two took turns every ten minutes: 07-Oct stood at Rs 14,000 / 18 and Rs 11,000 / 16 by turns (nightly copies of 15, 16, 17-Dec). Now the one modified later stands (the box's own before Drive's), and the other is not read again until it changes.

Walk 14/14 (the old file as control, three mutants). Its log's last line says how long the database was held.
