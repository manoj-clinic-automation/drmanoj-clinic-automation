#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reg_look.py -- S1572: the backlog on a COPY of the live lab.db (SQLite's backup; the live file is never written), the old lab_register.py beside the new.
Prints counts and totals only -- no patient.
  python3 -B reg_look.py <folder with the new lab_register.py> <folder with the live lab_*.py> <lab dir> <scratch>  -> 'LOOK ok; ...' last."""
import json
import os
import sqlite3
import subprocess
import sys
import time

if len(sys.argv) > 1 and sys.argv[1] == "--one":
    code, live, db = sys.argv[2:5]
    os.environ.update(LAB_HOME=os.path.dirname(db), LAB_DB=db, LAB_DTH_DB=os.path.join(os.path.dirname(db), "none.db"))
    sys.path[:0] = [code, live]
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {}
    sys.modules["finance_app"] = fa
    import lab_register as R
    assert os.path.dirname(os.path.abspath(R.__file__)) == os.path.abspath(code)
    import lab_dthpay as P
    import lab_journey as J
    c = J.con(db)
    P.ensure(c)
    t0 = time.time()
    rows = R.load(c)
    took = time.time() - t0
    t0 = time.time()
    pl = R.pool(c, rows)
    left_ = [r for r in rows if r["stage"] == "slip"]
    paid = 0
    for r in rows:
        paid += sum(1 for e in R.choices(pl, r) if e.get("paid"))
    for r in left_[:20]:
        R.slip_card(c, pl, r, True)
    page = time.time() - t0
    b = R._w_left(R._w_cases(P.cases))(c)
    pd = P.paid(c)
    b = [r for r in b if not r["xl"] and r["key"] not in pd]
    c.close()
    print("ONE " + json.dumps({"rows": dict((str(r["id"]), [r["stage"], r["lab"], r["use"][0]]) for r in rows), "took": took, "page": page, "paid": paid,
                               "recv": [len(b), sum(float(r["ours"] or 0) for r in b)]}))
    sys.exit(0)

NEW, LIVE, LAB, SCR = [os.path.abspath(x) for x in sys.argv[1:5]]
os.makedirs(SCR, exist_ok=True)
db = os.path.join(SCR, "lab.db")
try:
    s = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, "lab.db"), uri=True, timeout=30)
    d = sqlite3.connect(db)
    s.backup(d); d.close(); s.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD the copy: %s" % ex); sys.exit(1)


def one(code):
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.abspath(__file__), "--one", code, LIVE, db], capture_output=True, text=True, timeout=500)
    x = [y for y in p.stdout.splitlines() if y.startswith("ONE ")]
    if p.returncode or not x:
        raise RuntimeError((p.stderr or p.stdout)[-300:].replace("\n", " "))
    return json.loads(x[-1][4:])
try:
    o, n = one(LIVE), one(NEW)
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD %s: %s" % (type(ex).__name__, ex)); sys.exit(1)
moves, lab_ch = {}, 0
for k, (st, lab, use) in n["rows"].items():
    w = o["rows"].get(k)
    if not w:
        continue
    if w[0] != st:
        moves["%s->%s" % (w[0], st)] = moves.get("%s->%s" % (w[0], st), 0) + 1
    if (w[1] or 0) != (lab or 0):
        lab_ch += 1
if set(o["rows"]) != set(n["rows"]):
    print("LOOK BAD the cases are not the same set: %d old, %d new" % (len(o["rows"]), len(n["rows"]))); sys.exit(1)
if n["page"] > 15 or n["took"] > 12:
    print("LOOK BAD the list takes %.1f s, the cards %.1f s" % (n["took"], n["page"])); sys.exit(1)
if n["recv"][1] < 0.7 * o["recv"][1]:
    print("LOOK BAD the receivable would fall from %.0f to %.0f: more than was expected, to be looked at first" % (o["recv"][1], n["recv"][1])); sys.exit(1)
print("LOOK ok; cases %d; paid lines now marked on the cards %d; Labmate figure changed in %d; stage moved: %s; receivable %d cases %.0f -> %d cases %.0f; list %.1f s, cards %.1f s" % (
    len(n["rows"]), n["paid"], lab_ch, ", ".join("%s %d" % x for x in sorted(moves.items())) or "none", o["recv"][0], o["recv"][1], n["recv"][0], n["recv"][1], n["took"], n["page"]))
