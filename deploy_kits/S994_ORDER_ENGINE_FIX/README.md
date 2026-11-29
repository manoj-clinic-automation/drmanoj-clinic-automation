# S994_ORDER_ENGINE_FIX — kit S994 · 29-Nov-2026 · Sanjeevni session 556 · F-1795 · F-1796 · F-1797

**What it fixes.** The system's own order list carried ~30 medicines a day that Darpan never orders (S554_ORDER_EXTRAS_DESIGN v2 FINAL).
One file, `/root/finance/order_rules.py` 21e7cbee → c7e335f3: one line in `plan()` (the carried-short loop) + the S994 block before the
file's last lines. Each fix behind a setting; **order.s994=0 puts every one back as before**. No screen change, no database change (the
setting rows arrive by `ensure()` at the next list, as before).
- **F1** no short-supplied line is added again by the engine (order.engine_carry=0) — the 13-Nov ruling: it waits in the old-line step.
- **F2** the large-sale floor is the 2nd largest day of the window (order.floor_repeat_days=2): one large sale no longer keeps a floor.
  A FIXED line that can wait (two packs or more on the shelf, lasting to the supplier's next order day + lead + safety) and is far past
  its need (cover after > 45 days, or sold on ≤ 3 of 28 days) moves to the vendor's `optional` list — out of the list and the total.
  Never at zero stock, never interim, never a keep-in-stock line. NOT stored or shown yet: kit K-B shows them before any switch-over.
- **F5** (the design's pace change) DROPPED by the proof: a one-day bulk sale out of the rate, and the 7-day boost capped at 150%,
  each cut steady sellers Darpan did order (FLEMCORT 6, TRAMAVIN GEL, PRETOL 8, VINDON). The rate is S644's own.
- **F3** items asked of the doctor, stopped, or no longer printed by Marg (order_s778.hidden) held off plan() and interim_plan() (by the 20-character clip, or by the full name where a live name shares the clip).

**The proof** (03_WORKING_PAPERS\S556\S994\proof, PROOF_S994_final4.txt): the real engine replayed for every day 04–25 Nov, fix
off / on, on the 29-Nov database copy and the 25-Nov spine — the order book AND the shelf figure as of each day (Fable's review found
the first runs used the end-Nov shelf; corrected). Control: the new file switched off makes EXACTLY the old file's list on live shape;
against what was stored on each day 81% item-for-item. On Darpan's five sheets: lines only on the system's list 159 → 107; his lines
missed 48 → 53 — the 5 new are carried lines the engine itself judged covered by the shelf that day (Darpan bought ahead); none other.
A short no longer rides the list by itself: it is listed by its own need when the shelf needs it, or waits in reception's Purane order
box where one was raised (not every short has a box row — Fable's count: 79 of 236 carried line-days). The 4 items dropped at zero
stock: LINVIZ 600 and XGESIC LA (his never-reorder list, which the carry bypassed), SILVEREX-HEAL (no sale in 38 days), VFER 500 (not
in Marg's list). Sum of the counted lists over the 22 days (line-days, not spend) Rs 23.7 lakh → Rs 17.8 lakh; no line added.

**Install:** the one server line in the installer's header (`DRY=1` first runs every gate, the walk and the live-shape check on copies).
**Walk** (`walk_s994.py`, 28 checks, made-up figures; the control on the FROM file goes red). **Live shape** (`live_s994.py`): old vs new
switched off identical, the fix on carries nothing. **Undo:** `bash undo_s994.sh` (the file back), or the switch order.s994=0.
