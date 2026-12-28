# S1702_SPEED_REACH_PAGES — the parent, S804, 28-Dec-2026

The owner, 28-Dec 07:24: "Next in doctor plan list only. What can be done today? Clubbed maximum." — 07:27 "yes" to three items.

1. **Back strip everywhere, cleaned up.** `home_frame.py`: a page sent straight from a file (`/finance/review` for him — a real "no Back" finding of
   the 28-Dec walk) is read into text so its strip goes in (Dr Bhawna's `/finance/darpan/kal` is Sanjeevni's S1701_KAL_BAR_BACK); a signed-in page that gets a
   strip is never answered "not modified". `login_walk.py`: only a page is judged for a way back — the six findings on
   `/portal/manifest.webmanifest` (not a page) stop.
2. **Speed watch.** New `/root/portal/speed_probe.py`: seven pages (/portal/, /portal/console, /finance/console, /finance/aaj,
   /finance/clinic/day, /finance/lab/b/you, /finance/healthz) opened as the owner (a 120-s cookie it signs itself, GET only, none writes on
   open) every 5 min 08:00–20:55; seconds kept in `/root/finance/logs/speed_probe.json` (two days of runs, 30 days of summaries).
   `doctor_core.py` check **speed**: over 5 s twice in an hour S2; over 2 s three times S3; the probe silent 30 min S3. The 08:00 mail
   prints yesterday's line ("PAGE SPEED (yesterday)").
3. **Staff messages reaching phones.** `ring_common.push_user` counts each login's pushes today — tried, reached a phone, devices that took
   or refused (`/root/portal/push_outcomes.json`; counts and times only). `staff-push` adds: messages to a login today that reached none of
   its phones, 15 minutes on — S2 for reception, Shivani, Alisha, Shavez; S3 for others; the step "press Allow again".

| file | FROM | TO |
|---|---|---|
| /root/portal/home_frame.py | 10de5c26 | d0d5751d |
| /root/portal/login_walk.py | c303328c | a241f154 |
| /root/portal/ring_common.py | ce428b2c | 541d4955 |
| /root/finance/doctor_core.py | 2bfe3c6e | 33e13c91 |
| /root/wa/clinic_health_report.py | ba55ee8e | f9811ce5 |
| /root/portal/speed_probe.py | (new) | cca671b9 |
| root's crontab | — | + `cron_line_in.txt` |

Install (after the publish): `publish S1702`. Proof: walk_s1702 39/39 on the new files, red on the live ones (control); S1700's walk 17/17 and
S1694's 19/19 kept on the new files; rehearsal on a made-up root (dry, install, again, undo, undo again, red at 4 and 5, kill, drift).
Off switches: the probe `/root/finance/_off/S1702_SPEED_OFF`; the strip as before (`S1694_OFF`).
Not changed: walk_s1655 on the live files is 17/21 before and after this kit (an older walk out of step with later login_walk work).
