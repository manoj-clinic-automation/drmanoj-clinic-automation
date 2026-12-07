# S1170_MSGS_ON_BOOK — the dealer-order messages read the order book

**Sanjeevni session 649 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (SJ-7 K4c-c part (a)) · S646_SJ7_PLAN kit 5, his "go ahead" 14:41 IST.**

`order_d1053_msg.py` sends the order-day messages: **D** "maal aaya" to Darpan, **E** "maal late" to Darpan and reception, **G** the 20:00 summary's figures to him and Darpan, and draws the "Arriving" step of his order card. All four read order state from `order_track.light_all` raw — while the order list, the flow, the late lists and the duties (S1160–S1168) already read the order book. So a message could call an order late that the order list has let go (dropped, ordered again), or say "maal aaya" for an order the book reads nothing came on.

**What changes.** One block at the end of `finance/order_d1053_msg.py` (f639a2b5 → 80095cf7): this file is given an `order_track` whose `light_all` re-reads its rows through `order_track_book.rows` (the order list's own reader, S1165) when setting `book.pages` names **`msgs`**; every other name is the module's own. Off, a stale book (> 9 h) or any fault: the raw rows, as before. The words of every message are unchanged.

**On the 07-Dec copy, side by side** (historic messages — each goes once, so only new ones are affected): "maal aaya" — Shivaaz 142 names ARSEODEO missing (not TOLIVANT/OSTOVAXL); Bass 145 and Gunina 152 no "maal aaya" (the book reads nothing came); Gunina 149 OLMETIME not fully come. "Maal late" — Ravi 141 (dropped) and Bass 150 off; Gunina 152 DFO 4X GEL and Kedar 153 TYRO BR on — as the order list and reception's late page say. His card: unchanged.

**Proof.** `walk_s1170.py` 8/8 — off = the live file byte for byte; on = an oracle (the live file fed the book's rows); stale and failing book = the live file; writes nothing; the differences printed. Control 2/8 red; mutant (the 'lists' word instead of 'msgs') killed. Rehearsal on a made-up root.

**Install** (one line, on the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1170kit && \cp -rp /root/deploy/repo/deploy_kits/S1170_MSGS_ON_BOOK /tmp/s1170kit && bash /tmp/s1170kit/install_S1170_MSGS_ON_BOOK.sh
```
[3/6] prints every message difference on today's live copy; [5/6] prints what the next message pass would send, off and on, then sets `msgs`.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1170_MSGS_ON_BOOK/undo_s1170.sh` ('msgs' out, the file back).
