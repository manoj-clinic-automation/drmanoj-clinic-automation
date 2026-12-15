# S1382_SHAVEZ_CALL_LINES (the parent, S716, 15-Dec-2026)
**His words.** 18:28: older days' unattended calls show differently from what was planned -- today's calls, and the previous days' calls and
WhatsApps folded. 18:30: "use that exact formatting" of the Call Console, "so that staff sees exactly the same lines".
**Cause (read from the code).** His home drew the first 3 rows of the staff console's Incoming-missed list and the first 2 of its WhatsApp
list; yesterday's carried calls are sorted ahead of today's (S951), so they took the places, and no row said its day.
1. `calls_staff.py`: each Incoming-missed row also carries `day`, `day_h` and `line` -- the pieces of calls_console.needs_you (who, unknown,
   the last three contacts as the console's own icons and times, 'nobody has answered', 'waiting ...', how many missed); each WhatsApp row
   `day`, `day_h` and `card` -- the pieces of calls_console.wa_awaiting's card. Added fields only: the staff console page, its lists, their
   order and the 30/60-minute clock (callback_clock.py reads the same lists) are unchanged.
2. `shavez_home.py`: today's missed calls (newest first, 5 then '+ N aur'), today's WhatsApps (3 then '+ N aur'), then one closed line
   'Pichhle din ke baaki . N missed . M WhatsApp', grouped by day, which stays open once opened. The red count is today's only. The card's own
   second list (S1355's not_back rows) is dropped: the same callers stood twice. Call back / Reply / Call open his console on that list, as before.
   A home left open renews itself once when the version moves (the rest of F-2211).
Files made on the box from the live bytes (make_s1382.py). No data, no cron.
Proof: walk_s1382.py 9/9 (control 3/9): every line compared with the one the Call Console itself makes, on S948/S951's made-up calls .
walk_s1382_js.js 17/17 (jsdom, offline) . walk_s959 79, walk_s951 45 green on the new file . pictures at 1280 and 390 px . rehearsal.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1382_SHAVEZ_CALL_LINES/install_S1382_SHAVEZ_CALL_LINES.sh
