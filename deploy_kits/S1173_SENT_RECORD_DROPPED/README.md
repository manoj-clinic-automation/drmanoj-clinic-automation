# S1173_SENT_RECORD_DROPPED — the sent record leaves out an order the book reads dropped

**Sanjeevni session 649 · 07-Dec-2026 · follow-up to S1172 (seen in its live install output, 15:03 IST).**

With `dtab` on (S1172), the sent record — Darpan's tab and reception's card, "sent, goods not come" — listed two old orders, **Bass 145** and **Gunina 152**, whose every line the order book reads settled (dropped, or ordered again on a newer order). Nothing came on them, so they read "not arrived" — yet nothing on them is awaited. Darpan's one line already leaves such orders out (its 'dropped' rule).

**What changes.** One block at the end of `finance/order_d1053.py` (28dd7ce9 → 846723dd): with `dtab` on, `sent_record` leaves out a row the book re-read whose key is 'dropped' (every line settled) — its own text, one condition added. A raw row (a stale or failing book) is never left out; with `dtab` off: as before. No setting changes.

**Proof.** `walk_s1173.py` 5/5 on the 07-Dec copy — off = the live files; on = S1172's sent record minus exactly the book's dropped orders (on the copy 134, 141, 145), everything else of S1172 unchanged; a stale or failing book = S1172 under the same. Control 1/5 red; the first build (which also dropped raw rows) was caught red by A3/A4. Rehearsal on a made-up root.

**Install** (one line, on the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1173kit && \cp -rp /root/deploy/repo/deploy_kits/S1173_SENT_RECORD_DROPPED /tmp/s1173kit && bash /tmp/s1173kit/install_S1173_SENT_RECORD_DROPPED.sh
```
**Undo:** `bash /root/deploy/repo/deploy_kits/S1173_SENT_RECORD_DROPPED/undo_s1173.sh`
