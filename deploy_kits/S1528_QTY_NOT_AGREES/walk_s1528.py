#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1528.py <code dir> <old code dir> <copy of finance.db> -- S1528_QTY_NOT_AGREES (F-2339), on its own copy; sends nothing.
A paired bill line whose scanned quantity differs from Marg's while the money agrees reads 'Scan unclear ... look at the paper', never
'Agrees' (CROCAL 20 / 25). The other verdicts unchanged. The Purchase bills page read on the copy, old beside new: only such lines move.
The old file fails."""
import os, re, shutil, sqlite3, subprocess, sys
N = 9
CHILD = r'''
import os, sys, re, sqlite3, importlib.util
RES = []
def ok(code, name, good, why=""):
    RES.append(bool(good)); print("%s %s %s%s" % ("ok " if good else "RED", code, name, "" if good else "  -- " + str(why)[:300])); sys.stdout.flush()
import bill_lines as BL
class Past:
    def last(self, *a): return None
    def usual_tax(self, *a): return None
    def __getattr__(self, k): return lambda *a, **kw: None
P = Past()
bill = dict(supplier_norm="SHIVAAZ FORMULATIONS", bill_date="2026-11-21", bill_no="W1")
def chk(a, m, gap=None, agree=True):
    try:
        return BL.check(P, bill, a, m, gap, agree)
    except Exception as e:
        return dict(state="error", en=repr(e), kind="")
A = dict(name="CROCAL", pack="10'S", paid=20, amount=1000.0, rate=50.0)
M = dict(name="CROCAL", packing="1*10", paid=25.0, free=0.0, amount=1000.0, rate=40.0, tax=12.0)
c = chk(A, M)
ok("W1", "CROCAL 20 on the paper, 25 in Marg, the money agrees: not 'Agrees' (%s)" % c.get("en", "")[:90], c["state"] == "unsure" and not c["en"].startswith("Agrees"), c)
ok("W2", "it says both quantities and to look at the paper", "20" in c["en"] and "25" in c["en"] and "Look at the paper" in c["en"], c.get("en"))
ok("W3", "it is a doubt of the scan, for Amir in his words", c.get("kind") == "doubt" and c.get("hi") == BL.UNSURE_HI, c)
c = chk(dict(A, amount=1010.0, rate=40.0), M, gap=None, agree=True)
ok("W9", "the same within 2 per cent of money ('no cost' before) is a doubt too, not Agrees", c["state"] == "unsure" and "20" in c["en"], c)
c = chk(dict(A, paid=25), M)
ok("W4", "the same quantity on both sides still reads Agrees", c["state"] == "ok" and c["en"].startswith("Agrees"), c)
c = chk(A, dict(M, amount=1250.0), agree=False)
ok("W5", "a quantity that differs with the money differing is still a fault (Quantity)", c["state"] == "bad" and c["kind"] == "qty", c)
c = chk(dict(A, paid=25), dict(M, paid=20.0, free=5.0))
ok("W6", "free goods inside the bill's quantity still agree", c["state"] == "ok" and "free" in c["en"], c)
# ---- the live shape: every linked bill of the last three months through the Purchase bills page's own reader
import finance_app as FA
import provisional_s781 as PR
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
tot = qd = 0; err = ""
try:
    for (m,) in con.execute("SELECT DISTINCT month FROM purchase_bill WHERE month IS NOT NULL ORDER BY 1 DESC LIMIT 3").fetchall():
        for x in PR.differences(con, m):
            for d in x.get("diffs") or []:
                tot += 1
                qd += 1 if (d.get("kind") == "doubt" and "it reads quantity" in str(d.get("why") or "")) else 0
except Exception as e:
    err = repr(e)
ok("W7", "the Purchase bills page's reader runs over the last three months", not err, err)
print("SHAPE total=%d qty_doubts=%d" % (tot, qd))
print("WALK %d/%d" % (sum(RES), len(RES)))
'''


def main():
    code, old, db = [os.path.abspath(x) for x in sys.argv[1:4]]
    w = os.path.join(os.path.dirname(db), "s1528_walk_%d" % os.getpid())
    shutil.rmtree(w, ignore_errors=True); os.makedirs(w)
    try:
        p = os.path.join(w, "w.db")
        s = sqlite3.connect("file:%s?mode=ro" % db, uri=True); d = sqlite3.connect(p); s.backup(d); s.close(); d.close()
        env = dict(os.environ, FINANCE_DB=p, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=":".join([code, os.environ.get("PYTHONPATH", "")]),
                   ORDER_PUSH_STUB=os.path.join(w, "push.txt"), OWNER_NOTICE_STUB=os.path.join(w, "note.txt"))
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", CHILD], cwd=code, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=600)
        lines = [l for l in r.stdout.splitlines() if l[:3] in ("ok ", "RED") or l.startswith("SHAPE") or "Traceback" in l or "Error" in l[:40]]
        for l in lines:
            print(l)
        if "Traceback" in r.stdout:
            print("\n".join(r.stdout.splitlines()[-6:]))
        n_ok = sum(1 for l in lines if l.startswith("ok "))
        if os.path.realpath(code) != os.path.realpath(old):          # W8: old beside new -- only the quantity doubts are new
            env2 = dict(env, PYTHONPATH=":".join([old, os.environ.get("PYTHONPATH", "")]))
            s2 = sqlite3.connect("file:%s?mode=ro" % db, uri=True); d2 = sqlite3.connect(p); s2.backup(d2); s2.close(); d2.close()
            r2 = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", CHILD], cwd=old, env=env2, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                universal_newlines=True, timeout=600)
            sh = lambda out: [int(v) for v in re.findall(r"^SHAPE total=(\d+) qty_doubts=(\d+)", out, re.M)[-1]] if re.search(r"^SHAPE", out, re.M) else None
            a, b = sh(r.stdout), sh(r2.stdout)
            good = bool(a and b) and a[0] - a[1] == b[0] - b[1] and b[1] == 0
            print("%s W8 old beside new: every other difference the same, %s line(s) newly 'scan unclear' (new %s, old %s)%s"
                  % ("ok " if good else "RED", a[1] if a else "?", a, b, "" if good else "  -- differ"))
            n_ok += 1 if good else 0
        else:
            print("RED W8 old beside new: not run on the old files themselves")
        print("WALK %d/%d" % (n_ok, N))
    finally:
        shutil.rmtree(w, ignore_errors=True)


if __name__ == "__main__":
    main()
