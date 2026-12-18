#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1442.py -- S1442_LAB_BALANCE_ONCE (NK Pathology, session 732, 18-Dec-2026), through the real Flask mount on MADE-UP databases
(the scaffold of walk_s1418). A balance taken on our page and then also marked paid in Labmate is counted ONCE, on the day it came.
  B1 taken today, Labmate marks the bill paid (cash) . B2 the same by UPI . B3 a bill of three days ago: its own day and today's
  B4 Labmate was marked first . B5 a discount given later is no payment . B6 taken yesterday, Labmate's UPI line is of today
  B7 Labmate's two later lines: only what is above the bill goes . B8 Labmate not marked: as before . B9 reception's own entry held
  the balance . B10 a test added later . B11 the box = the drawer, no CHECK . B12 her home's yesterday . L1 Labmate's tables untouched
  python3 -B walk_s1442.py <to/ folder> <the folder with the other live lab files>  -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.environ.get("W1442_OUT")
TMP = tempfile.mkdtemp(prefix="w1442_")
BEAT = os.path.join(TMP, "beat.json")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_KEYS=os.path.join(TMP, "none"),
                  FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=os.path.join(TMP, "m.json"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=BEAT, LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(25)), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.path.join(TMP, "dth", "lab.db"))
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
CODE = {}
for i, t in enumerate(("CBC", "URIC ACID", "CREATININE", "URINE R/M")):
    CODE[t] = "G01S01T%02d" % (i + 1)
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": "G01", "subgroup": "S01", "Tgrpcod": "T%02d" % (
        i + 1), "Desc": t, "Charge": "100", "Reptday": "0", "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
N, RN = [0], [0]


def bill(k, hm, srl, name, tests=("CBC",), co="1 NKP", net=500, bal=0, disc=0, req=None, oth=None, ipd=None, printed=False,
         ref="DR ARORA, M.D.", rcpt=()):
    """rcpt: [(days ago, amount, Labmate's mode number)] -- the lines Labmate writes in its receipt table."""
    N[0] += 1
    r = "2620%04d" % N[0]
    d = iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net,"
              " receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,'2026-27',?,?,'40 Yr.','M',?,?,"
              "?,?,?,?,?,?,?,0,'{}',?,?)", (r, "%s %s:00" % (d, hm), str(srl), name, ref, co, net + disc, disc, net, net - bal,
                                            bal, oth, ipd, iso(0) + " 15:07:00", req))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, CODE[t], d))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, d + " 18:00:00"))
    for dk, a, m in rcpt:
        RN[0] += 1
        L.execute("INSERT INTO lm_receipt_user VALUES ('labpc',?,?,?,?,?,'AAR',0,?)", ("R%d" % RN[0], r, iso(dk) + " 12:00:00", a,
                                                                                      str(m), iso(0)))
    return "labpc|" + r


B = {}
B["b1"] = bill(0, "09:00", 1, "ASHA ONCE", net=1000, bal=500)
B["b2"] = bill(0, "09:10", 2, "BABU UPI", net=1000, bal=300)
B["b3"] = bill(3, "09:00", 3, "CHAND OLDER", net=1000, bal=500, printed=True)
B["b4"] = bill(0, "09:20", 4, "DEV FIRST", net=800, bal=200)
B["b5"] = bill(0, "09:30", 5, "EKTA DISCOUNT", net=1000, bal=500)
B["b6"] = bill(4, "09:00", 6, "FARID LATER", net=900, bal=400, printed=True)
B["b7"] = bill(5, "09:00", 7, "GITA TWO", net=1000, bal=500, printed=True)
B["b8"] = bill(0, "09:40", 8, "HARI PLAIN", net=600, bal=250)
B["b9"] = bill(0, "09:50", 9, "INDU ENTRY", net=900, bal=400)
B["b10"] = bill(0, "10:00", 10, "JAYA ADDED", net=500, bal=200)
B["y1"] = bill(1, "10:00", 1, "KAVI YEST", net=700, bal=300, printed=True)


def log(k, at, act="A"):
    """Labmate's own log line of a bill as it stands now."""
    r = B[k].split("|")[1]
    x = L.execute("SELECT net, receipt, bal, bill_date, srlno FROM bills WHERE refno=?", (r,)).fetchone()
    RN[0] += 1
    L.execute("INSERT INTO lm_activity (source, id, at, act, refno, net, receipt, bal, bill_date, srlno) VALUES ('labpc',?,?,?,?,?,?,?,?,?)",
              (RN[0], at, act, r) + tuple(x))


for k_ in B:
    log(k_, L.execute("SELECT bill_date FROM bills WHERE refno=?", (B[k_].split("|")[1],)).fetchone()[0])
L.commit()
L.close()
DL.commit()
DL.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_receipt_user", "lm_report"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


with open(BEAT, "w", encoding="utf-8") as fh:
    json.dump({"received_ts": int(time.time()) - 60}, fh)
MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402
import lab_look as LK                                                     # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1442")
lab_door.init(app, lambda: f)
cl = app.test_client()


def get(u, p):
    WHO["user"] = u
    r = cl.get("/finance/lab/" + p)
    h = r.get_data(as_text=True)
    if OUT and r.status_code == 200 and h.startswith("<!doctype"):
        with open(os.path.join(OUT, re.sub(r"[^a-z0-9]+", "_", p) + ".html"), "w", encoding="utf-8") as fh:
            fh.write(h)
    return r.status_code, h


def api(j, u="shivani"):
    WHO["user"] = u
    r = cl.post("/finance/lab/j/api", json=j)
    return r.get_json(silent=True) or {"status": r.status_code}


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def save(lab, slip, **kw):
    j = api(dict({"a": "save", "kind": "lab", "day": iso(0), "lab": lab, "slip": slip, "confirm": 1}, **kw))
    assert j.get("ok"), j
    return j["id"]


save(9, 8204, cash=500, balance=400)
pay = lambda k, **kw: api(dict({"a": "pay", "bk": B[k], "from": "Patient"}, **kw), u="bhawna")      # noqa: E731


def mark(k, receipt, net=None, upi=None, on_=0, at="16:20:00"):
    """Labmate: the bill now says this much received (its log line; its receipt line when it is not cash)."""
    x = sqlite3.connect(os.environ["LAB_DB"], timeout=20)
    r = B[k].split("|")[1]
    n = net or x.execute("SELECT net FROM bills WHERE refno=?", (r,)).fetchone()[0]
    x.execute("UPDATE bills SET net=?, receipt=?, bal=? WHERE refno=?", (n, receipt, n - receipt, r))
    RN[0] += 1
    x.execute("INSERT INTO lm_activity (source, id, at, act, refno, net, receipt, bal) VALUES ('labpc',?,?,'M',?,?,?,?)",
              (RN[0], "%s %s" % (iso(on_), at), r, n, receipt, n - receipt))
    if upi:
        RN[0] += 1
        x.execute("INSERT INTO lm_receipt_user VALUES ('labpc',?,?,?,?,'8','AAR',0,?)", ("R%d" % RN[0], r, iso(on_) + " 12:00:00", upi, iso(0)))
    x.commit()
    x.close()


PAYS = [pay("b1", cash="500"), pay("b2", upi="300"), pay("b3", cash="500"), pay("b4", cash="200"), pay("b5", cash="500"),
        pay("b6", upi="400", date=iso(1)), pay("b7", cash="300", date=iso(3)), pay("b8", cash="250"), pay("b9", cash="400"),
        pay("b10", cash="200"), pay("y1", cash="300", date=iso(1))]
mark("b1", 1000)
mark("b2", 1000, upi=300)
mark("b3", 1000)
mark("b4", 800, at="15:50:00")                       # in Labmate a quarter of an hour before our page, its copy came after
mark("b5", 500, net=800)
mark("b6", 900, upi=400)
mark("b7", 800, upi=300, on_=2)
mark("b7", 1000, upi=200, on_=0)
mark("b9", 900)
mark("b10", 800, net=800)                            # 300 more of tests, all paid in Labmate: 300 + 200 + 300
mark("y1", 700)
MD0 = lm_md5()
_s, ST = get("shivani", "statement")
BALS = text(ST.split("BALANCES RECEIVED ON THIS DAY", 1)[-1])


def lines(h):
    """{name: the ten cells and the line under them} of the register"""
    out = {}
    for tb in re.findall(r"(?s)<tbody>(.*?)</tbody>", h.split("class='reg'", 1)[-1]):
        td = [text(x) for x in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tb)]
        if len(td) >= 12:
            out[td[1]] = td
    return out


def money(h):
    """the box on top: {line: (cash, upi, total)}"""
    out = {}
    for tr in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", h.split("class='mon'", 1)[-1].split("</table>")[0]):
        td = [text(x) for x in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)]
        if len(td) == 4:
            out[td[0]] = tuple(float(x.replace(",", "")) for x in td[1:])
    return out


def row(nm, h=None):
    return next((v for k, v in lines(h or ST).items() if k.startswith(nm)), None)


def day(k):
    return get("shivani", "statement?d=" + iso(k))[1]


def one(nm, cash, upi, bal, h=None):
    r = row(nm, h)
    return bool(r) and r[6:9] == [cash, upi, bal] and "CHECK" not in r[-1], r


def B1():
    return one("ASHA", "500", "–", "")


def B2():
    return one("BABU", "700", "–", "")


def B3():
    o = day(3)
    a = one("CHAND", "500", "–", "500", o)
    return a[0] and "CHAND OLDER" in BALS, a


def B4():
    return one("DEV", "600", "–", "")


def B5():
    return one("EKTA", "500", "–", "")


def B6():
    y = text(day(1).split("BALANCES RECEIVED ON THIS DAY", 1)[-1])
    return "FARID" not in BALS and "FARID LATER" in y, (BALS[:300], y[:300])


def B7():
    two = day(2)
    return "GITA" not in text(two) and re.search(r"GITA TWO Dr Arora 1,000 200 – 200 0", BALS) and "GITA TWO" in text(day(3).split("BALANCES RECEIVED ON THIS DAY", 1)[-1]), (
        text(two)[-300:], BALS[:500])


def B8():
    return one("HARI", "350", "–", "")


def B9():
    return one("INDU", "500", "–", "")


def B10():
    return one("JAYA", "600", "–", "")


def B11():
    m = money(ST)
    t = m["TOTAL — match the drawer"]
    # by hand: patients 500+700+600+500+350+500+600 ; balances cash 500+500+200+500+250+400+200, UPI 300 and Gita's 200
    return (all(p.get("ok") for p in PAYS) and m["Patients of the day (7)"] == (3750.0, 0.0, 3750.0) and t == (6300.0, 500.0, 6800.0) and
            re.search(r"To check 0\b", text(ST))), (PAYS, m)


def B12():
    WHO["user"] = "bhawna"
    j = cl.get("/finance/lab/api/bhawna_home").get_json()
    r = row("KAVI", day(1))
    return r[6:9] == ["400", "–", ""] and j["yesterday"]["staff_total"] == 400 == j["yesterday"]["labmate_total"], (r, j["yesterday"])


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for nm, fn in [("B%d" % i, globals()["B%d" % i]) for i in range(1, 13)] + [("L1", L1)]:
    safe(nm, fn)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
