# S1356_STATIONERY_PAGE — kit S1356 · Scan App session 711 · 15-Dec-2026

**What it is.** His issue (tracker kkqi, 15-Dec 06:12 IST): *"stationary page is too long and issue links are hidden, adhoc issue is cumbersome, page needs a revamp."* Mock-up v3 (canvas `WqiLTYFAqp3btu5QHHM8Xg`), his edits 07:14 (diya → issue, shelf → stock, cheez → item) and 07:19 (khatam → nil, "and then build").

**The change.** `/root/assetapp/stationery.py` 53aaeb25 → 9fec5884: ONE appended block (`block_s1356.py`), inserted before the file's `__main__` line, rebuilt on the box from its own bytes (`make_s1356.py`). No data step, no new table, no new route.

- **The owner's page `/scanapp/stationery`**: four buttons (Issue something · Monthly sets · Received · Demand order); four boxes (to order · the monthly count · Variety unpaid · the statement); ONE stock list with tabs (All · Numbered · Printed · Regular · Lab stock · Needs a look) and an Issue button on each row with stock; four folds, shut: This month · Variety Stationers · Received and new prints · Settings. Each fold holds the old page's own part, its template cut from the old template (each cut counted once at import; a failed cut or any fault → the old page). `?view=old` = the old page, always.
- **The issue screen `/scanapp/stationery/diya`** (while `stationery.many` is ON too — it is ON live): "Stationery issue" — Kisko issue kiya?, Item dhoondo, only items in stock ("Stock nil (n)" for the rest), the items that place got most in 180 days first, a tap adds one, − / + in the basket, ONE Save to S585's own post (`/stationery/diya/many`, unchanged). `?item=<id>` starts the basket. "purana screen" (`?one=1`) as before.

**The switch.** `stationery.page_on` — absent = OFF = everything exactly as before. The installer leaves it OFF. It is on his Switches card as **New stationery page** (Stock & procedure room).

**Proof.** Walk on the real app with made-up rows `walk_s1356_app.py`: kit 17/17 green; control (the old file) 9 red (W2–W8, W10, W11), A0/W1/W9/W12 green by design. `jsdom_s1356.js` on the pages the walk rendered: 15/15 (tabs, folds opening on a return anchor, the basket, place ordering, search, `?item`, Save stopped without a place). Rehearsal on a made-up root: dry · red at [4/5] · install · again · undo · reinstall · drift.

**Install (one line on the server):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1356kit && \cp -rp /root/deploy/repo/deploy_kits/S1356_STATIONERY_PAGE /tmp/s1356kit && : > /root/deploy/S1356_install.log && (setsid nohup bash /tmp/s1356kit/install_S1356_STATIONERY_PAGE.sh > /root/deploy/S1356_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1356_install.log)
```
**Undo:** `bash /tmp/s1356kit/undo_s1356.sh` (or switch "New stationery page" OFF — the first way back).
