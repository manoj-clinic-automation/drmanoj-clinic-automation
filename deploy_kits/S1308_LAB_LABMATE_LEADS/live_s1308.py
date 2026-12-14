#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1308.py -- S1308 . S1309 . S1310, step [5/6]: on a COPY of the live lab.db -- today's Labmate bills with no
reception entry (now normal), the last 30 days' self-paying bills with no slip that the referring doctor now places at
a centre (per centre), samples taken and not billed, and the reader's last reads (seconds each -- the cost of reading
every 2 minutes). Counts only; nothing written to the live files.
  python3 live_s1308.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok' last, exit 0."""
import datetime as dt
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
COPY = os.path.join(SCR, "lab_copy_s1308.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.environ["LAB_DB"] = COPY
sys.path.insert(0, FIN)
import lab_journey as J                                                    # noqa: E402

c = J.con(COPY)
try:
    t = J.today()
    its = J.items(c, t)
    no_entry = sum(1 for d in its if d["state"] == "no_entry")
    since = (dt.date.fromisoformat(t) - dt.timedelta(days=30)).isoformat()
    per = {}
    n_nkp = 0
    bc = J.cols(c, "bills")
    q = ("SELECT refby, company, req_no FROM bills WHERE source='labpc' AND cancelled=0 AND bill_date>=?"
         if all(x in bc for x in ("refby", "company", "req_no")) else "SELECT NULL, NULL, NULL WHERE 0 AND ?")
    for rb, co, req in c.execute(q, (since,)):
        if (J.norm_num(req) or "").isdigit() or J.SCHEME_RX.search(("%s" % (co or "")).upper()):
            continue
        n_nkp += 1
        f = J.centre_of_ref(rb, co)
        if f:
            per[f] = per.get(f, 0) + 1
    nb = J.not_billed(c, t) if J.has(c, "lab_collect") else []
    reads = c.execute("SELECT read_at, seconds FROM copies WHERE status='read' AND kind='live' ORDER BY read_at DESC"
                      " LIMIT 8").fetchall() if J.has(c, "copies") else []
finally:
    c.close()
os.remove(COPY)
print("   today: %d Labmate bills with no reception entry (normal now) . lead = %s" % (no_entry, J.lead()))
print("   last 30 days: %d self-paying bills with no slip; placed at a centre by the referring doctor: %s" % (
    n_nkp, " . ".join("%s %d" % kv for kv in sorted(per.items())) or "none"))
print("   samples taken and not billed after %d h: %d" % (J.NOT_BILLED_HOURS, len(nb)))
print("   the reader's last reads (IST, seconds): %s" % (" . ".join("%s %ss" % (a[11:16], b) for a, b in reads) or "none"))
print("LIVE ok")
