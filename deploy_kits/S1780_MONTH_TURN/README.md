# S1780_MONTH_TURN — the turn of the month on Amir's page (Sanjeevni S830, 01-Jan-2027; his question 05:21)

What Amir's page (S1758) would have done wrong on 1-Jan, found by walking his visit on last night's database:
* **F-2562** it asked for January's two purchase reports (empty) and never December's; the bills of 31-Dec would then have been called "Marg में नहीं मिला". Now: last month's pair, 1st to last day, until one taken after the month's end has come (or while a scanned bill of it is not in Marg); this month's pair in its first three days only when a bill of it is known; a bill is looked for in its own month's report.
* **F-2563** it asked him to make two purchase returns (Shivaaz 39, Ess Kay 9) that are already in Marg: the bill list of 31-Dec 09:37 left the returns out, the item list still prints them. `scan_register._s740_kept`: such a return counts (S1769's rule for the stock).
* **F-2564** the expired batches' voucher came back as soon as a purchase report arrived, before the Batch Stock: a second voucher. Now only a Batch Stock the expiry watch has read answers it, and one is asked after it.
* **F-2561** a bill scanned after his tap is asked as new (the Scan App's time is UTC); the owner's look counts right.
`/root/finance/amir_page.py`, `/root/finance/scan_register.py`. `walk_s1780.py` 24/24, control 8/24. S1778 was built before this and is superseded.
Undo: `undo_s1780.sh`.

check: https://followup.dr-manoj.in/finance/amir
