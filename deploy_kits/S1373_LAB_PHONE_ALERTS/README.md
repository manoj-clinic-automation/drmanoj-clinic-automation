# S1373_LAB_PHONE_ALERTS (the parent, S715, 15-Dec-2026)
The owner, 16:56: the lab staff's phone alerts on, by default if possible. A phone asks its owner's "Allow" once and no server can press it;
so: one bar with one button on the home of every login in NK's `lab.staff.logins` (today sukhveer, ranjit, sandeep, surendra, vikky) until it
is on. After that the bar never shows, and each opening of the home joins the phone again by itself. Blocked phones are told how to allow.
Files made on the box from the live bytes (make_s1373.py): /root/portal/portal_push.py, /root/finance/staff_home.py. Needs S1369.
Who is on: `/portal/push/diag` from the owner's login (counts per login). Off: /root/portal/_off/S1373.
Proof: walk_s1373.py 9/9 (control 2/9); walk_s1373_js.js 9/9 (jsdom); S1369 19/19 on the new staff_home.py; rehearsal.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1373_LAB_PHONE_ALERTS/install_S1373_LAB_PHONE_ALERTS.sh
