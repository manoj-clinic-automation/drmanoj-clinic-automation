# S1172_DARPAN_TAB_ON_BOOK — Darpan's order tab and reception's "none came" button read the order book

**Sanjeevni session 649 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (SJ-7 K4c-c part (b)) · S646_SJ7_PLAN kit 5, his "go" 14:55 IST.**

Darpan's order tab still drew order state from `order_track.light_all` raw: his one line ("dd-mm ke order: …", `darpan_line`), each order's arrived/ordered word (`yesterday_state`), his open-line questions (`order_d1053._olines`) and the sent record (`order_d1053.sent_record`, also on reception's card); and reception's "none of this order came" button (`order_flow.rec_act` do=`oosrow`) marked lines out of stock from the same raw rows — while the order list, the flow, the late lists and the messages (S1160–S1170) read the book.

**What changes** (one block at the end of each file, behind a new `book.pages` word **`dtab`**; off, a stale book or any fault: raw, as before):
- `finance/order_track.py` 7084ca6e → d7ee352e: `_s1172_rows` (light_all re-read through `order_track_book.rows`); `darpan_line` (its own text, one line changed) and `yesterday_state` read it.
- `finance/order_d1053.py` ae7d21a8 → 28dd7ce9: its `order_track` gives `_s1172_rows` as `light_all`; every other name the module's own.
- `finance/order_flow.py` 78934f05 → 2e9720f0: the `oosrow` branch (its own text, one line changed) reads `_s1172_rows` — a line the book reads came, dropped or ordered again is never marked.

**On the 07-Dec copy, side by side:** Darpan's line for 03-12 "1 supplier late — Bass Pharma" → "2 late — Gunina, Kedar"; 02-12 "saara maal aa gaya ✓" → "1 dawa nahi aayi"; 30-11 Ravi no longer late. Orders 145 and 152 arrived → ordered (nothing came by the book) and back on the sent record. The button on Ravi 141 marks nothing ("koi dawa baaki nahi"); on Shivaaz 142 it marks ARSEODEO only. Questions unchanged.

**Proof.** `walk_s1172.py` 8/8 — off = the live files; on = an oracle (the live files fed the book's rows); a stale or failing book = the live files under the same; reception's other buttons untouched. Control 2/8 red; mutant (the button on raw rows) killed. Rehearsal on a made-up root.

**Install** (one line, on the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1172kit && \cp -rp /root/deploy/repo/deploy_kits/S1172_DARPAN_TAB_ON_BOOK /tmp/s1172kit && bash /tmp/s1172kit/install_S1172_DARPAN_TAB_ON_BOOK.sh
```
**Undo:** `bash /root/deploy/repo/deploy_kits/S1172_DARPAN_TAB_ON_BOOK/undo_s1172.sh` ('dtab' out, the three files back).
