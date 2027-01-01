# S1791_WRONG_PAPER — a paper that is not a bill, scanned as one (Sanjeevni S830, 01-Jan-2027; F-2568, D1796; his "Build" 18:06)

Mock-up v6: https://claude.ai/artifact/UemeUe2fcVghg3pB2M9qxz (points 5 and 6)

* Nobody waits at the scan. When the server has read it and finds no bill, the paper leaves every purchase list by itself (Amir's, the month's, the purchase check's).
* It stands in the staff's red "Check karein" line as "Galat scan": reception and Shavez, and Darpan when he scanned it. No phone message.
* Three ways to close it, on `/finance/porders/wrong-scan`: scan the real bill (the Scan App's own rescan link), "yeh bill hi hai" (back in every list, never asked again), "galti se scan hua, koi bill nahi". By itself when a later reading finds a bill, or the scan is deleted.
* The owner's purchase check of that month: still open from the next morning, with the picture; after an answer, who said what.
* From 30-Dec-2026 (setting `wrong_paper.since`). Off: setting `wrong_paper.on` = 0.

New `wrong_paper.py`; in place, no layer: `scan_register.py`, `scan_ask.py` (aside_ids), `staff_jobs.py` (its source), `purchase_statement.py` (mounts the page). Nothing of the Scan App's or the parent's is changed.
Walk 15/15, the files before it red. Undo: `undo_s1791.sh`.

check: https://followup.dr-manoj.in/finance/purchase/page/check?month=2026-12
