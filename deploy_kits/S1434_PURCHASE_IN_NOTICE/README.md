# S1434_PURCHASE_IN_NOTICE · Sanjeevni S718 · 17-Dec-2026

His 09:20 and 09:30. Two files of `/root/finance`, edited in place. Nothing of plan V2's kit 6 is touched.

**1. Purchase reports received.** `owner_notice._part_amir` speaks on Amir's own day only. On 17-Dec the owner exported the reports himself, the morning after the visit, and heard nothing. New `_part_purchase_in`: when the bill-wise (or supplier-wise) and the item-wise report of one period are both on the server, one message, any day: "Purchase reports received ✓ · 1 to 16 Dec · 48 bills · ₹2,05,941 — in at 09:02". It adds a line when the dates stop before Amir's last visit. One of the pair missing after 45 minutes is said by name. A refused report is said after 45 minutes, unless a readable one came with it. Each once per period and day. A tap opens the Marg watch.

**2. TYRO BR, 12-Dec, -200.** Marg took in Kedar 274 (300) on the closing that already lacked Kedar 278 (500). 300 - 500 = -200 equals no bill, so it was told as a change by hand. New `_newer_bill`: when ALL that Marg still owed plus the fall equals one to three bills of that very window, it is timing, and the newer bill is owed from then. On the 17-Dec data exactly one row goes; no other changes. A real loss on such a closing is still told, its size then mixed with the bills, as before.

**Proof.** `walk_s1434.py` 23/23; the old files 22 red; 17 mutants each red (`mutate_s1434.py`). Replayed over 28-Nov to 16-Dec: eight messages, one for each pair that came, none false.

Undo: `undo_s1434.sh`.
