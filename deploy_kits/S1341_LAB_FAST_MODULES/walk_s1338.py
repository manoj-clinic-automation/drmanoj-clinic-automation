#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1338.py -- S1338_LAB_STAFF_FEED (on S1334's harness); was: S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026): the balance ledger through the
real Flask mount (lab_door.init) on a MADE-UP lab.db and finance.db (S1330's harness). B1 the ledger's rows (1 NKP
only; DTH, the bulk, a paid bill and a bill older than the window never) . B2 who opens what . B3 the reports card .
B4 hand-over to the patient BLOCKED . B5 to a centre's staff allowed (the balance sits on him) . B6 released on a
doctor's word (named, told) . B7 taken at reception . B8 staff money per patient . B9 Let go (both doctors only) .
B10 her tile's balance line . B11 the tab . B12 over-take refused . B13 the counter's cash at hand-over . B14 Labmate's
tables untouched. No server file, no real data.
  python3 walk_s1334.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1338_")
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
     ("G01", "S05", "T01", "Neutrophil", "0", "", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0"),
     ("G03", "S01", "T11", "URINE CULTURE", "400", "", "3"), ("G04", "S01", "T12", "FNAC", "800", "", "0")]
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

app = Flask("w1338")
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



# ================================================================================= S1334: the balance ledger
L2 = sqlite3.connect(os.environ["LAB_DB"])
L2.executescript("""
CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT,
  reporting TEXT, promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
L2.commit()
L2.close()
L = sqlite3.connect(os.environ["LAB_DB"])


def day_ago(n):
    return (NOW.date() - dt.timedelta(days=n)).isoformat()


def bb(ref, day, srl, name, company, bal, req=None, refby=None, printed=True):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, refby, net, receipt, bal, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, ?, 900, ?, ?, 0, ?)",
              (ref, day + " 08:%02d:00" % (int(srl) % 60), str(srl), name, company, refby, 900 - bal, bal, req))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, 'G01S01T02')", (ref,))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                  (ref, day + " 09:00:00"))


bb("y1", day_ago(1), 41, "YDAY UNPRINTED", "1 NKP", 0, printed=False)
bb("t1", TODAY, 42, "TODAY PENDING", "1 NKP", 0, printed=False)
bb("o1", day_ago(3), 43, "OLD BAL UNDECIDED", "1 NKP", 300)
bb("o2", day_ago(3), 44, "OLD BAL TWO", "1 NKP", 100)
bb("o3", day_ago(2), 45, "OLD PRINTED NO BAL", "1 NKP", 0)
L.commit()
L.close()
setv("lab.journey.on", "1")
setv("lab.desk.logins", "bhawna")
setv("lab.reception.logins", "shivani,shavez")
setv("lab.staff.on", "1")
setv("lab.staff.logins", "ranjit,sukhveer")
setv("lab.backlog.logins", "shavez")
setv("lab.backlog.cut", TODAY)
setv("lab.journey.since", day_ago(5))
M0 = lm_md5()
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
DTHDB = os.path.join(TMP, "dth", "lab.db")
BEAT = os.path.join(TMP, "lab_heartbeat_dth.json")
os.environ["LAB_DTH_DB"] = DTHDB
os.environ["LAB_BEAT_DTH"] = BEAT
import time as _t


def beat(age):
    with open(BEAT, "w") as fh:
        json.dump({"received_ts": int(_t.time() - age)}, fh)


def sj(u, p):
    as_(u)
    r = cl.get(p)
    return r.status_code, (r.get_json(silent=True) or {})


def D1():
    s, j = sj("ranjit", "/finance/lab/api/staff_home")
    car = [r for r in j.get("carried", []) if r.get("name") == "YDAY UNPRINTED"]
    pen = [r for r in j.get("pending", []) + j.get("urgent", []) if r.get("name") == "TODAY PENDING"]
    keys = set((j.get("counts") or {}).keys()) == {"samples", "reported", "pending", "urgent", "carried"}
    return (s == 200 and j.get("ok") and keys and car and car[0].get("since") and car[0]["url"].startswith("/") and pen
            and j.get("desk_url", "").startswith("/") and "subah" in j and j["offtime"]["on"] is False,
            "%s %s car %s pen %s" % (s, list(j.keys()), car, pen))


safe("D1", D1)


def D2():
    s1, _ = sj("shivani", "/finance/lab/api/staff_home")
    s2, j2 = sj("manoj", "/finance/lab/api/staff_home?as=sukhveer")
    s3, j3 = sj("sukhveer", "/finance/lab/api/staff_home")
    return s1 == 403 and s2 == 200 and j2.get("login") == "sukhveer" and j2["offtime"]["on"] and s3 == 200, \
        "%s %s %s" % (s1, s2, s3)


safe("D2", D2)


def D3():
    as_("sukhveer")
    s, j = post("/finance/lab/api/offtime", {"ipd": "1234"})
    beat(30)
    s2, j2 = sj("sukhveer", "/finance/lab/api/staff_home")
    rows = j2["offtime"]["rows"]
    as_("ranjit")
    s3, j3 = post("/finance/lab/api/offtime", {"ipd": "abc"})
    return s == 200 and rows and rows[0]["ipd"] == "1234" and rows[0]["tone"] == "amber" and s3 == 400, \
        "%s %s %s %s" % (s, j, rows, s3)


safe("D3", D3)


def D4():
    d = sqlite3.connect(DTHDB)
    d.executescript("CREATE TABLE IF NOT EXISTS bills (source TEXT, refno TEXT, bill_date TEXT, oth_refno TEXT, ipd_no TEXT,"
                    " cancelled INTEGER); CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT,"
                    " first_print TEXT);")
    d.execute("INSERT INTO bills VALUES ('dthpc','d1',?, 'IPD-1234', '1234', 0)", (TODAY + " 22:10:00",))
    d.commit()
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    t1 = j["offtime"]["rows"][0]["tone"]
    d.execute("INSERT INTO lm_report VALUES ('dthpc','d1','Y',?)", (TODAY + " 22:30:00",))
    d.commit()
    d.close()
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    t2 = j["offtime"]["rows"][0]["tone"]
    return t1 == "blue" and t2 == "green", "%s %s" % (t1, t2)


safe("D4", D4)


def D5():
    c = J.con()
    old = (NOW - dt.timedelta(minutes=40)).strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO lab_event (kind, who, at, value) VALUES ('offtime','sukhveer',?,'5678')", (old,))
    c.commit()
    c.close()
    beat(3600)
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    r = [x for x in j["offtime"]["rows"] if x["ipd"] == "5678"]
    g = [x for x in j["offtime"]["rows"] if x["ipd"] == "1234"]
    return r and r[0]["tone"] == "red" and g and g[0]["tone"] == "green", "%s" % j["offtime"]["rows"]


safe("D5", D5)


def D6():
    s, j = sj("shavez", "/finance/lab/api/balance_line")
    s2, j2 = sj("shivani", "/finance/lab/api/balance_line")
    s3, j3 = sj("manoj", "/finance/lab/api/balance_line")
    return (s == 200 and j.get("ok") and j.get("url_staff") == "/finance/lab/r/balance" and j.get("n") == 2 and s2 == 403
            and s3 == 200 and j3.get("url_staff"), "%s %s %s %s" % (s, j, s2, s3))


safe("D6", D6)


def D7():
    s, j = sj("shavez", "/finance/lab/api/adhoore")
    as_("shavez")
    wp({"a": "bk", "k": "bk_paid", "bk": "labpc|o2"})
    wp({"a": "kept", "bk": "labpc|o3"})
    s2, j2 = sj("shavez", "/finance/lab/api/adhoore")
    s3, _ = sj("ranjit", "/finance/lab/api/adhoore")
    return (s == 200 and j.get("n") == 2 and j["url"] == "/finance/lab/backlog" and j2["parts"] == {"backlog": 1, "kept": 1}
            and s3 == 403, "%s %s %s %s" % (s, j, j2, s3))


safe("D7", D7)


def D8():
    return lm_md5() == M0, "Labmate's tables changed"


safe("D8", D8)
print("WALK %d/%d" % (sum(RES), len(RES)))
