#!/usr/bin/env python3
"""live_s1208.py <finance dir> <lab.db> -- kit S1208 [5/6]: the reception check's own queries on the LIVE lab.db, read
only -- COUNTS ONLY, never a name or a number. Exit 0 = every line holds."""
import datetime as dt
import os
import sqlite3
import sys

sys.path.insert(0, sys.argv[1])
import lab_reception as R                                                 # noqa: E402

c = sqlite3.connect("file:%s?mode=ro" % sys.argv[2], uri=True, timeout=60)
bad = []
if not R.has_req(c):
    bad.append("bills has no req_no (S1207 not in)")
if not c.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='lab_reception'").fetchone()[0]:
    bad.append("no table lab_reception")
t = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
tot = {"bills": 0, "both": 0, "labmate": 0, "reception": 0, "diff": 0, "none": 0, "waiting": 0}
days = 0
for i in range(14):
    d = (t - dt.timedelta(days=i)).isoformat()
    n, _act = R.day_check(c, d)
    days += 1 if n["bills"] else 0
    for k in tot:
        tot[k] += n[k]
odd = c.execute("SELECT COUNT(*) FROM bills WHERE source='labpc' AND cancelled=0 AND bill_date>=? AND"
                " (srlno IS NULL OR trim(srlno)='' OR CAST(CAST(srlno AS REAL) AS INTEGER) <> CAST(srlno AS REAL))",
                ((t - dt.timedelta(days=14)).isoformat(),)).fetchone()[0]
if days < int(os.environ.get("MIN_DAYS", 5)):
    bad.append("only %d of the last 14 days have lab PC bills" % days)
if odd > int(os.environ.get("ODD_MAX", 2)):
    bad.append("%d lab PC bills with a Lab No. that is not a number" % odd)
print("LIVE last 14 days: days with bills %d . lab PC bills %d . slip in Labmate %d . at reception %d . both same %d . "
      "different %d . none %d . Lab No. not a number %d" % (days, tot["bills"], tot["both"] + tot["labmate"] + tot["diff"],
                                                            tot["reception"] + tot["both"] + tot["diff"], tot["both"],
                                                            tot["diff"], tot["none"], odd))
if bad:
    print("RED " + " . ".join(bad))
    sys.exit(1)
print("GREEN")
