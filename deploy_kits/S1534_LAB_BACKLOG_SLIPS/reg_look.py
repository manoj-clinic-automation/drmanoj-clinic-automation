#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reg_look.py -- S1534: the backlog's rows by stage on a COPY of the live lab.db (SQLite's backup; the live file is never written).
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
    import lab_dthpay as P
    import lab_discharge as LD
    import lab_journey as J
    c = J.con(db)
    P.ensure(c)
    n = R.counts(R.load(c))
    fx = R.fixes(c)
    a, b = P.left(c), R._w_left(P.left)(c)
    w = R._w_cases(P.cases)(c)
    p = {"fy": "all", "scheme": "both", "from": "", "to": "", "notpaid": False, "q": "", "tab": "reg"}
    x, y = LD.load(LD.lab_con(db), p)["tiles"], LD.load(R._w_con(LD.lab_con)(db), p)["tiles"]
    same = len(a) == len(b) and [r["ours"] for r in w] == [r["ours"] for r in P.cases(c)] and (x["n"], x["amount"], x["unpaid_amount"]) == (y["n"], y["amount"], y["unpaid_amount"])
    c.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD %s: %s" % (type(ex).__name__, ex)); sys.exit(1)
if not fx and not same:
    print("LOOK BAD the receivable or the discharge register changes with no decision made"); sys.exit(1)
print("LOOK ok; unpaid discharged rows %d: at NK %d, at DTH %d, to decide %d, settled without work %d; decisions so far %d; receivable and discharge register %s" % (
    n["all"], n["slip"], n["reg"], n["boss"], n["auto"], len(fx), "the same as before" if same else "with the decisions"))
