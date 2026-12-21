#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reg_look.py -- S1531: the register sheet's rows on a COPY of the live lab.db (SQLite's backup; the live file is never written).
Prints counts only -- no patient, no amount.
  python3 -B reg_look.py <folder with the new lab_register.py> <folder with the live lab_*.py> <lab dir> <scratch>  -> 'LOOK ok; ...' last."""
import os
import sqlite3
import sys

NEW, LIVE, LAB, SCR = [os.path.abspath(x) for x in sys.argv[1:5]]
os.makedirs(SCR, exist_ok=True)
db = os.path.join(SCR, "lab.db")
try:
    s = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, "lab.db"), uri=True, timeout=30)
    d = sqlite3.connect(db)
    s.backup(d); d.close(); s.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD the copy: %s" % ex); sys.exit(1)
os.environ.update(LAB_HOME=SCR, LAB_DB=db, LAB_DTH_DB=os.path.join(SCR, "none.db"))
sys.path[:0] = [NEW, LIVE]
fa = type(sys)("finance_app")
fa.current_user = lambda: {}
sys.modules["finance_app"] = fa
try:
    import lab_register as R
    assert os.path.dirname(os.path.abspath(R.__file__)) == NEW
    import lab_journey as J
    c = J.con(db)
    rows = R.load(c)
    n = R.counts(rows)
    c.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD %s: %s" % (type(ex).__name__, ex)); sys.exit(1)
by = {}
for r in rows:
    if r["st"] in ("left", "no_amount"):
        by[r["fy"]] = by.get(r["fy"], 0) + 1
print("LOOK ok; unpaid discharged rows %d: to answer %d (%s), workbook and lab differ %d, no lab visit %d; answered %d (register differs %d)" % (
    n["all"], n["left"], " . ".join("%s %d" % (k, by[k]) for k in sorted(by)), n["gap"], n["none"], n["done"], n["differs"]))
