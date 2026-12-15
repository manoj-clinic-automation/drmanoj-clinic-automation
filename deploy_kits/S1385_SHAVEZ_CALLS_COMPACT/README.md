# S1385_SHAVEZ_CALLS_COMPACT (the parent, S716, 15-Dec-2026)
His 18:47: the Call Console section on Shavez's home is too spread out on the phone; the contents are fine; WhatsApp in one line, opened there only.
1. Open on arrival: today's missed calls only, each in three short lines with Call back beside them (a line 136 px -> 63 px tall at 390 px).
2. EVERY WhatsApp (today's and before) under one line 'WhatsApp . aaj N . pichhle din M baaki'; opened in place: one compact row per chat (who, the
   wait, number and time, the words in two lines -- a tap shows them whole -- Reply, Call). Today's first.
3. The earlier days' missed calls under one line of their own, by day. Each line stays as he left it when the page refreshes itself.
The words and figures are S1382's. One file, made on the box from its live bytes (make_s1385.py). No data, no cron.
Proof: walk_s1385.py 7/7 (control 2/7) . walk_s1385_js.js 14/14 (jsdom, offline) . pictures at 360, 390 and 1280 px, no sideways scroll . rehearsal.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1385_SHAVEZ_CALLS_COMPACT/install_S1385_SHAVEZ_CALLS_COMPACT.sh
