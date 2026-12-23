#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lm_look.py <folder with the new lab_labmate.py> <folder with the old (live) lab_*.py> <the live finance folder> <the live lab folder> <scratch> -- S1573:
the For Labmate list on a COPY of the live lab.db (finance.db read only), the old file beside the new. Prints counts only -- no patient. Last line 'LOOK ok; ...'."""
import json
import os
import sqlite3
import subprocess
import sys

if len(sys.argv) > 1 and sys.argv[1] == "--one":
    code, live, fin, db = sys.argv[2:6]
    tmp = os.path.dirname(db)
    os.environ.update(LAB_HOME=tmp, LAB_DB=db, LAB_DTH_DB=os.path.join(tmp, "none.db"), FIN_DB=os.path.join(fin, "finance.db"),
                      LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(os.environ.get("LAB", "/root/labdata"), "masters", "masters_sources.json")))
    sys.path[:0] = [code, live]
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {}
    sys.modules["finance_app"] = fa
    import lab_staff as LS
    f = sqlite3.connect("file:%s?mode=ro" % os.environ["FIN_DB"], uri=True, timeout=10, check_same_thread=False)
    if getattr(LS, "_fin_db", None) is None:
        LS._fin_db = lambda: f
    import lab_labmate as Z
    assert os.path.dirname(os.path.abspath(Z.__file__)) == os.path.abspath(code)
    import lab_journey as J
    c = J.con()
    d = Z.read(c)
    c.close()
    print("ONE " + json.dumps({"rates": [r[0] for r in d["rates"]], "packs": [p["code"] for p in d["packs"]], "add": [e["id"] for e in d["add"]], "more": len(d["more"]), "other": len(d["other"]),
                               "newp": [[q["name"], q["rate"], len(q["tests"]), sum(1 for k, _n in q["tests"] if not k)] for q in d.get("newp") or []], "msg": len(Z.message(d))}))
    sys.exit(0)

NEW, LIVE, FIN, LAB, SCR = [os.path.abspath(x) for x in sys.argv[1:6]]
os.makedirs(SCR, exist_ok=True)
db = os.path.join(SCR, "lab.db")
try:
    s = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, "lab.db"), uri=True, timeout=30)
    d = sqlite3.connect(db)
    s.backup(d); d.close(); s.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD the copy: %s" % ex); sys.exit(1)


def one(code):
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.abspath(__file__), "--one", code, LIVE, FIN, db], capture_output=True, text=True, timeout=500, env=dict(os.environ, LAB=LAB))
    x = [y for y in p.stdout.splitlines() if y.startswith("ONE ")]
    if p.returncode or not x:
        raise RuntimeError((p.stderr or p.stdout)[-300:].replace("\n", " "))
    return json.loads(x[-1][4:])
try:
    o, n = one(LIVE), one(NEW)
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD %s: %s" % (type(ex).__name__, ex)); sys.exit(1)
same = all(o[k] == n[k] for k in ("rates", "packs", "add", "more", "other"))
if not same:
    print("LOOK BAD the rest of the list moved: %s" % dict((k, (o[k] if isinstance(o[k], int) else len(o[k]), n[k] if isinstance(n[k], int) else len(n[k]))) for k in ("rates", "packs", "add", "more", "other"))); sys.exit(1)
print("LOOK ok; rates %d, packages %d, new tests %d as before; new packages to make: %s; message %d -> %d characters" % (
    len(n["rates"]), len(n["packs"]), len(n["add"]), ", ".join("%s Rs %.0f, %d tests%s" % (a, b, t, " (%d with no Labmate entry)" % z if z else "") for a, b, t, z in n["newp"]) or "none", o["msg"], n["msg"]))
