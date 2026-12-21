#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1526.py <code dir> <old code dir> <copy of finance.db> -- S1526_PURCHASE_RETURN_NAME, on its own copy; sends nothing.
His name 'Purchase return' on /finance/porders/s454/credit, its button and its row (STAFF_HOME_CHECKLIST C12); no 'credit note' left there;
the field names credit / url_credit kept. One purchase return awaiting its paper is made on the copy, so the row is drawn. The old file fails."""
import os, shutil, sqlite3, subprocess, sys
N = 7
CHILD = r'''
import os, sys, re, sqlite3
RES = []
def ok(code, name, good, why=""):
    RES.append(bool(good)); print("%s %s %s%s" % ("ok " if good else "RED", code, name, "" if good else "  -- " + str(why)[:300])); sys.stdout.flush()
import finance_app as FA
import porders_s454 as S
app = FA.app; app.testing = True
U = {"u": {"user": "shivani", "role": "maker", "roles": ["maker"], "name": "shivani"}}
FA.current_user = lambda *a, **k: U["u"]
cl = app.test_client()
c = sqlite3.connect(os.environ["FINANCE_DB"]); c.row_factory = sqlite3.Row
n = S._s1413_n(c)
if not n:                                                      # one return awaiting its paper, on the copy only
    S._s1413_n = lambda con: 1
    S.credit_lines = lambda con: [dict(rno="R-9999", marg_no="9999", vendor="WALK DEALER", date="2026-12-20", amount_p=-11600, intake="/finance/porders/s454/scan")]
r = cl.get("/finance/porders/s454/credit"); t = r.get_data(as_text=True)
ok("W1", "the page opens (%d awaiting)" % (n or 1), r.status_code == 200 and "Traceback" not in t, r.status_code)
ok("W2", "its title reads Purchase return", "<title>Purchase return" in t or ">Purchase return<" in t, re.findall(r"<title>[^<]*", t)[:1])
ok("W3", "its button reads 'Purchase return scan karein'", "Purchase return scan karein" in t, "")
ok("W4", "no 'credit note' left on the page", "credit note" not in t.lower(), re.findall(r".{30}credit note.{20}", t, re.I)[:2])
r2 = cl.get("/finance/porders"); h = r2.get_data(as_text=True)
ok("W5", "the order home opens and says no 'credit note'", r2.status_code == 200 and "Traceback" not in h and "credit note" not in h.lower(),
   re.findall(r".{30}credit note.{20}", h, re.I)[:2] or r2.status_code)
ok("W6", "in English too", S.L(True, "r_credit") == "Purchase return" and S.L(True, "credit_scan") == "Scan the purchase return", (S.L(True, "r_credit"), S.L(True, "credit_scan")))
import inspect
src = inspect.getsource(S)
ok("W7", "the field names credit and url_credit kept", "url_credit=P + \"/s454/credit\"" in src and "credit=None" in src, "")
print("WALK %d/%d" % (sum(RES), len(RES)))
'''


def main():
    code, old, db = [os.path.abspath(x) for x in sys.argv[1:4]]
    w = os.path.join(os.path.dirname(db), "s1526_walk_%d" % os.getpid())
    shutil.rmtree(w, ignore_errors=True); os.makedirs(w)
    try:
        p = os.path.join(w, "w.db")
        s = sqlite3.connect("file:%s?mode=ro" % db, uri=True); d = sqlite3.connect(p); s.backup(d); s.close(); d.close()
        env = dict(os.environ, FINANCE_DB=p, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=":".join([code, os.environ.get("PYTHONPATH", "")]),
                   ORDER_PUSH_STUB=os.path.join(w, "push.txt"), OWNER_NOTICE_STUB=os.path.join(w, "note.txt"))
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", CHILD], cwd=code, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=600)
        lines = [l for l in r.stdout.splitlines() if l[:3] in ("ok ", "RED") or "Traceback" in l or "Error" in l[:40]]
        for l in lines:
            print(l)
        if "Traceback" in r.stdout:
            print("\n".join(r.stdout.splitlines()[-6:]))
        print("WALK %d/%d" % (sum(1 for l in lines if l.startswith("ok ")), N))
    finally:
        shutil.rmtree(w, ignore_errors=True)


if __name__ == "__main__":
    main()
