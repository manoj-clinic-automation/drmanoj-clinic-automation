#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""day_look.py <folder with the old lab_*.py> <folder with the new ones> <live finance folder> <live lab folder> <scratch> -- S1442.
The day statements since 14-Dec-2026 on a COPY of the live lab.db, with the old file and with the new: prints the days whose cash or UPI
differ, totals only -- never a name or a number. The live databases are only read (mode=ro)."""
import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys

if len(sys.argv) == 6:
    OLD, NEW, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:6])
    os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
    out = []
    for k, d in (("old", OLD), ("new", NEW)):
        p = os.path.join(TMP, k + ".db")
        a = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, "lab.db"), uri=True, timeout=30)
        b = sqlite3.connect(p)
        a.backup(b)
        a.close()
        b.close()
        env = dict(os.environ, LAB_HOME=TMP, LAB_DB=p, LAB_DTH_DB=os.path.join(TMP, "dth", "none.db"), LAB_PUSH_STUB=os.path.join(TMP, "x"),
                   FIN_DB=os.environ.get("FIN_DB", os.path.join(FIN, "finance.db")),
                   LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(LAB, "masters", "masters_sources.json")))
        r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, FIN], env=env, capture_output=True, text=True, timeout=300)
        try:
            out.append(json.loads(r.stdout.strip().splitlines()[-1]))
        except Exception:                                                  # noqa: BLE001
            print("DAYS not read (%s)" % (r.stderr.strip().splitlines() or ["no answer"])[-1][:200])
            sys.exit(1)
        os.remove(p)
    old, new = out
    diff = [d for d in sorted(old) if old[d] != new[d]]
    say = lambda v: "cash %g UPI %g" % tuple(v)                            # noqa: E731
    print("DAYS %d read; a total changed on %d: %s" % (len(old), len(diff), "; ".join(
        "%s %s -> %s" % (d, say(old[d]), say(new[d])) for d in diff) or "none"))
    sys.exit(0)
NEW, FIN = sys.argv[1:3]
sys.path.insert(0, FIN)
sys.path.insert(0, NEW)
f = sqlite3.connect("file:%s?mode=ro" % os.environ["FIN_DB"], uri=True, timeout=10, check_same_thread=False)
import lab_staff as LS                                                     # noqa: E402

LS._fin_db = lambda: f
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402

c, t, res = J.con(), min(dt.date.fromisoformat(J.today()), dt.date(2026, 12, 18)), {}      # S1498: the days before the first approved discount
d = max(dt.date(2026, 12, 14), t - dt.timedelta(days=40))
while d <= t:
    x = W.statement_data(c, d.isoformat())
    res[d.isoformat()] = [x["cash"], x["upi"]]
    d += dt.timedelta(days=1)
c.close()
print(json.dumps(res))
