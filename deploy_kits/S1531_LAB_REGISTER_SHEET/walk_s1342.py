#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(S1343 edition: the module list grows -- version >= / ids include)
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
TMP = tempfile.mkdtemp(prefix="w1342_")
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

app = Flask("w1342")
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
setv("lab.backlog.until", "2099-12-31")                 # S1531: the backlog window closed on 21-Dec (lab.backlog.until); the walk keeps it open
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


# ================================================================================= S1342: payment received
setv("lab.staff.logins", "ranjit,sukhveer")
setv("lab.reception.logins", "shivani,shavez")


def bal_rows(kind, key):
    return lc("SELECT id, cash, upi, staff, paid_on, from_who, ref, reason FROM lab_bal WHERE kind=? AND bkey=? ORDER BY id",
              (kind, key))


def P1():
    as_("shivani")
    s, h = get(WEB.R + "/balance")
    return s == 200 and ">Balance</a>" in h and "Payment received" in h and "Date paid" in h and "बाकी पैसा</a>" not in h, \
        "status %s" % s


safe("P1", P1)


def P2():
    """old-balances page: full payment with a back date and who paid; the line closes; no approval"""
    as_("shavez")
    s, j = wp({"a": "pay", "bk": k("y1"), "cash": "300", "upi": "200", "date": day_ago(1), "from": "Patient", "src": "backlog"})
    t = bal_rows("taken", k("y1"))
    w = bal_rows("part_wait", k("y1"))
    return (s == 200 and j.get("full") and row(k("y1"))["state"] == "closed" and t and t[-1][4] == day_ago(1) and
            t[-1][5] == "Patient" and not w), "%s %s %s %s" % (s, j, t, w)


safe("P2", P2)


def P3():
    """reception: a staff part payment waits for Dr Bhawna; the rest stays due"""
    as_("shivani")
    s, j = wp({"a": "pay", "bk": k("t2"), "cash": "100", "upi": "50", "from": "Patient", "src": "rec"})
    r = row(k("t2"))
    w = bal_rows("part_wait", k("t2"))
    as_("bhawna")
    s2, h = get(WEB.PAY_PAGE)
    s3 = cl.get(WEB.PAY_API)
    pj = s3.get_json() or {}
    return (s == 200 and not j.get("full") and abs(r["due"] - 100) < 0.01 and len(w) == 1 and s2 == 200 and
            "TODAY BLOCKED" in h and pj.get("part_n") == 1), "%s %s due %s w %s %s %s" % (s, j, r and r["due"], w, s2, pj)


safe("P3", P3)


def P4():
    """the hand-over is blocked until she approves; approved -> report may go, the rest stays due"""
    c = J.con()
    try:
        try:
            J.hand_over(c, "shivani", None, "मरीज़", bk=k("t2"))
            blocked = False
        except ValueError:
            blocked = True
    finally:
        c.close()
    as_("bhawna")
    wid = bal_rows("part_wait", k("t2"))[0][0]
    s, j = wp({"a": "part_ok", "id": wid})
    c = J.con()
    try:
        J.hand_over(c, "shivani", None, "मरीज़", bk=k("t2"))
        went = True
        waits = J.part_waits(c)
        rr = J.bal_of(c, k("t2"))
        where = J.report_where(rr)[0]
    finally:
        c.close()
    return blocked and s == 200 and went and not waits and rr["due"] > 99 and rr["state"] == "open", \
        "blocked %s %s %s waits %s due %s %s" % (blocked, s, j, waits, rr["due"], where)


safe("P4", P4)


def P5():
    """rejected: the money stays taken, the report still waits"""
    as_("shivani")
    wp({"a": "pay", "bk": k("y5"), "cash": "50", "from": "Patient", "src": "rec"})
    as_("bhawna")
    wid = bal_rows("part_wait", k("y5"))[0][0]
    s, j = wp({"a": "part_no", "id": wid})
    c = J.con()
    try:
        try:
            J.hand_over(c, "shivani", None, "मरीज़", bk=k("y5"))
            blocked = False
        except ValueError:
            blocked = True
        waits = J.part_waits(c)
        due = J.bal_of(c, k("y5"))["due"]
    finally:
        c.close()
    return s == 200 and blocked and not waits and abs(due - 100) < 0.01, "%s %s blocked %s waits %s due %s" % (
        s, j, blocked, waits, due)


safe("P5", P5)


def P6():
    """a doctor's part payment is final at once"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled) VALUES "
              "('labpc', 'd6', ?, '61', 'DOC PART', '1 NKP', 900, 400, 500, 0)", (day_ago(2) + " 08:01:00",))
    c.commit()
    c.close()
    global M0
    M0 = lm_md5()                                   # the made-up bill above is this walk's own
    as_("manoj")
    s, j = wp({"a": "pay", "bk": k("d6"), "cash": "200", "from": "Patient", "src": "rec"})
    return s == 200 and not bal_rows("part_wait", k("d6")) and abs(row(k("d6"))["due"] - 300) < 0.01, "%s %s" % (s, j)


safe("P6", P6)


def P7():
    """Date paid: never after today, never before the bill; dd-mm-yyyy accepted"""
    as_("shavez")
    s1, j1 = wp({"a": "pay", "bk": k("d6"), "cash": "10", "date": (NOW.date() + dt.timedelta(days=1)).isoformat(),
                 "src": "backlog"})
    s2, j2 = wp({"a": "pay", "bk": k("d6"), "cash": "10", "date": day_ago(9), "src": "backlog"})
    d = day_ago(1)
    s3, j3 = wp({"a": "pay", "bk": k("d6"), "cash": "10", "date": "%s-%s-%s" % (d[8:], d[5:7], d[:4]), "src": "backlog"})
    last = bal_rows("taken", k("d6"))[-1]
    return s1 == 400 and s2 == 400 and s3 == 200 and last[4] == d, "%s %s | %s %s | %s %s %s" % (s1, j1, s2, j2, s3, j3, last)


safe("P7", P7)


def P8():
    """the day's payments: old balances apart from the day's own; a late entry marked"""
    c = J.con()
    try:
        y = J.payments_on(c, day_ago(1))
        tdy = J.payments_on(c, TODAY)
    finally:
        c.close()
    olds = [p for p in y if p["old"]]
    late = [p for p in y if p["late"]]
    t2 = [p for p in tdy if p["bkey"] == k("t2")]
    return bool(olds) and bool(late) and t2 and not t2[0]["old"], "y %s tdy %s" % (
        [(p["bkey"], p["old"], p["late"]) for p in y], [(p["bkey"], p["old"]) for p in tdy])


safe("P8", P8)


def P9():
    """received from a staff member: his account goes down"""
    c = J.con()
    try:
        c.execute("INSERT INTO staff_balance (staff, amount, kind, who, at, note) VALUES ('Ranjit', 300, 'owed', 'x', ?, "
                  "'made up')", (J.stamp(),))
        c.commit()
        before = J.balances(c).get("Ranjit", 0)
    finally:
        c.close()
    as_("shivani")
    s, j = wp({"a": "pay", "bk": k("y2"), "cash": "300", "from": "Ranjit", "src": "rec"})
    c = J.con()
    try:
        after = J.balances(c).get("Ranjit", 0)
    finally:
        c.close()
    t = bal_rows("taken", k("y2"))
    return s == 200 and before - after > 299 and t[-1][3] == "Ranjit" and t[-1][5] == "Ranjit", "%s %s %s %s %s" % (
        s, j, before, after, t)


safe("P9", P9)


def P10():
    """the old-balances page in English with the report column and the in-place ids"""
    as_("shavez")
    s, h = get("/finance/lab/backlog")
    want = ("Old balances", "<th>Report</th>", "<th>When paid</th>", "Payment received", "id='bkn'", "id='bkbar'",
            "id='bkkept'", "Still due", "Not to take", "window._s1341", "function payGo")
    miss = [w for w in want if w not in h]
    return s == 200 and not miss and "पुराना बाकी" not in h, "status %s missing %s" % (s, miss)


safe("P10", P10)


def P11():
    """modules v2: lab.approvals live, its door for the doctors and not for the lab staff"""
    as_("bhawna")
    m = cl.get("/finance/lab/api/modules").get_json()
    ap = [x for x in m["modules"] if x["id"] == "lab.approvals"][0]
    d1 = cl.get(ap["door"]).status_code
    as_("ranjit")
    d2 = cl.get(ap["door"]).status_code
    p2 = cl.get(WEB.PAY_PAGE).status_code
    return m["version"] >= 2 and ap["state"] == "live" and d1 == 200 and d2 == 403 and p2 == 403, "%s %s %s %s %s" % (
        m["version"], ap, d1, d2, p2)


safe("P11", P11)


def P12():
    """the Reports card carries the same box"""
    as_("shivani")
    s, h = get(WEB.R + "/reports")
    return s == 200 and ("Payment received" in h or "बाकी" not in h) and "function payGo" in h, "status %s" % s


safe("P12", P12)


def P13():
    return lm_md5() == M0, "Labmate's tables changed"


safe("P13", P13)
print("WALK %d/%d" % (sum(RES), len(RES)))
