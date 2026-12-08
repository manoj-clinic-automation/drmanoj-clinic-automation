# S1183_CALL_NOTHING_CAME — Sanjeevni S653, 08-Dec-2026 — S651_SHORT_SUPPLY_PLAN kit C (step 8)

**Why.** His rulings 07-Dec 16:46–16:52 (short supply is the system's; reception calls only when nothing came; mock-up DB84UMMEmw6pv5vgUDJVZs, 'okay to build' 17:09). Reception's call page "Order ka maal nahi aaya — call karo" still listed part orders past their due time (S1168), while the flow's Late and her duty count (reception.order_arrival) count nothing-came orders only — a page and its duty disagreeing (A-D247).

**What changes** (behind `book.pages` word `call`):
- `finance/order_track.py` 2879fe4c (S1182's TO) → TO: `late_orders()` keeps only orders where nothing came. Through it: her call page and home count, his Needs-you "Orders: N late", the old red-box callers.
- `finance/porders_s454.py` 552f43d7 → TO: the call page takes its list through `late_orders` (its own text, one line changed).
Nothing else: the Maal aaya list, Shavez's order list, the flow strip, the duties unchanged. No data written.

**On the 08-Dec copy, at 10-12 19:00:** late 10 → 5 (part orders 157 Essential · 158 · 159 Janta · 161 Kedar · 169 off — their rest waits for its window, then kit B's re-order or 'not needed now'); the call page, her count and his line = the duty's 5.

**Install S1182 first.** Then his publish + the one detached line in the installer's head. **Undo:** `bash /root/deploy/repo/deploy_kits/S1183_CALL_NOTHING_CAME/undo_s1183.sh`.

Walk 9/9 (oracle: the flow's Late = the duty's ids), control 5/9 red, rehearsal on a made-up root.
