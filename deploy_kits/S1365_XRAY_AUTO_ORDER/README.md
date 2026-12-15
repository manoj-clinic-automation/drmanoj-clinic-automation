# S1365_XRAY_AUTO_ORDER — kit S1365 · Scan App session 711 · 15-Dec-2026 (the parent's X-ray module: a PLANNED line on the board)

**What it is.** His **'Build' 12:07 IST** on the X-ray mock-up v5 (canvas `GdvJuByneS8KAXPteykjVG`) and his words 11:45–12:06: 1 box per size needed; fully automatic orders with reminders and alerts to him and Shavez; a WhatsApp to Awdhesh from the reception phone when the Jugnu order goes out.

**The change.**
- `finance/xray_order.py` **NEW** — each run (cron every 30 minutes, 08:00–20:30 IST): a size xray_film calls *due* (its own `size_state`) with no open order gets an order of **1 box**, sent from the reception phone (Sanjeevni's server door `reception_phone_queue.queue`, kind `xray_film`, caller `xray_order`) to the films supplier on the Contacts list; Awdhesh (Contacts role *X-ray technician*) told. Film bills (xray_film's own copy of the Scan App's bills) are given to the oldest open order; when the boxes reach the order it closes by itself — Awdhesh, the owner and Shavez told. Reminders once a day: no bill 3 days after sending (owner + Shavez); a bill not checked by evening (Shavez); an order that could not go (owner). The order page `/finance/slips/film/order/<id>` (owner, Shavez): what went out, Send again / Copy, the bill check (size + boxes into xray_film's `xf_bill_size` / `xf_bill_qty`), close as refused. His X-rays page: the film card shows the order's state instead of the WhatsApp link, plus its envelope line (from the Scan App's `/scanapp/stationery/api/envelopes`, read in his browser); two cards on Today (his settings, who hears what). Shavez's morning film count page shows the order's state. Console door `/finance/slips/film/order/api/console` (owner).
- `finance/xray_film.py` bec8b871 → TO: ONE appended block — the guarded mount of xray_order (rebuilt on the box from its own bytes).
- **Data step** (`step_s1365.py`): Sanjeevni's lists `supplier_msg.local_kinds` += `xray_film`, `supplier_msg.local_callers` += `xray_order`; the tables `xo_order`, `xo_alloc`, `xo_note`.
- **crontab:** one line tagged `# S1365_XRAY_AUTO_ORDER`.
- **Switch:** *Automatic X-ray film orders* on his Switches card (registered by S1364) — OFF at install. `touch /root/finance/_off/S1365_OFF` stops the runs.

**Proof.** `walk_s1365.py` on the box's real X-ray modules (a small Flask app, made-up finance.db and assets.db; phones as stub files): kit 20/20; control (the box's files) 19 red. Rehearsal on a made-up root: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift.

**Install (one line on the server, after S1364):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1365kit && \cp -rp /root/deploy/repo/deploy_kits/S1365_XRAY_AUTO_ORDER /tmp/s1365kit && : > /root/deploy/S1365_install.log && (setsid nohup bash /tmp/s1365kit/install_S1365_XRAY_AUTO_ORDER.sh > /root/deploy/S1365_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1365_install.log)
```
**Undo:** `bash /tmp/s1365kit/undo_s1365.sh`.
