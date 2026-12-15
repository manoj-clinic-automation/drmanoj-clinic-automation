# S1387_LAB_DUE_LINE — NK Pathology, session 709, 15-Dec-2026

His word 18:55 and the parent's `parent_S716_nk_due_source` (the sixth source of his Command console).

| what | from | to |
|---|---|---|
| `/root/finance/lab_due.py` | — | NEW. `read()` → `{ok, sources:[{key:'lab', ok, n, note, error}], items:[…]}`. One item only when today's Labmate changes still wait for an OK (red lines of today with no mark from him or Dr Bhawna): "Labmate changes to check today — N", url `/finance/lab/activity`, a count only. Earlier days never counted; Saran Hospital not on the console. lab.db read-only, writes nothing, no Flask, never raises (a fault = the source ok:false). Kept in memory until the log, the marks or the day change. |
| `/root/finance/lab_activity.py` | d1d37bb0 (S1363) | the page's "Still waiting from earlier days" goes back about three months (`WAIT_DAYS` 7 → 90), newest month first, each month folded (the newest open), its days inside. One red rule (`_red_of`) for the page, the pushes and the console line; `red_keys` finds the days with one read of the log. |

Walk `walk_s1387` 8/8 (the old file 1/8); mutants m1–m5 each red; every earlier lab walk green on the new files (`walk_s1363` in its S1387 edition: its old day moved to 100 days back, since 10 days now shows by design). Undo: `undo_s1387.sh`.

One server line:
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1387kit && \cp -rp /root/deploy/repo/deploy_kits/S1387_LAB_DUE_LINE /tmp/s1387kit && : > /root/deploy/S1387_install.log && (setsid nohup bash /tmp/s1387kit/install_S1387_LAB_DUE_LINE.sh >> /root/deploy/S1387_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1387_install.log
```
