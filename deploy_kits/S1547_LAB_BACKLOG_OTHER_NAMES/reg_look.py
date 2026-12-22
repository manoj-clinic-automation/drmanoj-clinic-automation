#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reg_look.py -- S1547: the backlog on a COPY of the live lab.db (SQLite's backup; the live file is never written).
Prints counts and totals only -- no patient.
  python3 -B reg_look.py <folder with the new lab_register.py> <folder with the live lab_*.py> <lab dir> <scratch>  -> 'LOOK ok; ...' last."""
import os
import sqlite3
import sys
import time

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
    t0 = time.time()
    rows = R.load(c)
    took = time.time() - t0
    n = R.counts(rows)
    how = {}
    for r in rows:
        a = R.agree(r)
        if a:
            how[a[1]] = how.get(a[1], 0) + 1
    aug = [r for r in rows if r["fromst"]]
    ch = [r for r in rows if not R.eq(r["use"][0], r["amount"])]
    fx = R.fixes(c)
    a, b = P.left(c), R._w_left(R._w_cases(P.cases))(c)
    paid = P.paid(c)
    b = [r for r in b if not r["xl"] and r["key"] not in paid]
    p = {"fy": "all", "scheme": "both", "from": "", "to": "", "notpaid": False, "q": "", "tab": "reg"}
    LD.load(R._w_con(LD.lab_con)(db), p)
    t0 = time.time()
    left_ = [r for r in rows if r["stage"] == "slip"]
    pl = R.pool(c, rows)
    shown = sum(len(R.choices(pl, r)) for r in left_)
    for r in left_[:20]:
        R.slip_card(c, pl, r, True)
    page = time.time() - t0
    import lab_correct as LC
    lab_ = len(LC.differ(c))
    tot = lambda xs: sum(float(r["ours"] or 0) for r in xs)                # noqa: E731
    lines = c.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM stmt_lines WHERE sheet='CREDIT' AND date BETWEEN '2023-01-01' AND '2026-12-31'").fetchone()
    c.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD %s: %s" % (type(ex).__name__, ex)); sys.exit(1)
if n["all"] != len(rows) or not lines[0] or len(b) > len(a):
    print("LOOK BAD the statements are not on the server, or the receivable grew: %s lines, %d -> %d cases" % (lines[0], len(a), len(b))); sys.exit(1)
if page > 15:
    print("LOOK BAD the cards take %.1f s" % page); sys.exit(1)
if took > 12:
    print("LOOK BAD the list takes %.1f s" % took); sys.exit(1)
if tot(b) < 0.7 * tot(a):
    print("LOOK BAD the receivable would fall from %.0f to %.0f: more than was expected, to be looked at first" % (tot(a), tot(b))); sys.exit(1)
print("LOOK ok; cases %d (Aug-Dec %d): settled %d (%s), at NK %d (Aug-Dec %d), at DTH %d, marked %d, decided %d; figure changed in %d: %.0f in place of %.0f; receivable %d cases %.0f -> %d cases %.0f; statement lines %d, %s to %s; %.1f s; tests listed on the cards %d, %.1f s; the lab's list %d" % (
    n["all"], len(aug), n["auto"] + n["settled"], ", ".join("%s %d" % x for x in sorted(how.items())), n["slip"], sum(1 for r in aug if r["stage"] == "slip"), n["reg"], n["boss"], n["closed"], len(ch),
    sum(r["use"][0] for r in ch), sum(r["amount"] for r in ch), len(a), tot(a), len(b), tot(b), lines[0], lines[1], lines[2], took, shown, page, lab_))
