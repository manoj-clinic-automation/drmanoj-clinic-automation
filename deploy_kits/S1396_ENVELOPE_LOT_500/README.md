# S1396_ENVELOPE_LOT_500 — kit S1396 · Scan App session 713 · 15-Dec-2026

**What it is.** The owner's word 20:46 IST: *"small xray envelopes 277, large 386, and a lot is 500 envelopes"*. The two counts were saved the same evening from his own login through the page's count form; this kit changes the lot from 250 to 500.

**The change.** `/root/assetapp/stationery.py` 5747310e → TO: ONE appended block (`ENV_PRINT_S1364 = 500`), read by the order's quantity, the + step, "printed N at a time" (his and Shavez's page), the console line and the envelopes door. `/root/finance/xray_order.py` c45b88b2 → TO: one word in the sentence on his X-ray Today card. Both rebuilt on the box (`make_s1396.py`). No data step. The low mark (under a month left) and the film orders are unchanged.

**Proof.** `walk_s1396.py` (S1364's walk, plus the one page and the sentence): kit all green, control (the old files) red. Rehearsal: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift of each file.

**Install (one line on the server):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1396kit && \cp -rp /root/deploy/repo/deploy_kits/S1396_ENVELOPE_LOT_500 /tmp/s1396kit && : > /root/deploy/S1396_install.log && (setsid nohup bash /tmp/s1396kit/install_S1396_ENVELOPE_LOT_500.sh > /root/deploy/S1396_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1396_install.log)
```
**Undo:** `bash /tmp/s1396kit/undo_s1396.sh`
