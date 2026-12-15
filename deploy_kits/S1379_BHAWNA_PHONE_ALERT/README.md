# S1379_BHAWNA_PHONE_ALERT (the parent, S716, 15-Dec-2026)
NK's S1376 sends the urgent-sample alert to the lab desk's login too (Dr Bhawna; his word 17:34 to NK), but /portal/push/diag showed no phone
of hers joined, and she had no way to join one: S1373's bar is for `lab.staff.logins` only.
1. `portal_push.py`: the desk's logins (setting `lab.desk.logins`, else bhawna -- NK's own rule) get S1373's bar, in English; `status` says
   `desk`. Once ONE phone of hers is joined, no other screen of hers asks. The lab staff's Hindi bar is unchanged (S1373's two walks 9/9, 9/9).
2. `bhawna_home.py`: her home loads the bar's script, and a home left open renews itself once when the version moves (F-2211's rest).
Files made on the box from the live bytes (make_s1379.py). No data, no cron. Off: /root/portal/_off/S1379. Who is on: /portal/push/diag (owner).
Proof: walk_s1379.py 9/9 (control 2/9) . walk_s1379_js.js 11/11 (jsdom, offline) . rehearsal.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1379_BHAWNA_PHONE_ALERT/install_S1379_BHAWNA_PHONE_ALERT.sh
