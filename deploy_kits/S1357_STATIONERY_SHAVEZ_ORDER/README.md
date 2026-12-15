# S1357_STATIONERY_SHAVEZ_ORDER — kit S1357 · Scan App session 711 · 15-Dec-2026

**What it is.** His word 08:16 IST, after S1356 went live: *"Shavez should also see the 0 stock items. He should be able to build new orders also."*

**The change.** `/root/assetapp/stationery.py` 9fec5884 (S1356) → b698f669: ONE appended block (`block_s1357.py`), rebuilt on the box from its own bytes (`make_s1357.py`). No data step, no new table, no new route.

- **Shavez's issue screen** (S1356's, while `stationery.page_on` is ON): the items with no stock are listed below the ones in stock — greyed, "stock nil", not tapped for an issue — with **Order banao ›** beside them and beside the title, for whoever may make an order.
- **The demand order** (S1215's page `/stationery/order`, its Keep — Copy / Print / Send — and Close): the owner always; Shavez (manager) while **`stationery.order_on`** is ON. His back link goes to the issue screen. The reception login never.

**The switch.** `stationery.order_on` — absent = OFF = the owner only, as before. The installer leaves it OFF. On his Switches card as **Demand orders for Shavez** (Stock & procedure room).

**Proof.** `walk_s1357_app.py` on the real app with made-up rows: kit 10/10; control (the S1356 file) 6 red (V1 V3 V4 V5 V7 V8). jsdom on the rendered screen: a stock-nil row adds nothing to the basket; an item tap still does; two Order banao links. Rehearsal on a made-up root: dry · red at [4/5] · install · again · undo · reinstall · drift.

**Install (one line on the server):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1357kit && \cp -rp /root/deploy/repo/deploy_kits/S1357_STATIONERY_SHAVEZ_ORDER /tmp/s1357kit && : > /root/deploy/S1357_install.log && (setsid nohup bash /tmp/s1357kit/install_S1357_STATIONERY_SHAVEZ_ORDER.sh > /root/deploy/S1357_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1357_install.log)
```
**Undo:** `bash /tmp/s1357kit/undo_s1357.sh` (or switch "Demand orders for Shavez" OFF).
