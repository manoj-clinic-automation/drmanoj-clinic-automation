# S1391_LAB_ACTIVITY_DETAIL — NK Pathology, session 709, 15-Dec-2026

His word 19:48: today's card lacked the tests done, the amount, the discount and what change was done (a "Booking amount reduced" line whose own figures show no change).

| what | from | to |
|---|---|---|
| `/root/finance/lab_activity.py` | ded2994b (S1390) | 45084826 — every red card (today's and the ones still waiting) adds: **Tests on the bill (N)** — all of them; **Money at HH:MM** — charges · discount · bill · received · balance; for a line that shows no change (BR), **The change** — read from the next line of the same bill, or from the bill as Labmate has it now; **Bill now in Labmate**. A fault in these lines leaves the card as before. |

Walk `walk_s1391` 7/7 (the old file 1/7); mutants m1–m3 red; every earlier lab walk green. Undo: `undo_s1391.sh`.

One server line:
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1391kit && \cp -rp /root/deploy/repo/deploy_kits/S1391_LAB_ACTIVITY_DETAIL /tmp/s1391kit && : > /root/deploy/S1391_install.log && (setsid nohup bash /tmp/s1391kit/install_S1391_LAB_ACTIVITY_DETAIL.sh >> /root/deploy/S1391_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1391_install.log
```
