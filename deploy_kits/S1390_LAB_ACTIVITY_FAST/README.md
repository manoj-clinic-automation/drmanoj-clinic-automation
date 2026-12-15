# S1390_LAB_ACTIVITY_FAST — NK Pathology, session 709, 15-Dec-2026

Read from his login after S1387: the Labmate activity page took 12–20 s (93 waiting lines back to September; S1387 read every day with an open line whole).

| what | from | to |
|---|---|---|
| `/root/finance/lab_activity.py` | 26c7eae4 (S1387) | ded2994b — the still-waiting cards are built line by line from the one read of the log that finds them (`_red_rows`), with one card builder (`_line`) shared with the day view. The same cards, the same order. |

Walk `walk_s1390` 4/4 — the cards equal to reading each day whole (a money cut after print 30 days back included); sixty busy days: page 0.06 s against 2.9 s day by day; the console line and the page agree. The old file red on speed; mutants m2–m3 red; every earlier lab walk green. Undo: `undo_s1390.sh`.

One server line:
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1390kit && \cp -rp /root/deploy/repo/deploy_kits/S1390_LAB_ACTIVITY_FAST /tmp/s1390kit && : > /root/deploy/S1390_install.log && (setsid nohup bash /tmp/s1390kit/install_S1390_LAB_ACTIVITY_FAST.sh >> /root/deploy/S1390_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1390_install.log
```
