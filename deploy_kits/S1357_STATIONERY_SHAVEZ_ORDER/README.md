# S1357_STATIONERY_SHAVEZ_ORDER — kit S1357 · Scan App session 711 · 15-Dec-2026

**What it is.** His words 08:16–09:16 IST and his **FINAL 09:16** on mock-up v8 (canvas `WqiLTYFAqp3btu5QHHM8Xg`: IssueLaptop · OrderLaptop · VerifyLaptop + the console note).

**The change.** `/root/assetapp/stationery.py` 9fec5884 (S1356) → TO: ONE appended block (`block_s1357.py`), rebuilt on the box from its own bytes (`make_s1357.py`), and a data step (`step_s1357.py`).

1. **The issue screen** (`/scanapp/stationery/diya`, while `stationery.page_on` is ON; laptop first): one table — *Regular stationery* (Issue − n + and Order) and *Printed & numbered* (Order only, tracked by use; numbered items in books left — 400 a slip book, 100 a booking / receipt book; the Lab's booking slip and receipt book are issued in the NK Pathology system). Stock-nil items listed (Order only). Right side: Issue (who, ONE Save — S585's own post) and the Order list (**Order banao**).
2. **The order page** `/scanapp/stationery/order/<id>`: Order · Came · Still to come, the message, the steps — send (the reception phone through Sanjeevni's door, or Copy / Print) · the order came: reception's scanned challan / bill waits here to be checked · the order closes itself when the scanned papers bring everything (a manual close for a refusal).
3. **The check** `/scanapp/stationery/check/<paper>`: S674's own form for that paper (correct the item or quantity, a new item right there, Clinic / NK), S674's own Save → back to the order with "Order updated".
4. **Orders for Shavez** (the demand order page, Keep, Close, 1–3) while **`stationery.order_on`** is ON — left OFF; on his Switches card as *Stationery orders for Shavez*. The owner always.
5. **Physio slips** read from Bhati's physiotherapy register (`finance.db` `physio_session`, READ ONLY — the parent's table, a PLANNED line on the board). Data step: the Physio slip's reader set; the running book **3801–4200** entered.
6. **His command console**: `GET /scanapp/stationery/api/console` (owner) — order made not sent · sent, waiting · SHORT · received in full today · scans to check · stock nil — each with its page. The parent places the lines on his console.

The owner sees the new screens in English; Shavez in Roman Hinglish. The owner's page: Issue buttons only on regular rows; numbered rows in books left.

**Proof.** `walk_s1357_app.py` on the real app with made-up rows: kit 18/18; control (the S1356 file) 13 red. `jsdom_s1357.js` on the rendered pages: 12/12. Rehearsal on a made-up root: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift.

**Install (one line on the server):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1357kit && \cp -rp /root/deploy/repo/deploy_kits/S1357_STATIONERY_SHAVEZ_ORDER /tmp/s1357kit && : > /root/deploy/S1357_install.log && (setsid nohup bash /tmp/s1357kit/install_S1357_STATIONERY_SHAVEZ_ORDER.sh > /root/deploy/S1357_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1357_install.log)
```
**Undo:** `bash /tmp/s1357kit/undo_s1357.sh` (the file and the data step back), or switch "Stationery orders for Shavez" OFF.
