# S1713_REVENUE_TODAY_AND_LINK — two small fixes after S1712 went live (the parent, S812, 29-Dec-2026)

Read live from his login at 15:5x after his 'Done' (15:50) on S1712: the page called **today** (29-Dec) *"evening off"* — the morning's patients were in, the evening's still to come.

- `/root/finance/clinic_revenue.py` d3bfb84e → TO_PINS: a shift off is judged only on a day before today.
- `/root/finance/month_read.py` ec464ce9 → TO_PINS: the console's month view, *Clinic — Docterz* head, gains a link **revenue page** to `https://followup.dr-manoj.in/finance/clinic/revenue?m=<the month>` (before *day revenue* and *flags*).

Install (phone): `publish S1713` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1713_REVENUE_TODAY_AND_LINK/install_S1713_REVENUE_TODAY_AND_LINK.sh`
About a minute; restarts clinic-finance once. Undo: `bash /root/deploy/repo/deploy_kits/S1713_REVENUE_TODAY_AND_LINK/undo_s1713.sh`.

**Proof (offline, the 29-Dec copy, in the device VM):** `walk_s1713.py` 14/14 on the new files (S1712's twelve checks kept; W13 today with a morning only is not a shift off; W14 the month view's clinic head links to the page). Control (the S1712 files): W13, W14 red. Rehearsal on a made-up root: install, ALREADY INSTALLED, undo, forced reds at [4/5] and [5/5] put back, drift stopped at [2/5] (caught a mistyped pin of this kit's own, fixed before placing).

**check: none** — the page's doors are read by the 05:45 login walk as before.
