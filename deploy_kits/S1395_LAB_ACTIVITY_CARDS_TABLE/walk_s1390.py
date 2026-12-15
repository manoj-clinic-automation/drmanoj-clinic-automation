#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1390.py -- S1390_LAB_ACTIVITY_FAST (NK Pathology, session 709, 15-Dec-2026): the activity page's three months of
waiting lines, built line by line instead of reading each day whole. Through the real Flask mount on a MADE-UP lab.db
(S1387's harness). No server file, no real data.
  E1 the waiting cards are the same as reading each day whole (key, red, patient, what was done, login, PC, time) --
  a money cut after print 30 days back included . E2 sixty busy days with an open line each: the page opens in well
  under half the time of reading each day whole . E3 the console line and the page agree . E4 the earlier mounts up.
  python3 -B walk_s1390.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1390_")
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
act("09:00", "AAR", "A", "r5", 1450, 0, 1450, 1450, "G02S02T07", day=D30)
act("10:00", "AAR", "P", "r5", 1450, 0, 1450, 1450, "G02S02T07", "True", day=D30)
act("12:00", "AAR", "M", "r5", 1450, 450, 1000, 1000, "G02S02T07", "True", day=D30)
for k in range(2, 62):
    dd = (NOW.date() - dt.timedelta(days=k)).isoformat()
    for q in range(60):
        act("%02d:%02d" % (8 + q // 6, (q % 6) * 9), "AAR", "A" if q % 3 == 0 else ("P" if q % 3 == 1 else "DP"),
            "r%d" % (1 + q % 8), 500, 0, 500, 500, "G01S01T02", "True" if q % 3 else "False", day=dd)
    act("19:00", "AAR", "RC", "r3", 850, 0, 850, 0, "G05S01T01", day=dd)
act("10:00", "AAR", "D", "r4", 600, 0, 600, 0, "G01S01T02", day=D100)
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

app = Flask("w1390")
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




def ref_waiting():
    """the S1387 way: every day of the window read whole, its unanswered red lines"""
    c = A.ro()
    try:
        m = A.marks(c)
        out = []
        d0 = NOW.date()
        for i in range(A.WAIT_DAYS, 0, -1):
            day = (d0 - dt.timedelta(days=i)).isoformat()
            for ln in A.analyse(c, day)["red"]:
                if ln["key"] not in m:
                    out.append(ln)
        return out
    finally:
        c.close()


F = ("key", "red", "who", "what", "login", "pc", "hm", "at", "act", "refno")


def E1():
    A._PT.clear()
    a = [tuple(x[k] for k in F) for x in ref_waiting()]
    c = A.ro()
    try:
        A._PT.clear()
        b = [tuple(x[k] for k in F) for x in A.waiting(c, TODAY)]
    finally:
        c.close()
    cut = [x for x in b if x[1] == "Money cut after the report was printed" and x[7][:10] == D30]
    return a == b and len(b) >= 60 and len(cut) == 1, (len(a), len(b), [x for x in a if x not in b][:1],
                                                        [x for x in b if x not in a][:1], len(cut))


safe("E1", E1)


def E2():
    t = time.time()
    ref_waiting()
    t_ref = time.time() - t
    t = time.time()
    s, h = get("/finance/lab/activity")
    t_page = time.time() - t
    print("E2 times: page %.2f s, day by day %.2f s" % (t_page, t_ref))
    return s == 200 and "Still waiting from earlier days · " in h and t_page < max(0.5 * t_ref, 0.4), (
        round(t_page, 2), round(t_ref, 2))


safe("E2", E2)


def E3():
    import lab_due as D                                                   # noqa: PLC0415
    D._kept.update(sig=None, ans=None)
    n = D.read()["sources"][0]["n"]
    s, h = get("/finance/lab/activity")
    i = h.find("Sent to your phones at once · ")
    return s == 200 and n >= 1 and ("(%d waiting)" % n in h[i:i + 80] or "once · %d<" % n in h[i:i + 80]), (n, h[i:i + 80])


safe("E3", E3)


def E4():
    LD = sys.modules["lab_door"]
    bad = [n for n in dir(LD) if n.startswith("S1") and n.endswith("_FAILED") and getattr(LD, n) is not None]
    return not bad, bad


safe("E4", E4)
print("WALK %d/%d" % (sum(RES), len(RES)))
