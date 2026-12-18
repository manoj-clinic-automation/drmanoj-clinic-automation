#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1311.py -- S1311_LAB_PAGES_LIVE (NK Pathology, session 701): every lab page refreshes itself on a change. The
setup is walk_s1304's. Walks the kit's lab_door.py + lab_collect.py through the real Flask mount (lab_door.init) on
a MADE-UP lab.db (Labmate's bills in the live shape: group headers, subgroups and members on bill_tests -- F-2157 --
req_no, ipd_no, company) and a made-up finance.db (settings only). No server file, no real data; every phone number
is built at run time (the number gate). Labmate's tables proven unchanged.
  python3 walk_s1304.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1311_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:400]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()
PH = "9" + "8" + "7" * 4 + "4412"                     # a made-up mobile, built at run time (the number gate)

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"),
                                                       ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa


def setv(k, v):
    if v is None:
        f.execute("DELETE FROM setting WHERE key=?", (k,))
    else:
        f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v))
    f.commit()


L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
""")
T = [("G01", "S01", "T02", "HAEMOGLOBIN", "100", "1", "0"), ("G00", "S01", "T09", "COMPLETE HAEMOGRAM", "550", "", "0"),
     ("G01", "S05", "T01", "Neutrophil", "0", "", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0")]
for i, (g, s, t, d, ch, bk, rd) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": ch, "Reptday": rd, "booked_code": bk,
         "TestNotInUse": "False"})))
L.execute("INSERT INTO lm_master VALUES ('subgroup', 9, ?)", (json.dumps({"Group": "G01", "Tgrpcod": "S05", "Desc": "DLC",
                                                                         "Charge": "0"}),))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])
N = [0]


def bill(srl, name, req=None, ipd=None, company="", codes=("G00", "G00S01T09", "G01S01T02", "G01S05", "G01S05T01")):
    N[0] += 1
    ref = "r%d" % N[0]
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, ipd_no, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, 550, 550, 0, ?, 0, ?)",
              (ref, TODAY + " 07:%02d:00" % N[0], str(srl), name, company, ipd, req))
    for cd in codes:                                    # Labmate's group header, the profile, a test, a subgroup, a member
        L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, cd))
    L.commit()
    return ref


bill(1, "OLD ONE")
L.commit()
L.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_master_meta"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1,2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_journey_web as WEB                                             # noqa: E402

app = Flask("w1311")
lab_door.init(app, lambda: f)
cl = app.test_client()
LC = sys.modules.get("lab_collect")
CAPI = "/finance/lab/c/api"


def as_(u):
    WHO["user"] = u


def get(p):
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(url, body):
    r = cl.post(url, data=json.dumps(body), content_type="application/json")
    try:
        return r.status_code, r.get_json() or {}
    except Exception:                                                      # noqa: BLE001
        return r.status_code, {}


def cp(body):
    return post(CAPI, body)


def wp(body):
    return post(WEB.API, body)


def lc(q, a=()):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(q, a).fetchall()
    finally:
        c.close()


ST = {"m0": lm_md5()}
setv("lab.journey.on", "1")
setv("lab.collect.on", "1")
STAMP = "/finance/lab/c/stamp"
PAGES = [("shivani", "/finance/lab/r"), ("shivani", "/finance/lab/r/reports"), ("shivani", "/finance/lab/r/books"),
         ("ranjit", "/finance/lab/pending"), ("ranjit", "/finance/lab/subah"), ("bhawna", "/finance/lab/desk"),
         ("bhawna", "/finance/lab/desk/ps"), ("manoj", "/finance/lab/check"), ("shivani", "/finance/lab/r/home"),
         ("vikky", "/finance/lab/c"), ("sandeep", "/finance/lab/dth")]


def stamp():
    r = cl.get(STAMP)
    return r.status_code, (r.get_json(silent=True) or {}).get("s")


# ---- L1 the stamp's door: closed unsigned and to a login with no lab page; open to the lab's logins
def l1():
    as_("")
    a = cl.get(STAMP).status_code
    as_("amir")
    b = cl.get(STAMP).status_code
    out = []
    for u in ("manoj", "shivani", "ranjit", "bhawna", "vikky", "sandeep"):
        as_(u)
        out.append(stamp())
    return a == 403 and b == 403 and all(s == 200 and v for s, v in out), "%s %s %s" % (a, b, out)


safe("L1", l1)


# ---- L2 opening every page never moves the stamp (no page reloads itself in a loop)
def l2():
    as_("manoj")
    s0 = stamp()[1]
    codes = []
    for u, p in PAGES:
        as_(u)
        codes.append(cl.get(p).status_code)
    as_("manoj")
    s1 = stamp()[1]
    return s0 == s1 and all(x == 200 for x in codes), "%s -> %s %s" % (s0, s1, codes)


safe("L2", l2)


# ---- L3 a real change moves it: a reception save, a centre's entry, a Labmate copy read, a hand-over
def l3():
    as_("manoj")
    s = [stamp()[1]]
    as_("shivani")
    a = wp({"a": "save", "kind": "lab", "day": TODAY, "lab": "31", "slip": "8231", "cash": "100"})
    as_("manoj")
    s.append(stamp()[1])
    as_("vikky")
    cp({"a": "centre_save", "slip": "7951", "cash": "300"})
    as_("manoj")
    s.append(stamp()[1])
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)")
    c.execute("INSERT OR REPLACE INTO settings VALUES ('last_read', ?)", (TODAY + " 09:00:00 labpc_made_up.zip",))
    c.commit()
    c.close()
    s.append(stamp()[1])
    as_("shivani")
    wp({"a": "handover", "sid": a[1].get("id"), "to": "मरीज़", "time": "10:00", "bal": "cash"})
    as_("manoj")
    s.append(stamp()[1])
    return a[1].get("ok") and len(set(s)) == len(s), str(s)


safe("L3", l3)


# ---- L4 every live page carries the check with today's stamp; the Estimate and the rates page never do
def l4():
    as_("manoj")
    cur = stamp()[1]
    bad = []
    for u, p in PAGES:
        as_(u)
        h = cl.get(p).get_data(as_text=True)
        if not ("laby_" in h and STAMP in h and json.dumps(cur) in h and h.count("laby_") == 1):
            bad.append(p)
    as_("shivani")
    e = cl.get("/finance/lab/r/estimate").get_data(as_text=True)
    as_("manoj")
    m = cl.get("/finance/lab/masters").get_data(as_text=True)
    return not bad and "laby_" not in e and "laby_" not in m, "missing on %s; estimate %s; masters %s" % (
        bad, "laby_" in e, "laby_" in m)


safe("L4", l4)


# ---- L5 the script parses (node when there is one; else brackets and the functions)
def l5():
    src = LC.LIVE_JS.replace("%S%", '"x"').replace("%U%", STAMP).replace("%EV%", "20")
    nj = shutil.which("node") or shutil.which("nodejs")
    if not nj:
        bare = re.sub(r"'[^'\\]*'|\"[^\"\\]*\"", "''", src)
        ok = (all(bare.count(a) == bare.count(b) for a, b in (("(", ")"), ("{", "}"), ("[", "]"))) and
              all(x in src for x in ("function busy()", "function ask()", "function go()")))
        print("      (no node here -- L5 reads the script: brackets balanced, the functions there)")
        return ok, "brackets or functions"
    p = subprocess.run([nj, "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=src, text=True,
                       capture_output=True, timeout=30)
    return p.returncode == 0, p.stderr[-300:]


safe("L5", l5)
safe("L6", lambda: (lm_md5() == ST["m0"], "Labmate's tables changed"))

print("WALK %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
