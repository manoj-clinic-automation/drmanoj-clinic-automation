# S1381_LAB_SARAN_START — NK Pathology, session 709, 15-Dec-2026

His word 18:27: **Saran from September** (F-2181).

| what | from | to |
|---|---|---|
| `/root/finance/lab_centre.py` | 6d9706e2 (S1350) | 3b25b5d3 — the account's first month is the setting `lab.saran.start` (YYYY-MM); 2026-09 when the setting is absent or wrong. Months before it are not shown or carried (Jan–Aug); the statement refuses an earlier month. Saran's older bills stay the centre's (off the patient lists), as before. |
| setting (finance.db, NK's own) | — | `lab.saran.start = 2026-09` |

Walk `walk_s1381` 6/6 (the old file 2/6); mutants m1–m4 each red; every earlier lab walk green on the new files (S1376 + S1377 included). Undo: `undo_s1381.sh`.

One server line:
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1381kit && \cp -rp /root/deploy/repo/deploy_kits/S1381_LAB_SARAN_START /tmp/s1381kit && : > /root/deploy/S1381_install.log && (setsid nohup bash /tmp/s1381kit/install_S1381_LAB_SARAN_START.sh >> /root/deploy/S1381_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1381_install.log
```
