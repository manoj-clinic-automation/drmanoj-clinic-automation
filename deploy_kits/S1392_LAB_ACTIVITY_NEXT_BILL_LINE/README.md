# S1392_LAB_ACTIVITY_NEXT_BILL_LINE — NK Pathology, session 709, 15-Dec-2026

Read from his login after S1391: on a "Booking amount reduced" card, "the change" was read from the next line of the bill even when that was a report line (SR) — its results were shown as tests added and removed.

| what | from | to |
|---|---|---|
| `/root/finance/lab_activity.py` | 45084826 (S1391) | `after()` takes only the next BILL or RECEIPT line (A, M, D, BR, RA, RM, CR, RC, RD) — never a report or print line. |

Walk `walk_s1392` 7/7 (a report line between the BR and the next bill line; the old file red); mutant m1 red; earlier walks green. Undo: `undo_s1392.sh`.

One server line:
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1392kit && \cp -rp /root/deploy/repo/deploy_kits/S1392_LAB_ACTIVITY_NEXT_BILL_LINE /tmp/s1392kit && : > /root/deploy/S1392_install.log && (setsid nohup bash /tmp/s1392kit/install_S1392_LAB_ACTIVITY_NEXT_BILL_LINE.sh >> /root/deploy/S1392_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1392_install.log
```
