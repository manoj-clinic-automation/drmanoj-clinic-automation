# S1180_SHORT_LIST_RECENT — the order list's "Came short" shows the current ones; old settled shorts fold away

**Sanjeevni session 652 · 07-Dec-2026 · his 18:29 IST: "why old orders such as lanzol junior clutter the pages".**

Shavez's order list (`/finance/porders/s454/track`) put every order that ever came short since 12-Oct under **Came short** — 30 on the 07-Dec copy, most of them long settled (re-ordered, dropped). L.K. Drug House's 02-11 LANZOL JUNIOR (4 of 56 came, re-ordered 04-11) was one.

**What changes** (one block at the end of `finance/order_track_page.py`, 1358ad32 → TO; behind the `book.pages` word `track`, already on): **Came short** keeps an order only while a medicine of it is still awaited, or it was placed on/after the date 7 days back (calendar date — the same under any server clock). The older settled ones fold into **"Older, settled (N)"** at the end of the same section (Hindi on the staff's view: "Purane, nipat chuke"), their cards unchanged, each order once. The tile and the section count the current ones. Nothing else on the page moves. Off, a stale book or any fault: as before. No setting changed.

**On the 07-Dec copy:** Came short 30 → 7 (orders 136 138 140 142 149 150 154); 23 folded, LANZOL among them.

**Proof.** `walk_s1180.py` 12/12 (English and the staff's view; under IST and under UTC): the list = the live list cut by the rule (oracle), the tile = its count, the folded ones = the rest, every short order once on the page, the page outside the section byte-identical, 'track' off = the live file, a forced fault = the live section. Control on the live file 4/12 red; mutant (70 days) killed. Rehearsal 8/8 on a live-shaped root (dry . install . again . undo . red at 4, 5 and after placing).

**Install** (one line, on the server; keeps running if the window closes):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1180kit && \cp -rp /root/deploy/repo/deploy_kits/S1180_SHORT_LIST_RECENT /tmp/s1180kit && : > /root/deploy/S1180_install.log && (setsid nohup bash /tmp/s1180kit/install_S1180_SHORT_LIST_RECENT.sh > /root/deploy/S1180_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1180_install.log)
```
Undo: `bash /root/deploy/repo/deploy_kits/S1180_SHORT_LIST_RECENT/undo_s1180.sh`.
