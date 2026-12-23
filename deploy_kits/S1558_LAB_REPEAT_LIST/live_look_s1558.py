#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_look_s1558.py -- S1558_LAB_REPEAT_LIST: the new list read on a COPY of the live lab.db, the clinic's list read only. COUNTS ONLY: no name, no number is printed.
   python3 -B live_look_s1558.py <to/> <live lab files> <live lab.db> <live finance.db> <scratch>  ->  'LIVE ...' lines, last 'LOOK ok' or 'LOOK RED ...'."""
import os
import sqlite3
import sys
import time

TO, LIVE, LDB, FDB, SCR = [os.path.abspath(x) for x in sys.argv[1:6]]
cp = os.path.join(SCR, "lab_copy.db")
src = sqlite3.connect("file:%s?mode=ro" % LDB, uri=True, timeout=30)
dst = sqlite3.connect(cp)
src.backup(dst)
src.close()
dst.close()
os.environ.update(LAB_DB=cp, LAB_HOME=SCR, FIN_DB=FDB)
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
try:
    import lab_journey as J
    import lab_staff as LS
    import lab_repeat as R
    fin = sqlite3.connect("file:%s?mode=ro" % FDB, uri=True, timeout=30)
    LS._fin_db = lambda: fin
    c = J.con(cp)
    t0 = time.time()
    rows, good = R.gather(c, J.now().date())
    rm = R.reach_map(c)
    t1 = time.time() - t0
    for k, title, *_x in R.TESTS:
        n = dict((w, sum(1 for r in rows[k] if r["w"] == w)) for w, _l in R.WINDOWS)
        print("LIVE %-14s %s  now %d . soon %d . late %d" % (title, "read" if good[k] else "NOT READ WELL", n["now"], n["soon"], n["late"]))
    allnow = [r for k in rows for r in rows[k] if r["w"] == "now"]
    t0 = time.time()
    rc = {}
    for r in allnow:
        x = R.reach(r, rm)[0]
        rc[x] = rc.get(x, 0) + 1
    t2 = time.time() - t0
    print("LIVE due now, can we reach them: yes %d . number, no yes %d . clinic number %d . none %d" % (rc.get("yes", 0), rc.get("no", 0), rc.get("clinic", 0), rc.get("none", 0)))
    print("LIVE read in %.1f s, reach in %.1f s" % (t1, t2))
    c.close()
    fin.close()
    print("LOOK ok" if t1 + t2 < 20 else "LOOK RED slow: %.1f s" % (t1 + t2))
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK RED %s: %s" % (type(ex).__name__, str(ex)[:200]))
finally:
    try:
        os.remove(cp)
    except OSError:
        pass
