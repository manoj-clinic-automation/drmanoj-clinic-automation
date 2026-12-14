#!/usr/bin/env python3
"""walk_s1333.py <dir holding staff_home.py> -- 'RESULT S1333 n/4'. CONTROL: S1332's staff_home.py -> 2/4 (the two Ranjeet checks red)."""
import datetime as dt, os, sys, tempfile
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
T = tempfile.mkdtemp(prefix="w1333_"); os.environ["CONSOLE_ATT_DIR"] = T
open(os.path.join(T, "att_core.py"), "w").write("import datetime as dt\nMODE={'m':'in'}\n"
 "def compute_day(d):\n f=dt.datetime(2026,12,14,9,4)\n p=[{'name':'Sukhveer','first':f},{'name':'Alisha','first':f}]\n"
 " r={'name':'Ranjeet','first':f}\n if MODE['m']=='in': p.append(r); a=[]\n elif MODE['m']=='out': a=[r]\n else: p.append(r); a=[]; p.append({'name':'Ranjit Kumar','first':f})\n"
 " return {'present':p,'absent':a}\n")
sys.path.insert(0, sys.argv[1]); sys.path.append(T); RES = []
def ok(n, c, w=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(w)[:120]))
try:
    import staff_home as sh, att_core
    d = dt.date(2026, 12, 14)
    a = sh.read_own_att("ranjit", d); ok("A1 Ranjit punched as 'Ranjeet': in 09:04", a.get("inn") is True and a.get("at") == "09:04", a)
    att_core.MODE["m"] = "out"; a = sh.read_own_att("ranjit", d); ok("A2 'Ranjeet' not in yet: abhi nahi", a.get("ok") and a.get("inn") is False, a)
    att_core.MODE["m"] = "two"; a = sh.read_own_att("ranjit", d); ok("A3 two people match: not shown (no guess)", a.get("ok") is False, a)
    a = sh.read_own_att("sukhveer", d); ok("A4 Sukhveer unchanged: in 09:04", a.get("at") == "09:04", a)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, ex)
print("RESULT S1333 %d/%d" % (sum(RES), len(RES)))
