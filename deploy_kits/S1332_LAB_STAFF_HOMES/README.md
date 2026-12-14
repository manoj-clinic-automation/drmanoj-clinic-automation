# S1332_LAB_STAFF_HOMES (the parent, S704, 14-Dec-2026)
Batch 1 of the lab staff homes (his FINAL 12:49 on M2RCeCApPEmLUaUe96GUxZ rev 10): **Sukhveer** and **Ranjit**.
- Their login opening /portal goes to their own home, /finance/mine (the 'Saare tiles' link keeps the old tile home: /portal?tiles=1).
- Top: name . date . 'Aaj ka kaam . N baaki' (the list's own line door).
- Ranjit: NK lab / Dr Bhatia (/finance/lab/c) / DTH lab (/finance/lab/dth) buttons; 'Subah ki list' card (/finance/lab/subah).
- 'NK lab -- aaj': counts, Kal raat se baaki, Urgent, Baaki (+ N aur) -- from NK's /finance/lab/api/staff_home (until NK builds it, a Lab desk link only).
- Sukhveer: 'DTH off time sample' box (IPD no. + Save -> NK's POST /finance/lab/api/offtime; its lines from NK's JSON) -- shown once NK's route answers; 'Report baaki (clinic)' with its count.
- Row: Meri attendance (own first punch, read from att_core) . Scan Purchase . Forms.
- A fixed green bar with a big 'Home' button on their lab pages, Report baaki and Aaj ka kaam (display only).
- The owner's preview: /finance/mine?as=sukhveer and ?as=ranjit.
Off: /root/finance/_off/S1332 (tile home, no bar). Files: NEW staff_home.py; bhawna_home.py e4434819 -> 280ec631 (hands these logins to staff_home; guarded); portal.py 2687878c -> f6aa5cf2 (one block before __main__).
Proof offline: walk_s1332.py 14/14 (control 5/14); S1321 21/21, S1326 5/5, S1331 8/9 (VERSION only) on the new files; browser walk (jsdom) 11/11 incl. NK's 404 case.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1332_LAB_STAFF_HOMES/install_S1332_LAB_STAFF_HOMES.sh

**Rehearsed** on a made-up root (S1331 in place): dry, red at 4, red at 5 (both put back, staff_home.py taken out), install, again, undo, reinstall, drift (stops at [2/5]).
