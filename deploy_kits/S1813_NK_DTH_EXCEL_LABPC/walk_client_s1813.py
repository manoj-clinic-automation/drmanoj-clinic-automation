# -*- coding: utf-8 -*-
"""walk_client_s1813.py -- dth_excel.py on a Windows PC, in a scratch folder, with a made-up server. Run on manojz before the job is sent."""
import base64
import os
import shutil
import stat
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "labpc"))
sys.dont_write_bytecode = True
import dth_excel as X  # noqa: E402

D = tempfile.mkdtemp(prefix="s1813_")
X.DIR, X.STATE, X.LOG = os.path.join(D, "SYS (READ ONLY)"), os.path.join(D, "st.json"), os.path.join(D, "log")
X.desktop = lambda: D
X.STAFF = os.path.join(D, "STAFF")
os.makedirs(os.path.join(X.STAFF, "2026-27"))
open(os.path.join(X.STAFF, "2026-27", X.TEMPLATE), "wb").write(b"blank")
SRV = {"data": b"one", "tag": "t1", "m": "2027-01", "file": "JAN SYSTEM.xlsx", "seen": []}


class Agent:
    @staticmethod
    def load_config():
        return {}

    @staticmethod
    def _post_signed(cfg, url, kind, body, timeout=0, max_answer=0):
        import json
        j = json.loads(body)
        SRV["seen"].append(j)
        if SRV.get("down"):
            return None, None, "no net"
        t = None if j["have"].get(SRV["m"]) == SRV["tag"] else base64.b64encode(SRV["data"]).decode()
        return 200, {"ok": True, "months": [{"m": SRV["m"], "dir": "2026-27", "file": SRV["file"], "tag": SRV["tag"], "b64": t}], "staff": SRV.get("staff")}, None


R = []


def ok(n, v):
    R.append(bool(v))
    print("GREEN" if v else "RED  ", n)


F = os.path.join(X.DIR, "2026-27", "JAN SYSTEM.xlsx")
L = X.named(F)
rd = lambda p: open(p, "rb").read()  # noqa: E731
ro = lambda p: not os.stat(p).st_mode & stat.S_IWRITE  # noqa: E731
ok("first run: the file, read-only, the shortcut, and the server told", X.run(Agent) == 0 and rd(F) == b"one" and ro(F) and os.path.isfile(L) and SRV["seen"][-1]["state"]["there"] == "yes")
n = len(SRV["seen"])
ok("nothing changed: one question, no write", X.run(Agent) == 0 and len(SRV["seen"]) == n + 1 and SRV["seen"][-1]["have"] == {"2027-01": "t1"})
SRV.update(data=b"two", tag="t2")
ok("a newer one replaces it, read-only again", X.run(Agent) == 0 and rd(F) == b"two" and ro(F))
os.chmod(F, stat.S_IWRITE)
open(F, "wb").write(b"typed in")
ok("somebody changed it: put back", X.run(Agent) == 0 and rd(F) == b"two" and ro(F))
os.chmod(F, stat.S_IWRITE)
os.remove(F)
os.remove(L)
ok("deleted, and the shortcut: both put back", X.run(Agent) == 0 and rd(F) == b"two" and os.path.isfile(L))
SRV.update(data=b"three", tag="t3")
h = open(F, "rb")
a = X.run(Agent)
ok("open in Excel: left as it is, said so", a == 0 and rd(F) == b"two" and "open in Excel" in SRV["seen"][-1]["state"]["note"])
h.close()
ok("closed: the newer one, the note gone", X.run(Agent) == 0 and rd(F) == b"three" and SRV["seen"][-1]["state"]["note"] == "")
SRV["down"] = 1
ok("no net: everything stays", X.run(Agent) == 1 and rd(F) == b"three")
SRV.update(down=0, m="2027-02", file="FEB SYSTEM.xlsx", data=b"feb", tag="f1")
G = F.replace("JAN", "FEB")
ok("a new month: its file, January stays, its own shortcut", X.run(Agent) == 0 and rd(G) == b"feb" and rd(F) == b"three" and b"FEB" in rd(X.named(G)) and os.path.isfile(L))
S = lambda d, m: dict(m=m, dir=d, file="DTH PATHOLOGY STATEMENT %s %s.xlsx" % ({"01": "JAN", "02": "FEB", "04": "APR"}[m[5:]], m[:4]))  # noqa: E731
P1, P2, P4 = (os.path.join(X.STAFF, *x) for x in (("2026-27", "DTH PATHOLOGY STATEMENT JAN 2027.xlsx"), ("2026-27", "DTH PATHOLOGY STATEMENT FEB 2027.xlsx"), ("2027-28", "DTH PATHOLOGY STATEMENT APR 2027.xlsx")))
SRV["staff"] = S("2026-27", "2027-01")
ok("the staff's blank from their template, writable, its shortcut", X.run(Agent) == 0 and rd(P1) == b"blank" and not ro(P1) and b"JAN 2027.xlsx" in rd(X.named(P1)))
os.remove(X.named(P1))
ok("both are named as the staff name theirs", os.path.basename(X.named(P1)) == "DTH PATHOLOGY STATEMENT JAN 2027 - Shortcut.lnk" and X.named("a/X JAN 2027 SYSTEM.xlsx").endswith("X JAN 2027 SYSTEM - Shortcut.lnk"))
ok("the staff's shortcut deleted: put back", X.run(Agent) == 0 and os.path.isfile(X.named(P1)))
open(P1, "wb").write(b"typed")
a = X.run(Agent)
os.remove(X.STATE)
ok("what they typed is never touched, even with the program's memory gone", a == 0 and X.run(Agent) == 0 and rd(P1) == b"typed")
open(os.path.join(X.STAFF, "2026-27", "dth feb 27.xlsx"), "wb").write(b"own")
SRV["staff"] = S("2026-27", "2027-02")
ok("a month they began under another name: no second file", X.run(Agent) == 0 and not os.path.exists(P2) and b"dth feb 27.xlsx" in rd(X.named("dth feb 27.xlsx")))
SRV["staff"] = S("2027-28", "2027-04")
ok("April: the new year's folder, from the old year's template", X.run(Agent) == 0 and rd(P4) == b"blank")
os.remove(P4)
ok("they took their file away: not made again", X.run(Agent) == 0 and not os.path.exists(P4))
SRV["staff"] = None
ok("switched off: only the system's file", X.run(Agent) == 0)
for p in (F, G):
    os.chmod(p, stat.S_IWRITE)
shutil.rmtree(D, ignore_errors=True)
print("WALK %d/%d" % (sum(R), len(R)))