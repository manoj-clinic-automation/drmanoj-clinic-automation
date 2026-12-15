# S1354_LAB_HOME_TAPS (the parent, S710, 15-Dec-2026)
- Dr Bhawna's lab card: NK's Alerts block (NK S1348's `alerts` in /finance/lab/api/bhawna_home): 'Alerts . N . M red', red first,
  up to five rows (title . time . text), a row with a url opens it, 'Open all alerts ->' (/finance/lab/alerts).
- Sukhveer's DTH off-time rows: a row with NK's url (/finance/lab/offtime/do?e=N) opens it on tap; tones as before.
- F-2180: NK's /finance/lab/api/staff_home takes ~11 s (read 15-Dec 07:0x); the lab card now says the list is coming and fills
  when the route answers. The speed itself is NK's (told).
Needs S1353. Files: bhawna_home.py 280ec631 -> TO; staff_home.py 02842843 -> TO. No data, no cron; clinic-finance restarted.
Proof offline: walk_s1354.py 6/6 (control 3/6); browser walk walk_s1354_js.js 3/3 (jsdom); S1353 16/16, S1332 13/14 (S6),
S1321 19/21 (W4 W6b), S1326 5/5, S1331 8/9 (W6) on the new files.

**The one line (VPS), with S1355:**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1354_LAB_HOME_TAPS/install_S1354_LAB_HOME_TAPS.sh && bash /root/deploy/repo/deploy_kits/S1355_SHAVEZ_PART2/install_S1355_SHAVEZ_PART2.sh
