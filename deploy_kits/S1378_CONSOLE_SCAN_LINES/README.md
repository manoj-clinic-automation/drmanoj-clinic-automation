# S1378_CONSOLE_SCAN_LINES (the parent, S716, 15-Dec-2026)
1. **His console** (`/finance/console`): the Scan App's three doors -- `/scanapp/stationery/api/console`, `/scanapp/procroom/api/console`,
   `/finance/slips/film/order/api/console` (`{ok, lines:[{level, text, url}]}`) -- are read by his own browser at opening, refresh, return and
   every 2 minutes. A `flag` line goes into Needs you (above the older lines and above his two bottom lines) and is counted in the section and
   the top bar; an `info` line goes under Scans & papers. Each opens its own page. A door that does not answer is said in one grey line.
   Why in the browser: the doors write when read (they settle orders), and the console's reading is made on a read-only copy.
2. **His Today tile** (portal): the same flags are added to 'waiting for you', so the tile and the console say one number.
3. **The lab staff's homes** (Sukhveer, Ranjit): 'N print baaki . M OK baaki' from NK's S1376 `counts.pending` / `counts.to_ok`, opening
   `to_ok_url`. Without NK's count the card is as before. staff_home.py was read whole before this change (drift was at 5).
Files made on the box from the live bytes (make_s1378.py). No data, no cron.
Proof: walk_s1378.py 10/10 (control 3/10) . walk_s1378_js.js 14/14 (jsdom, offline; control 2/14) . rehearsal.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1378_CONSOLE_SCAN_LINES/install_S1378_CONSOLE_SCAN_LINES.sh
