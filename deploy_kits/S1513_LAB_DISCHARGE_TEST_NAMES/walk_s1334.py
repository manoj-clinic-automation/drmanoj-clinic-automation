#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(S1342 edition: the strings S1342 renamed -- Payment received, Balance, Old balances page in English)
walk_s1334.py (S1336 copy: B7 now expects the taken line CLOSED, his 14:50) -- S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026): the balance ledger through the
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
TMP = tempfile.mkdtemp(prefix="w1334_")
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

app = Flask("w1334")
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


bb("x1", TODAY, 21, "MADE UP COUNTER", "1 NKP", 900, req="8201")
bb("x2", TODAY, 22, "MADE UP BHATIA", "1 NKP", 450, req="7501", refby="DR BHATIA")
bb("x3", TODAY, 23, "MADE UP DTH", "DTH OPD", 500)
bb("x4", day_ago(20), 24, "MADE UP OLD", "1 NKP", 300, printed=False)
bb("x5", day_ago(100), 25, "MADE UP ANCIENT", "1 NKP", 200, printed=False)
bb("x6", TODAY, 8001, "MADE UP BULK", "1 NKP", 100)
bb("x7", TODAY, 26, "MADE UP PAID", "1 NKP", 0)
bb("x8", TODAY, 27, "MADE UP CASH AT DESK", "1 NKP", 200, req="8202")
L.commit()
L.close()
setv("lab.journey.on", "1")
setv("lab.desk.logins", "bhawna")
setv("lab.reception.logins", "shivani")
setv("lab.journey.since", day_ago(5))
M0 = lm_md5()
K = {"x1": "labpc|x1", "x2": "labpc|x2", "x4": "labpc|x4", "x8": "labpc|x8"}


def led():
    c = J.con()
    try:
        return J.ledger(c)
    finally:
        c.close()


def B1():
    g = led()
    keys = sorted(r["bkey"] for r in g["open"])
    want = sorted([K["x1"], K["x2"], K["x4"], K["x8"]])
    return (keys == want and g["n"] == 4 and abs(g["total"] - 1850) < 0.01 and g["old_n"] == 1,
            "keys %s n %s total %s old %s" % (keys, g["n"], g["total"], g["old_n"]))


safe("B1", B1)


def B2():
    out = []
    for u, p, code in (("manoj", "/finance/lab/balances", 200), ("bhawna", "/finance/lab/balances", 200),
                       ("shivani", "/finance/lab/balances", 403), ("ranjit", "/finance/lab/balances", 403),
                       ("shivani", "/finance/lab/r/balance", 200), ("ranjit", "/finance/lab/r/balance", 403),
                       ("manoj", "/finance/lab/api/balance_line", 200), ("shivani", "/finance/lab/api/balance_line", 403)):
        as_(u)
        s, h = get(p)
        out.append((u, p, s, code))
    bad = [x for x in out if x[2] != x[3]]
    as_("manoj")
    s, h = get("/finance/lab/balances")
    as_("shivani")
    s2, h2 = get("/finance/lab/r/balance")
    ok = not bad and "MADE UP COUNTER" in h and "MADE UP DTH" not in h and "MADE UP BULK" not in h and \
        ("Let go" in h or "Write off" in h) and "Payment received" in h2 and "MADE UP OLD" in h2
    return ok, "bad %s" % bad


safe("B2", B2)


def B3():
    as_("shivani")
    s, h = get(WEB.R + "/reports")
    return s == 200 and "बैलेंस पर रिपोर्ट देनी है" in h and "Balance ₹900" in h, "status %s" % s


safe("B3", B3)


def B4():
    as_("shivani")
    s, j = wp({"a": "handover", "bk": K["x1"], "to": "मरीज़"})
    return s == 400 and "Balance" in (j.get("error") or ""), "status %s %s" % (s, j)


safe("B4", B4)


def B5():
    as_("shivani")
    s, j = wp({"a": "handover", "bk": K["x2"], "to": "Vikki"})
    g = led()
    r = [x for x in g["open"] if x["bkey"] == K["x2"]]
    return s == 200 and r and r[0]["where"] == "staff" and r[0]["holder"] == "Vikki", "status %s %s %s" % (s, j, r)


safe("B5", B5)


def B6():
    as_("shivani")
    s, j = wp({"a": "bal_release", "bk": K["x1"], "doc": "manoj"})
    al = lc("SELECT to_whom, text FROM lab_alert WHERE akey LIKE 'bal|labpc|x1|release|%'")
    s2, j2 = wp({"a": "handover", "bk": K["x1"], "to": "मरीज़"})
    g = led()
    r = [x for x in g["open"] if x["bkey"] == K["x1"]]
    s3, j3 = wp({"a": "bal_release", "bk": K["x1"], "doc": "someone"})
    return (s == 200 and al and al[0][0] == "owner" and "on your word" in al[0][1] and s2 == 200 and r and
            r[0]["release"] and r[0]["release"]["doc"] == "manoj" and r[0]["release"]["who"] == "shivani" and s3 == 400,
            "%s %s %s %s %s %s" % (s, j, al, s2, j2, r))


safe("B6", B6)


def B7():
    as_("shivani")
    s, j = wp({"a": "bal_take", "bk": K["x4"], "cash": "300"})
    g = led()
    t = [x for x in g["closed"] if x["bkey"] == K["x4"]]      # S1336 (his 14:50): taken here CLOSES the line
    return s == 200 and t and not g["taken"] and K["x4"] not in [x["bkey"] for x in g["open"]], "%s %s %s" % (s, j, t)


safe("B7", B7)


def B8():
    c = J.con()
    c.execute("INSERT INTO staff_balance (staff, amount, kind, who, at) VALUES ('Vikki', 450, 'owed', 'shivani', ?)",
              (J.stamp(),))
    c.commit()
    c.close()
    as_("shivani")
    s, j = wp({"a": "bal_take_many", "staff": "Vikki", "bks": [K["x2"]]})
    g = led()
    c = J.con()
    held = J.balances(c).get("Vikki", 0)
    rows = c.execute("SELECT staff, cash FROM lab_bal WHERE bkey=? AND kind='taken'", (K["x2"],)).fetchall()
    c.close()
    return (s == 200 and j.get("n") == 1 and abs(held) < 0.01 and rows == [("Vikki", 450.0)] and
            K["x2"] not in [x["bkey"] for x in g["open"]], "%s %s held %s rows %s" % (s, j, held, rows))


safe("B8", B8)


def B9():
    as_("shivani")
    s1, j1 = wp({"a": "bal_letgo", "bk": K["x1"], "reason": "poor patient"})
    as_("bhawna")
    s2, j2 = wp({"a": "bal_letgo", "bk": K["x1"], "reason": ""})
    s3, j3 = wp({"a": "bal_letgo", "bk": K["x1"], "reason": "poor patient, her word"})
    g = led()
    cl_ = [x for x in g["closed"] if x["bkey"] == K["x1"]]
    return (s1 == 403 and s2 == 400 and s3 == 200 and cl_ and cl_[0]["state"] == "letgo" and
            K["x1"] not in [x["bkey"] for x in g["open"]], "%s %s %s %s" % (s1, s2, s3, cl_))


safe("B9", B9)


def B10():
    as_("bhawna")
    r = cl.get("/finance/lab/api/bhawna_home")
    j = r.get_json() or {}
    b = j.get("balance") or {}
    as_("manoj")
    r2 = cl.get("/finance/lab/api/balance_line")
    j2 = r2.get_json() or {}
    return (r.status_code == 200 and j.get("ok") and b.get("n") == 1 and b.get("total_p") == 20000 and
            b.get("url") == "/finance/lab/balances" and j2.get("n") == 1 and j2.get("taken_late_n") == 0,
            "%s %s %s" % (r.status_code, b, j2))


safe("B10", B10)


def B11():
    as_("shivani")
    s, h = get(WEB.R)
    return s == 200 and "href='/finance/lab/r/balance'" in h and ">Balance</a>" in h, "status %s" % s


safe("B11", B11)


def B12():
    as_("shivani")
    s, j = wp({"a": "bal_take", "bk": K["x8"], "cash": "5000"})
    s2, j2 = wp({"a": "bal_take", "bk": "labpc|x3", "cash": "100"})
    return s == 400 and "Only" in (j.get("error") or "") and s2 == 400, "%s %s %s %s" % (s, j, s2, j2)


safe("B12", B12)


def B13():
    as_("shivani")
    s, j = wp({"a": "handover", "bk": K["x8"], "to": "मरीज़", "bal": "upi"})
    rows = lc("SELECT kind, cash, upi FROM lab_bal WHERE bkey=?", (K["x8"],))
    return s == 200 and rows == [("taken", None, 200.0)], "%s %s %s" % (s, j, rows)


safe("B13", B13)


def B14():
    return lm_md5() == M0, "Labmate's tables changed"


safe("B14", B14)
print("WALK %d/%d" % (sum(RES), len(RES)))
