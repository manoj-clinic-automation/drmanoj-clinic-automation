#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(S1342 edition: the strings S1342 renamed -- Payment received, Balance, Old balances page in English)
walk_s1336.py -- S1336_LAB_BALANCE_BACKLOG (on S1334's harness); was: S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026): the balance ledger through the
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
TMP = tempfile.mkdtemp(prefix="w1336_")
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

app = Flask("w1336")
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


bb("y1", day_ago(3), 31, "OLD COUNTER", "1 NKP", 500, req="8203")
bb("y2", day_ago(2), 32, "OLD BHATIA", "1 NKP", 300, req="7502", refby="DR BHATIA")
bb("y3", day_ago(2), 33, "OLD UNPRINTED", "1 NKP", 200, printed=False)
bb("y4", day_ago(1), 34, "OLD NO BALANCE", "1 NKP", 0)
bb("y5", day_ago(3), 35, "OLD UNDECIDED", "1 NKP", 150)
bb("t1", TODAY, 36, "TODAY TAKEN", "1 NKP", 400, req="8204")
bb("t2", TODAY, 37, "TODAY BLOCKED", "1 NKP", 250, req="8205")
L.commit()
L.close()
setv("lab.journey.on", "1")
setv("lab.desk.logins", "bhawna")
setv("lab.reception.logins", "shivani,shavez")
setv("lab.backlog.logins", "shavez")
setv("lab.backlog.cut", TODAY)
setv("lab.journey.since", day_ago(5))
M0 = lm_md5()


def k(x):
    return "labpc|" + x


def led():
    c = J.con()
    try:
        return J.ledger(c)
    finally:
        c.close()


def row(key):
    c = J.con()
    try:
        return J.bal_of(c, key)
    finally:
        c.close()


def C1():
    as_("shivani")
    s, j = wp({"a": "bal_take", "bk": k("t1"), "cash": "400"})
    r = row(k("t1"))
    g = led()
    return s == 200 and r["state"] == "closed" and not g["taken"] and k("t1") not in [x["bkey"] for x in g["open"]], \
        "%s %s %s" % (s, j, r and r["state"])


safe("C1", C1)


def C2():
    out = []
    for u, code in (("shavez", 200), ("shivani", 403), ("bhawna", 200), ("manoj", 200), ("ranjit", 403)):
        as_(u)
        out.append((u, get("/finance/lab/backlog")[0], code))
    setv("lab.backlog.until", day_ago(1))
    J._BKSET["t"] = 0
    as_("shavez")
    late = get("/finance/lab/backlog")[0]
    as_("manoj")
    late_o = get("/finance/lab/backlog")[0]
    setv("lab.backlog.until", None)
    J._BKSET["t"] = 0
    bad = [x for x in out if x[1] != x[2]]
    return not bad and late == 403 and late_o == 200, "%s late %s %s" % (bad, late, late_o)


safe("C2", C2)


def C3():
    as_("shavez")
    s, h = get("/finance/lab/backlog")
    return (s == 200 and "OLD COUNTER" in h and "Payment received" in h and "TODAY BLOCKED" not in h.split("<h2>")[0] and
            h.count("Given ✓ (counted)") >= 3 and "Not printed: 1" in h and ">0 / 4</b>" in h,
            "status %s" % s)


safe("C3", C3)


def C4():
    as_("shavez")
    s, j = wp({"a": "bk", "k": "bk_paid", "bk": k("y1")})
    return s == 200 and row(k("y1"))["state"] == "closed", "%s %s" % (s, j)


safe("C4", C4)


def C5():
    as_("shavez")
    s, j = wp({"a": "bk", "k": "bk_owed", "bk": k("y2"), "staff": "Ranjit"})
    r = row(k("y2"))
    return s == 200 and r["state"] == "open" and r["holder"] == "Ranjit" and r["where"] == "staff", "%s %s %s" % (s, j, r)


safe("C5", C5)


def C6():
    as_("shavez")
    s, j = wp({"a": "bk", "k": "bk_waive", "bk": k("y3")})
    al = lc("SELECT to_whom FROM lab_alert WHERE akey LIKE 'bal|labpc|y3|waive|%' ORDER BY to_whom")
    as_("manoj")
    s2, h = get("/finance/lab/balances")
    ok_page = "Staff says: not to take" in h and "value='Old balance — not to take'" in h
    s3, j3 = wp({"a": "bal_letgo", "bk": k("y3"), "reason": "Old balance — not to take"})
    return (s == 200 and al == [("bhawna",), ("owner",)] and ok_page and s3 == 200 and row(k("y3"))["state"] == "letgo",
            "%s %s %s page %s %s" % (s, j, al, ok_page, s3))


safe("C6", C6)


def C7():
    as_("shavez")
    s, j = wp({"a": "bk", "k": "bk_paid", "bk": k("y2")})
    s2, j2 = wp({"a": "bk", "k": "bk_paid", "bk": k("t2")})
    return s == 200 and row(k("y2"))["state"] == "closed" and s2 == 400, "%s %s %s %s" % (s, j, s2, j2)


safe("C7", C7)


def C8():
    as_("shivani")
    s, h = get(WEB.R + "/reports")
    gone = all(n not in h for n in ("OLD COUNTER", "OLD BHATIA", "OLD NO BALANCE"))
    as_("shavez")
    s2, j2 = wp({"a": "kept", "bk": k("y4")})
    as_("shivani")
    s3, h3 = get(WEB.R + "/reports")
    back = "OLD NO BALANCE" in h3
    as_("shavez")
    s4, j4 = wp({"a": "kept", "bk": k("y4"), "undo": 1})
    as_("shivani")
    s5, h5 = get(WEB.R + "/reports")
    return s == 200 and gone and s2 == 200 and back and s4 == 200 and "OLD NO BALANCE" not in h5, \
        "gone %s back %s again %s" % (gone, back, "OLD NO BALANCE" not in h5)


safe("C8", C8)


def C9():
    as_("shivani")
    s, j = wp({"a": "handover", "bk": k("t2"), "to": "मरीज़"})
    return s == 400 and "Balance" in (j.get("error") or ""), "%s %s" % (s, j)


safe("C9", C9)


def C10():
    as_("manoj")
    s, h = get("/finance/lab/balances")
    return s == 200 and "Report counted as given (before" in h and "/finance/lab/backlog" in h, "status %s" % s


safe("C10", C10)


def C11():
    as_("shavez")
    s, h = get("/finance/lab/r/balance")
    as_("shivani")
    s2, h2 = get("/finance/lab/r/balance")
    return s == 200 and "पुराना Balance — एक बार का काम" in h and s2 == 200 and "पुराना Balance — एक बार का काम" not in h2, \
        "%s %s" % (s, s2)


safe("C11", C11)


def C12():
    return lm_md5() == M0, "Labmate's tables changed"


safe("C12", C12)
print("WALK %d/%d" % (sum(RES), len(RES)))
