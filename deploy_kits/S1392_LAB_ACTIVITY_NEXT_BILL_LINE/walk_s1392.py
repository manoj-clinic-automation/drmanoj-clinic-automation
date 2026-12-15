#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1392.py -- S1392_LAB_ACTIVITY_NEXT_BILL_LINE (+ S1391) (NK Pathology, session 709, 15-Dec-2026): his word 19:48 -- a red card
must say the tests, the amount, the discount and what change was done. Through the real Flask mount on a MADE-UP
lab.db (S1387's harness). No server file, no real data.
  T1 a booking amount reduced whose own line shows no change: the change is read from the next line of the bill .
  T2 ... or, with no change on the next line, from the bill as Labmate has it now . T3 every red card of the bill has
  the tests on it (all of them, counted) and the money at that moment . T4 the bill now line . T5 an old waiting card
  has the same detail . T6 a fault in the detail -> the card as before, the page 200 . T7 the earlier mounts up.
  python3 -B walk_s1391.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1392_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
STUB = os.path.join(TMP, "pushes.jsonl")
os.environ["LAB_PUSH_STUB"] = STUB
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:300]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()
OLD = (NOW.date() - dt.timedelta(days=10)).isoformat()
PH = "9" + "8" + "7" * 4 + "4821"                     # a made-up mobile, built at run time (the number gate)

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"),
                                                       ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa

L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE lm_activity (source TEXT, id INTEGER, at TEXT, m_date TEXT, m_time TEXT, login TEXT, pc TEXT,
  act TEXT, refno TEXT, bill_date TEXT, srlno TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL,
  printed TEXT, reported TEXT, booked_test TEXT, digest TEXT, first_copy TEXT, last_copy TEXT, gone_at TEXT,
  altered_at TEXT, PRIMARY KEY (source, id));
""")
T = [("G01", "S01", "T02", "HAEMOGLOBIN"), ("G02", "S01", "T10", "SERUM CREATININE"), ("G02", "S02", "T07", "SERUM CHOLESTEROL"),
     ("G05", "S01", "T01", "HBA1C"), ("G03", "S01", "T11", "URINE CULTURE")]
for i, (g, s, t, d) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": "100", "Reptday": "0", "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])


def bill(ref, srl, name, age, sex, refby, raw=None, clinic=None):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, age, sex, refby, cancelled, raw, clinic_id)"
              " VALUES ('labpc', ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)",
              (ref, TODAY + " 09:00:00", srl, name, age, sex, refby, json.dumps(raw or {}), clinic))


bill("r1", "1847", "RAMESH KUMAR", "54", "Male", "DR BHATIA", {"Mobile": PH, "PName": "RAMESH KUMAR"})
bill("r2", "1839", "MOHD IRFAN", "61", "Male", "DTH OPD")
bill("r3", "1852", "SUNITA DEVI", "38", "Female", "", clinic="C-2210")
bill("r4", "1844", "ANIL GUPTA", "45", "Male", "")
bill("r5", "1849", "NEHA SAXENA", "33", "Female", "")
bill("r6", "1821", "RAJENDRA SINGH", "67", "Male", "")
bill("r7", "1856", "POOJA YADAV", "24", "Female", "")
bill("r8", "1850", "SANJAY MISHRA", "50", "Male", "")
NID = [100]


def act(t, login, a, ref, pch, disc, net, rec, tests, printed="False", day=TODAY, pc="LAB-PC", gone=None, alt=None):
    NID[0] += 1
    L.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, srlno, p_charge, disc, net, receipt, bal,"
              " printed, booked_test, gone_at, altered_at) VALUES ('labpc',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (NID[0], "%s %s:00" % (day, t), login, pc, a, ref, None, pch, disc, net, rec, net - rec, printed, tests, gone, alt))
    return NID[0]


# r1: made 11:00, printed, deleted by BHA 14:32 -> red D (and evening: billing under BHA)
act("11:00", "AAR", "A", "r1", 850, 0, 850, 500, "G01S01T02,G02S01T10")
act("12:00", "AAR", "P", "r1", 850, 0, 850, 500, "G01S01T02,G02S01T10", "True")
ID_D = act("14:32", "BHA", "D", "r1", 850, 0, 850, 500, "G01S01T02,G02S01T10", "True")
# r2: made, printed 19:10, discount added 20:47 -> red money cut after print
act("18:00", "AAR", "A", "r2", 1200, 0, 1200, 1200, "G02S02T07,G05S01T01")
act("19:10", "AAR", "P", "r2", 1200, 0, 1200, 1200, "G02S02T07,G05S01T01", "True")
ID_CUT = act("20:47", "AAR", "M", "r2", 1200, 300, 900, 900, "G02S02T07,G05S01T01", "True", pc="RECEPTION")
# r3: received 500 then receipt changed to 300 -> red CR; then RM lowering -> receipt reduced
act("15:00", "AAR", "A", "r3", 850, 0, 850, 500, "G05S01T01")
act("17:05", "AAR", "CR", "r3", 850, 0, 850, 300, "G05S01T01")
# r4: full discount; r5: 52 % discount
act("13:12", "AAR", "A", "r4", 600, 600, 0, 0, "G01S01T02")
act("15:40", "AAR", "A", "r5", 1450, 750, 700, 700, "G02S02T07")
# r6: printed 4 times
for t in ("12:10", "12:14", "16:30", "18:02"):
    act(t, "AAR", "P" if t == "12:10" else "DP", "r6", 300, 0, 300, 300, "G02S01T10", "True")
# r7: new bill after 21:00
act("21:26", "AAR", "A", "r7", 800, 0, 800, 800, "G03S01T11")
# r8: changed before print: HbA1c added
act("16:00", "AAR", "A", "r8", 250, 0, 250, 250, "G01S01T02", pc="RECEPTION")
act("16:18", "AAR", "M", "r8", 650, 0, 650, 650, "G01S01T02,G05S01T01", pc="RECEPTION")
# a password change; an old day's deletion (not today's)
ID_CP = act("10:05", "MGR", "CP", None, 0, 0, 0, 0, "")
act("12:00", "AAR", "D", "r6", 300, 0, 300, 0, "G02S01T10", day=OLD)
D30 = (NOW.date() - dt.timedelta(days=30)).isoformat()
D80 = (NOW.date() - dt.timedelta(days=80)).isoformat()
D100 = (NOW.date() - dt.timedelta(days=100)).isoformat()
act("11:00", "AAR", "D", "r7", 800, 0, 800, 0, "G03S01T11", day=D30)
act("11:30", "AAR", "RD", "r8", 250, 0, 250, 0, "G01S01T02", day=D80)
act("10:00", "AAR", "D", "r4", 600, 0, 600, 0, "G01S01T02", day=D100)
bill("r9", "1860", "NUSHRAT MADEUP", "33", "Female", "")
bill("r10", "1861", "KAMLA MADEUP", "60", "Female", "")
L.execute("UPDATE bills SET p_charge=5000, disc=1000, net=4000, receipt=4000, bal=0 WHERE refno='r9'")
L.execute("UPDATE bills SET p_charge=900, disc=200, net=700, receipt=0, bal=700 WHERE refno='r10'")
T9 = "G01S01T02,G02S01T10,G02S02T07,G05S01T01,G03S01T11"
act("15:56", "AAR", "A", "r9", 0, 0, 0, 0, "")
act("15:57", "AAR", "M", "r9", 5050, 0, 5050, 0, T9)
ID_BR9 = act("15:59", "AAR", "BR", "r9", 5050, 0, 5050, 0, T9)
act("15:59", "AAR", "SR", "r9", 5050, 0, 5050, 0, "COMPLETE HAEMOGRAM^, Hb^12.0, HCT^35.4")   # S1392: a report line between
act("16:00", "AAR", "P", "r9", 5050, 0, 5050, 0, T9, "True")
act("16:01", "AAR", "M", "r9", 5050, 1050, 4000, 0, T9, "True")
act("11:00", "AAR", "A", "r10", 900, 0, 900, 0, "G01S01T02", day=D30)
ID_BR10 = act("11:05", "AAR", "BR", "r10", 900, 0, 900, 0, "G01S01T02", day=D30)
L.commit()
L.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_activity"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1,2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

app = Flask("w1392")
lab_door.init(app, lambda: f)
cl = app.test_client()
A = sys.modules.get("lab_activity")


import time                                                               # noqa: E402


def as_(u):
    WHO["user"] = u


def get(path, u="manoj"):
    as_(u)
    r = cl.get(path)
    return r.status_code, r.get_data(as_text=True)


J = A.J
DUE = None
try:
    import lab_due as DUE                                                 # noqa: E402
except Exception:                                                         # noqa: BLE001
    DUE = None




def card(h, aid):
    i = h.find("id='k%d'" % aid)
    if i < 0:
        return ""
    j = h.find("<div class='rc", i + 5)
    return h[i:j if j > 0 else i + 4000]


def T1():
    s, h = get("/finance/lab/activity")
    k = card(h, ID_BR9)
    return s == 200 and "The change, seen on the next line of this bill (M 16:01): discount ₹0 → ₹1,050; bill ₹5,050 → ₹4,000" in k and "Hb^" not in k, k[:900]


safe("T1", T1)


def T2():
    s, h = get("/finance/lab/activity")
    k = card(h, ID_BR10)
    return "The change, seen in the bill as Labmate has it now: discount ₹0 → ₹200; bill ₹900 → ₹700" in k, k[:900]


safe("T2", T2)


def T3():
    s, h = get("/finance/lab/activity")
    k = card(h, ID_BR9)
    return ("Tests on the bill (5): HAEMOGLOBIN, SERUM CREATININE, SERUM CHOLESTEROL, HBA1C, URINE CULTURE" in k
            and "Money at 15:59: charges ₹5,050 · discount ₹0 · bill ₹5,050 · received ₹0 · balance ₹5,050" in k), k[:900]


safe("T3", T3)


def T4():
    s, h = get("/finance/lab/activity")
    k = card(h, ID_BR9)
    return "Bill now in Labmate: charges ₹5,000 · discount ₹1,000 · bill ₹4,000 · received ₹4,000 · balance ₹0" in k, k[:900]


safe("T4", T4)


def T5():
    s, h = get("/finance/lab/activity")
    i = h.find("Still waiting from earlier days")
    k = card(h, ID_BR10)
    return i >= 0 and h.find("id='k%d'" % ID_BR10) > i and "Tests on the bill (1): HAEMOGLOBIN" in k, (i, k[:300])


safe("T5", T5)


def T6():
    keep = A.detail

    def boom(*_a, **_k):
        raise RuntimeError("made-up fault")
    A.detail = boom
    try:
        s, h = get("/finance/lab/activity")
    finally:
        A.detail = keep
    return s == 200 and "id='k%d'" % ID_BR9 in h and "Tests on the bill" not in h, s


safe("T6", T6)


def T7():
    LD = sys.modules["lab_door"]
    bad = [n for n in dir(LD) if n.startswith("S1") and n.endswith("_FAILED") and getattr(LD, n) is not None]
    return not bad, bad


safe("T7", T7)
print("WALK %d/%d" % (sum(RES), len(RES)))
