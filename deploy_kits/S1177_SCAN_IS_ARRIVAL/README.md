# S1177_SCAN_IS_ARRIVAL — the bill scan is the arrival; reception's "goods came" tap goes

**Sanjeevni session 651 · 07-Dec-2026 · S646_SJ7_PLAN kit 7 (K4c-e) · mock-up https://claude.ai/artifact/PFUPHDPGxmTvVqrVWtBdDp · his words 16:42 ("only bill nahin aaya shd be sufficient") and 16:54 ("continue with your build as decided").**

- **Reception's strip** (`order_flow.py` 2e9720f0 → TO): an order on the way no longer offers "Maal aa gaya". Its card offers **Bill scan kijiye** (the scan app's pharmacy intake for that dealer) and one small link **Bill nahi aaya?** to the order's own arrival screen. The group's head reads "Raste mein" (no instruction line).
- **The late page** (`porders_s454.py` 0a1cc1ce → TO): each card's "Maal aaya" / "Baaki maal aaya" becomes **Bill scan kijiye**; the top line only says to call. The "Maal aaya?" page's per-order link reads **Bill nahi aaya?** — a short supply is the scanned bill's to show.
- **The order list's late note** (`order_track_page.py` 2cf6ad50 → TO) says to scan the bill.

Goods that come with **no bill** are still recorded on the order's arrival screen, reached from "Bill nahi aaya?" and from her order screen's own button (S1132). No writer, no reader and no count changes — the screens only.

**Proof.** `walk_s1177.py` 8/8 on the 07-Dec copy plus a made-up order on the way — the strip and every late card (both languages) = the live drawing with exactly these changes (an oracle); each file = the live file with one block appended; drawing writes nothing. Control 6/8 red; mutants killed (part orders missed, the wrong group, the head line kept). Rehearsal on a live-shaped root.

**Install** (one line on the server; it keeps running if the window closes, its output also in /root/deploy/S1177_install.log):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1177kit && \cp -rp /root/deploy/repo/deploy_kits/S1177_SCAN_IS_ARRIVAL /tmp/s1177kit && : > /root/deploy/S1177_install.log && (setsid nohup bash /tmp/s1177kit/install_S1177_SCAN_IS_ARRIVAL.sh > /root/deploy/S1177_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1177_install.log)
```

**Undo:** `bash /root/deploy/repo/deploy_kits/S1177_SCAN_IS_ARRIVAL/undo_s1177.sh` (the three files back).
