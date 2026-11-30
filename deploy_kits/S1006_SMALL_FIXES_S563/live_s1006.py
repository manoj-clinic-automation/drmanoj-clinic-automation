#!/usr/bin/env python3
"""live_s1006.py -- S1006's check on a COPY of the live database and the box's own web-server config (read only). Counts only.
    python3 live_s1006.py <code dir holding the TO laid over the live files flat> <db> <scratch dir>"""
import os
import shutil
import sqlite3
import sys
import tempfile

SRC, LIVE, SCR = (os.path.abspath(x) for x in sys.argv[1:4])
T = tempfile.mkdtemp(prefix="l1006.", dir=SCR)
os.chmod(T, 0o700)
CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*"))
DB = os.path.join(T, "copy.db")
s = sqlite3.connect("file:%s?mode=ro" % LIVE, uri=True)
d = sqlite3.connect(DB)
s.backup(d)
s.close()
d.close()
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, CODE)
P = F = 0
OUT = []


def chk(name, ok, why=""):
    global P, F
    P, F = (P + 1, F) if ok else (P, F + 1)
    OUT.append(("PASS  " if ok else "FAIL  ") + name + ("" if ok or not why else "  -- " + str(why)[:200]))


from flask import Flask, g                                  # noqa: E402
import slip_log as SL                                       # noqa: E402
import slip_adjust as SA                                    # noqa: E402
import owner_sheets as OS                                   # noqa: E402
import clinic_lists as CLS                                  # noqa: E402
import cert_land as CLD                                     # noqa: E402
app = Flask("l1006")


def db():
    c = getattr(g, "_c", None)
    if c is None:
        c = sqlite3.connect(DB)
        c.row_factory = sqlite3.Row
        g._c = c
    return c


req = lambda *r, unit="slips": ({"user": "manoj", "role": "staff", "roles": ["checker"]}, None)
SL.init(app, db, req, None)
OS.init(app, db, lambda *r, unit="clinic": ({"user": "manoj", "roles": ["checker"]}, None), None)
CLS.init(app, db, req, None)
cl = app.test_client()
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
SL.ensure(c)
SA.ensure(c)
allp = c.execute("SELECT COUNT(*) FROM slip_adjust WHERE state='pending'").fetchone()[0]
voidp = c.execute("SELECT COUNT(*) FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE a.state='pending' AND s.state='void'").fetchone()[0]
n = len(SA.pending(c))
chk("L1 the approval list = pending entries less those on void slips", n == allp - voidp, (n, allp, voidp))
ok = 0
months = [r[0] for r in c.execute("SELECT DISTINCT substr(day,1,7) FROM slip_adjust ORDER BY 1 DESC LIMIT 3")]
for ym in months:
    h = cl.get("/finance/slips/discounts?m=" + ym)
    ok += h.status_code == 200
chk("L2 the month page draws for the last %d months" % len(months), ok == len(months), ok)
for path in ("/finance/clinic/sheets?kind=xray", "/finance/clinic/sheets?kind=proc", "/finance/slips/lists/proc"):
    h = cl.get(path)
    chk("L3 %s draws (200)" % path, h.status_code == 200, h.status_code)
lsws = getattr(CLD, "LSWS", "")
conf = os.path.join(lsws, "conf", "httpd_config.conf")
if os.path.isfile(conf):
    st = CLD.sites() if hasattr(CLD, "sites") else []
    errs, own, ssl = 0, 0, 0
    for x in st:
        try:
            own += CLD.vh_root(x) != "/home/" + x
            ssl += all(CLD.vhost_files(x))
        except Exception:                                   # noqa: BLE001
            errs += 1
    chk("L4 the web server's own config: %d sites read, 0 errors" % len(st), len(st) >= 1 and errs == 0, (len(st), errs))
    OUT.append("LIVE1006-cert %d sites, %d with their own vhRoot, %d with both cert files named" % (len(st), own, ssl))
else:
    OUT.append("LIVE1006-cert no web-server config here (read on the box only)")
import code_bundle as CB                                    # noqa: E402
cd = os.environ.get("S1006_CERT_DOCTOR", "/root/deploy/cert_doctor.py")
chk("L5 code_bundle names root/deploy/cert_doctor.py", "root/deploy/cert_doctor.py" in CB.DEPLOY_ALLOW)
if os.path.isfile(cd):
    chk("L6 cert_doctor.py passes the bundle's own secret scan (it will be carried, not dropped)", not CB.has_secret_literal(cd))
else:
    OUT.append("LIVE1006-bundle no %s here (checked on the box only)" % cd)
print("\n".join(OUT))
print("LIVE1006 pending %d (void %d), approval list %d . %d months drawn" % (allp, voidp, n, len(months)))
print("LIVE S1006: %d PASS, %d FAIL" % (P, F))
shutil.rmtree(T, ignore_errors=True)
