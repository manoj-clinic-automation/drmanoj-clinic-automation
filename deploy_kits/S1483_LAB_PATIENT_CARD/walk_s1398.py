#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1398.py (S1408 edition: the new screens' words) -- S1398_LAB_CONSOLIDATION (NK Pathology, session 719, 16-Dec-2026). ONE walk for the Labmate activity
watch, through the real Flask mount (lab_door.init) on MADE-UP databases. No server file, no real data. Its parts, each
in a process of its own:
  watch (W1-W17, was walk_s1363) who may open, the red lines, the words, the evening list, marks, the alerts, switches
  due   (D1-D8, was walk_s1387)  his console line and the page follow one rule; three months back
  back  (E1-E4, was walk_s1390)  the waiting lines = each day read whole
  cards (C1-C8, was walk_s1395)  the card, the table, its filters, OK all shown, every button's code compiles
  same  (S1-S4)  every page, day, filter, alert and JSON answer of the new files = the old files' (kit's was/), byte for
                 byte outside <style>; the same routes, wraps and mounts of the lab blueprint
  fast  (F1-F4)  the index: made by the first tick, used by every bill lookup (lab_journey's too), Labmate's rows
                 untouched; the cards and the table quick on a log of live size
  python3 -B walk_s1398.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
PART = os.environ.get("W1398_PART", "")
ME = os.path.abspath(__file__)
WAS = os.environ.get("W1398_WAS") or os.path.join(os.path.dirname(ME), "was")
PARTS = ("watch", "due", "back", "cards", "fast")      # S1408: "same" compared the pages byte for byte with the old look


def run_part(part, to=None, dump=None):
    env = dict(os.environ, W1398_PART=part)
    if dump:
        env["W1398_DUMP"] = dump
    return subprocess.run([sys.executable, "-W", "ignore", "-B", ME, to or TO, LIVE], capture_output=True, text=True,
                          env=env, cwd=tempfile.gettempdir())


if not PART:
    n = m = 0
    for part in PARTS:
        r = run_part(part)
        got = r.stdout.strip().splitlines()
        z = re.match(r"^PART (\d+)/(\d+)$", got[-1]) if got else None
        for x in got[:-1] if z else got:
            print("%-6s %s" % (part, x))
        if not z:
            print("RED    %s did not finish: %s" % (part, (r.stderr.strip().splitlines() or ["no words"])[-1][:200]))
        n, m = n + (int(z.group(1)) if z else 0), m + (int(z.group(2)) if z else 1)
    print("WALK %d/%d" % (n, m))
    sys.exit(0)

TMP = tempfile.mkdtemp(prefix="w1398_")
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


def done():
    import shutil as _sh                                                   # noqa: PLC0415
    _sh.rmtree(TMP, ignore_errors=True)
    print("PART %d/%d" % (sum(RES), len(RES)))
    sys.exit(0)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()
OLD = (NOW.date() - dt.timedelta(days=100 if PART == "watch" else 10)).isoformat()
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
     ("G05", "S01", "T01", "HBA1C"), ("G03", "S01", "T11", "URINE CULTURE"),
     ("G01", "S01", "T01", "COMPLETE HAEMOGRAM"), ("G06", "S01", "T03", "RA.FACTOR (QUANTITAV"), ("G06", "S01", "T04", "CRP (QUANTITATIVE)"),
     ("G07", "S01", "T05", "VITAMIN D")]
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
if PART == "due":
    D30 = (NOW.date() - dt.timedelta(days=30)).isoformat()
    D80 = (NOW.date() - dt.timedelta(days=80)).isoformat()
    D100 = (NOW.date() - dt.timedelta(days=100)).isoformat()
    act("11:00", "AAR", "D", "r7", 800, 0, 800, 0, "G03S01T11", day=D30)
    act("11:30", "AAR", "RD", "r8", 250, 0, 250, 0, "G01S01T02", day=D80)
    act("10:00", "AAR", "D", "r4", 600, 0, 600, 0, "G01S01T02", day=D100)
if PART in ("back", "same"):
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
if PART in ("cards", "same"):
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
    bill("r11", "1862", "NUSRAT LIKE", "33", "Female", "")
    L.execute("UPDATE bills SET p_charge=5000, disc=0, net=5000, receipt=0, bal=5000 WHERE refno='r11'")
    T11 = "G01S01T01,G06S01T03,G06S01T04,G07S01T05"
    act("15:50", "AAR", "A", "r11", 0, 0, 0, 0, "")
    act("15:51", "AAR", "M", "r11", 5050, 0, 5050, 0, T11)
    act("15:52", "AAR", "M", "r11", 5000, 0, 5000, 0, T11)
    ID_BR11 = act("15:53", "AAR", "BR", "r11", 5000, 0, 5000, 0, T11)
    act("15:54", "AAR", "SR", "r11", 5000, 0, 5000, 0, "COMPLETE HAEMOGRAM^, Hb^12.0")
    act("15:55", "AAR", "P", "r11", 5000, 0, 5000, 0, "COMPLETE HAEMOGRAM! HAEMOGLOBIN! HCT!", "True")
    bill("r12", "1863", "PRINT BETWEEN", "40", "Male", "")
    L.execute("UPDATE bills SET p_charge=1350, disc=400, net=950, receipt=950, bal=0 WHERE refno='r12'")
    act("09:10", "AAR", "A", "r12", 1350, 0, 1350, 0, "G01S01T01")
    act("09:20", "AAR", "P", "r12", 1350, 0, 1350, 0, "COMPLETE HAEMOGRAM! HAEMOGLOBIN! HCT!", "True")
    ID_CUT12 = act("09:30", "AAR", "M", "r12", 1350, 400, 950, 950, "G01S01T01", "True")
    bill("r13", "1864", "RECEIPT UP", "30", "Male", "")
    act("09:40", "AAR", "A", "r13", 600, 0, 600, 0, "G01S01T02")
    ID_CR13 = act("09:45", "AAR", "CR", "r13", 600, 0, 600, 500, "G01S01T02")
    bill("r14", "1865", "ZAHID MADEUP ( 4447)", "50", "Male", "MANOJ KUMAR AGARWAL, M.B.B.S., M.S.", clinic="4447")
    act("09:00", "AAR", "A", "r14", 1350, 0, 1350, 0, "G01S01T01")
    act("10:00", "AAR", "SR", "r14", 1350, 0, 1350, 0, "COMPLETE HAEMOGRAM^, Hb^12.0")
    act("10:30", "AAR", "P", "r14", 1350, 0, 1350, 0, "COMPLETE HAEMOGRAM! HAEMOGLOBIN!", "True")
    ID_Z = act("20:09", "AAR", "M", "r14", 1350, 400, 950, 950, "G01S01T01", "True")
if PART == "same":                                    # + log lines Labmate dropped or changed, odd names, a bill not in our copy
    act("08:15", "AAR", "A", "r1", 100, 0, 100, 0, "G01S01T02", gone=TODAY + " 09:00:00")
    act("08:20", "AAR", "M", "r3", 900, 0, 900, 0, "G01S01T02", alt=TODAY + " 09:00:00", pc="LAB-PC")
    act("08:30", "", "ZZ", "r2", 10, 0, 10, 0, "Hb, ESR;CBC", pc="")
    act("08:31", "MGR", "RM", "r404", 500, 100, 400, 400, "G99S01T01,G01S01T02")
    act("08:32", "MGR", "RM", "r404", 500, 100, 400, 100, "G99S01T01,G01S01T02", pc="SOME-PC 2")
    act("08:40", "AAR", "RA", "r8", 650, 0, 650, 650, "")
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, age, sex, company, cancelled, raw) VALUES ('labpc',"
              "'r15', ?, '1900', 'O''NEIL <B> \"X\"', '5', 'Male', 'NKP & CO', 0, 'not json')", (TODAY + " 08:00:00",))
    act("08:41", "AAR", "A", "r15", 500, 0, 500, 500, "G01S01T02")
    act("08:42", "AAR", "DR", "r15", 500, 0, 500, 500, "G01S01T02")
if PART == "fast":
    L.executescript("CREATE INDEX lm_activity_at ON lm_activity (at); CREATE INDEX lm_activity_ref ON lm_activity (refno);")
    for back in range(20 if os.environ.get("W1398_SMALL") else 140, -1, -1):           # SMALL: the installer's control
        dd = (NOW.date() - dt.timedelta(days=back)).isoformat()
        for n_ in range(45):
            ref_ = "b%d_%d" % (back, n_)
            bill(ref_, str(2000 + n_), "MADE UP", "40", "Male", "")
            for mi, a_ in enumerate(("A", "M", "RA", "SR", "P", "DP") + (("M",) if n_ % 9 == 0 else ()) + (("RD",) if n_ % 20 == 0 else ())):
                cut_ = 200 if mi == 6 and a_ == "M" else 0
                act("%02d:%02d" % (10 + n_ // 5, mi * 7), "AAR", a_, ref_, 850, cut_, 850 - cut_, 850, "G01S01T02,G05S01T01",
                    "True" if mi >= 4 else "False", day=dd)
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

app = Flask("w1398")
lab_door.init(app, lambda: f)
cl = app.test_client()
A = sys.modules.get("lab_activity")
J = A.J
import lab_due as DUE                                                     # noqa: E402


def as_(u):
    WHO["user"] = u


def get(path, u="manoj"):
    as_(u)
    r = cl.get(path)
    return r.status_code, r.get_data(as_text=True)


if PART == "watch":
    def w1():
        a, _ = get("/finance/lab/activity", "manoj")
        b, _ = get("/finance/lab/activity", "bhawna")
        c, _ = get("/finance/lab/activity", "ranjit")
        d, _ = get("/finance/lab/activity", "")
        return (a, b, c, d) == (200, 200, 403, 403), (a, b, c, d)


    safe("W1", w1)


    def w2():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        want = ["Bill deleted", "Money cut after the report was printed", "Receipt amount changed", "Labmate password changed"]
        got = [w for w in want if w in h]
        n = h.count(",'ok',this)\">OK</button>")
        return got == want and n == 4, (got, n)


    safe("W2", w2)


    def w3():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        return ("<b>Ramesh Kumar</b> <span>(…4821) · lab no 1847 · " in h and "Dr Bhatia" in h and "(C-2210)" in h), \
            [x for x in h.split("<b>") if "RAMESH" in x][:1]


    safe("W3", w3)


    def w4():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        return ("The whole bill removed — Hb, Creatinine, ₹850; ₹500 had been received" in h), \
            [x[:200] for x in h.split("What was done: ") if "removed" in x[:60]][:1]


    safe("W4", w4)


    def w5():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        return ("Discount ₹0 → ₹300 · Bill ₹1,200 → ₹900 · Received ₹1,200 → ₹900" in h and "AFTER THE REPORT WAS PRINTED" in h), \
            [x[:200] for x in h.split("What was done: ") if x.startswith("Bill changed")][:2]


    safe("W5", w5)


    def w6():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        ev = h.split("id='evening'")[1] if "id='evening'" in h else ""
        want = ["Full discount (100 %)", "Discount of 52 %", "Report printed 3 times today", "Work from 21:00",
                "Billing under BHA — to confirm", "Bill changed before print", "HbA1c added; bill ₹250 → ₹650"]
        miss = [w for w in want if w not in ev]
        return not miss and "On the evening list · 6" in h, miss or h[h.find("On the evening"):][:60]


    safe("W6", w6)


    def w7():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        s2, h2 = get("/finance/lab/activity?d=%s&login=AAR&act=DP" % TODAY)
        return ("act=DP'>3</a>" in h and "Staff (shared login)" in h and s2 == 200 and h2.count("Report printed again") == 3), \
            (s2, h2.count("Report printed again"))


    safe("W7", w7)


    def w8():
        k = "row|labpc|%d" % ID_D
        as_("ranjit")
        r0 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "ok"}).status_code
        as_("bhawna")
        r1 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "ok"}).status_code
        r2 = cl.post("/finance/lab/api/activity_mark", json={"k": "row|labpc|x; drop", "v": "ok"}).status_code
        r3 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "maybe"}).status_code
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        done = "OK · Bhawna " in h and h.count(",'ok',this)\">OK</button>") == 3
        as_("manoj")
        r4 = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "undo"}).status_code
        _s, h2 = get("/finance/lab/activity?d=%s" % TODAY)
        back = h2.count(",'ok',this)\">OK</button>") == 4
        return (r0, r1, r2, r3, r4) == (403, 200, 400, 400, 200) and done and back, (r0, r1, r2, r3, r4, done, back)


    safe("W8", w8)


    def pushes():
        try:
            with open(STUB, encoding="utf-8") as fh:
                return [json.loads(x) for x in fh if x.strip()]
        except OSError:
            return []


    NOON = NOW.replace(hour=12, minute=0)


    def w9():
        r1 = A.tick(now=NOON)
        p1 = len(pushes())
        c = sqlite3.connect(os.environ["LAB_DB"])
        nid = 900
        c.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, p_charge, disc, net, receipt, bal, printed,"
                  " booked_test) VALUES ('labpc', ?, ?, 'AAR', 'LAB-PC', 'RD', 'r5', 1450, 750, 700, 0, 700, 'False', 'G02S02T07')",
                  (nid, TODAY + " 12:30:00"))
        c.commit()
        c.close()
        r2 = A.tick(now=NOON)
        ps = pushes()
        r3 = A.tick(now=NOON)
        users = sorted(p["user"] for p in ps)
        url = ps[0]["payload"]["url"] if ps else ""
        ok = r1.get("first") and p1 == 0 and r2.get("sent") == 2 and users == ["bhawna", "manoj"] and r3.get("sent") == 0 \
            and url == "/finance/lab/activity?d=%s#k900" % TODAY and "Receipt deleted" in ps[0]["payload"]["title"]
        return ok, (r1, p1, r2, users, url, r3)


    safe("W9", w9)


    def w10():
        n0 = len(pushes())
        a = A.tick(now=NOW.replace(hour=20, minute=35))
        b = A.tick(now=NOW.replace(hour=20, minute=40))
        eve = [p for p in pushes()[n0:] if "evening list" in p["payload"]["title"]]
        return len(eve) == 2 and b.get("sent") == 0 and eve[0]["payload"]["url"].endswith("#evening"), (a, b, len(eve))


    safe("W10", w10)


    def w11():
        n0 = len(pushes())
        c = sqlite3.connect(os.environ["LAB_DB"])
        c.execute("UPDATE lm_activity SET gone_at=? WHERE at LIKE ? AND act IN ('A','P','DP')", (TODAY + " 12:50:00", TODAY + "%"))
        c.commit()
        c.close()
        A.tick(now=NOW.replace(hour=20, minute=45))
        new = pushes()[n0:]
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        return len(new) == 2 and "lines vanished or changed" in new[0]["payload"]["title"] and "Labmate's own log altered" in h, \
            [p["payload"]["title"] for p in new]


    safe("W11", w11)


    def w12():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        _s2, j = get("/finance/lab/api/activity?d=%s" % TODAY)
        blob = h + j + open(STUB, encoding="utf-8").read()
        return PH not in blob and PH[:6] not in blob, "full number found"


    safe("W12", w12)
    def w13():
        md1 = lm_md5()                                 # after the walk's own made-up changes (W9's row, W11's gone_at)
        get("/finance/lab/activity?d=%s" % TODAY)
        get("/finance/lab/api/activity?d=%s" % TODAY)
        A.tick(now=NOW.replace(hour=20, minute=46))
        as_("manoj")
        cl.post("/finance/lab/api/activity_mark", json={"k": "row|labpc|%d" % ID_CP, "v": "check"})
        return lm_md5() == md1 and MD0 != md1, "Labmate's tables changed by the module"


    safe("W13", w13)


    def w14():
        os.makedirs(os.path.join(TMP, "_off"), exist_ok=True)
        open(os.path.join(TMP, "_off", "ACTIVITY_PUSH_OFF"), "w").close()
        r = A.tick(now=NOW.replace(hour=20, minute=50))
        os.remove(os.path.join(TMP, "_off", "ACTIVITY_PUSH_OFF"))
        return r.get("off") is True, r


    safe("W14", w14)


    def w15():
        env = dict(os.environ, PYTHONPATH=LIVE)
        out = subprocess.run([sys.executable, "-B", os.path.join(TO, "lab_activity.py"), "day", TODAY], capture_output=True,
                             text=True, env=env, cwd=TMP).stdout
        return ("red" in out and "RAMESH" not in out and "SUNITA" not in out), out[:200]


    safe("W15", w15)


    def w16():
        rules = set(str(r) for r in app.url_map.iter_rules())
        need = ["/finance/lab/alerts", "/finance/lab/masters", "/finance/lab/desk", "/finance/lab/centre/saran",
                "/finance/api/lab/heartbeat", "/finance/lab/activity"]
        miss = [x for x in need if not any(r.startswith(x) for r in rules)]
        return not miss and getattr(lab_door, "S1363_FAILED", "absent") is None, miss


    safe("W16", w16)


    def w17():
        _s, h = get("/finance/lab/activity?d=%s" % TODAY)
        return "No patient — a login action" in h and "Labmate password changed for this login" in h, "CP line"


    safe("W17", w17)
    done()

if PART == "due":
    def reds_today():
        c = A.ro()
        try:
            m = A.marks(c)
            return [x["key"] for x in A.analyse(c, TODAY)["red"] if x["key"] not in m]
        finally:
            c.close()


    def D1():
        if DUE is None:
            return False, "no lab_due"
        a = DUE.read()
        want = reds_today()
        it = a.get("items") or []
        s = (a.get("sources") or [{}])[0]
        txt = json.dumps(a, ensure_ascii=False)
        return (a.get("ok") is True and s.get("key") == "lab" and s.get("ok") is True and s.get("n") == len(want) >= 3
                and len(it) == 1 and it[0]["url"] == "/finance/lab/activity" and it[0]["what"].endswith(str(len(want)))
                and it[0]["source"] == "lab" and it[0]["state"] == "amber" and it[0]["who"] == ["manoj"]
                and "RAMESH" not in txt and "4821" not in txt and "r1" not in txt), (s, it, len(want))


    safe("D1", D1)


    def D2():
        c = A.ro()
        try:
            bad = []
            for d in (TODAY, OLD, D30, D80, D100):
                a = sorted(x["key"] for x in A.analyse(c, d)["red"])
                b = sorted(A.red_keys(c, d, d).get(d, []))
                if a != b or not a:
                    bad.append((d, a, b))
            return not bad, bad
        finally:
            c.close()


    safe("D2", D2)


    def D4():
        if DUE is None:
            return False, "no lab_due"
        n = DUE.read()["sources"][0]["n"]
        return n == len(reds_today()), n


    safe("D4", D4)


    def D5():
        s, h = get("/finance/lab/activity")
        i = h.find("Still waiting from earlier days")
        part = h[i:]
        return (s == 200 and "Still waiting from earlier days · 3<" in h and part.count("<details class='mo'") >= 2
                and part.count(" open>") == 1 and "%s · 1" % J.dm(D80) in part and "%s · 1" % J.dm(D30) in part
                and not re.search(r"(?<!\d)" + J.dm(D100), part)), (s, h[i:i + 120] if i >= 0 else "no section", part.count("<details"))


    safe("D5", D5)


    def D3():
        if DUE is None:
            return False, "no lab_due"
        as_("manoj")
        for k in reds_today():
            r = cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": "ok"})
            if r.status_code != 200:
                return False, ("mark", r.status_code)
        a = DUE.read()
        return a["ok"] and a["sources"][0]["n"] == 0 and a["items"] == [], a


    safe("D3", D3)


    def D6():
        if DUE is None:
            return False, "no lab_due"
        keep = A.ro

        def boom(*_a, **_k):
            raise RuntimeError("made-up fault")
        A.ro = boom
        DUE._kept.update(sig=None, ans=None)
        try:
            a = DUE.read()
        finally:
            A.ro = keep
        return (a["ok"] is False and a["items"] == [] and a["sources"][0]["ok"] is False
                and "made-up fault" in (a["sources"][0]["error"] or "")), a


    safe("D6", D6)


    def D7():
        if DUE is None:
            return False, "no lab_due"
        p = os.environ["LAB_DB"]
        h0 = hashlib.md5(open(p, "rb").read()).hexdigest()
        DUE._kept.update(sig=None, ans=None)
        t = time.time()
        a = DUE.read()
        dt_ = time.time() - t
        h1 = hashlib.md5(open(p, "rb").read()).hexdigest()
        return a["ok"] and h0 == h1 and dt_ < 1.0 and lm_md5() == MD0, (h0 == h1, round(dt_, 3))


    safe("D7", D7)


    def D8():
        LD = sys.modules["lab_door"]
        bad = [n for n in dir(LD) if n.startswith("S1") and n.endswith("_FAILED") and getattr(LD, n) is not None]
        return not bad, bad


    safe("D8", D8)
    done()

if PART == "back":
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
        a = [tuple(x[k] for k in F) for x in ref_waiting()]
        c = A.ro()
        try:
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
    done()

if PART == "cards":
    import html.parser                                                        # noqa: E402
    import shutil                                                             # noqa: E402


    def card(h, aid):
        i = h.find("id='k%d'" % aid)
        if i < 0:
            return ""
        j = h.find("<div class='ac", i + 5)
        return h[i:j if j > 0 else i + 6000]


    class Handlers(html.parser.HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.got = []

        def handle_starttag(self, tag, attrs):
            for k, v in attrs:
                if k.startswith("on") and v is not None:
                    self.got.append(v)


    def bad_handlers(h):
        p = Handlers()
        p.feed(h)
        codes = p.got
        node = shutil.which("node")
        if not node or not codes:
            return [], len(codes)
        src = ("const a=JSON.parse(require('fs').readFileSync(0,'utf8'));const bad=[];"
               "for(const c of a){try{new Function('event',c)}catch(e){bad.push(c)}}process.stdout.write(JSON.stringify(bad))")
        r = subprocess.run([node, "-e", src], input=json.dumps(codes), capture_output=True, text=True, timeout=60)
        return (json.loads(r.stdout or "[]") if r.returncode == 0 else ["node failed"]), len(codes)


    def page():
        return get("/finance/lab/activity")


    def tbl(qs=""):
        return get("/finance/lab/activity/table" + qs)


    def C1():
        s, h = page()
        k = card(h, ID_D)
        want = ["<b>Bill deleted</b><span class='cd'>D</span>", "BHA · Lab PC · %s, 14:32" % A.nice_day(TODAY),
                "<b>Ramesh Kumar</b> <span>(…4821) · lab no 1847 · ", "<div class='adr'>Dr Bhatia</div>",
                "THE WHOLE BILL REMOVED · AFTER THE REPORT WAS PRINTED", "The bill&#x27;s day" if "&#x27;" in k else "The bill's day",
                "<span class='tw2 fl'>Bill deleted · BHA</span>", ">OK</button>", ">Check</button>"]
        miss = [w for w in want if w not in k]
        return s == 200 and not miss and "RAMESH" not in k, (miss, k[:700])


    safe("C1", C1)


    def C2():
        s, h = page()
        k = card(h, ID_Z)
        return ("<b>Zahid Madeup</b>" in k and k.count("4447") == 1 and "Dr Manoj Kumar Agarwal" in k and "M.B.B.S" not in k), k[:600]


    safe("C2", C2)


    def C3():
        s, h = page()
        k = card(h, ID_Z)
        return ("BILL CHANGED · AFTER THE REPORT WAS PRINTED" in k and "Discount ₹0 → ₹400 · Bill ₹1,350 → ₹950 · Received ₹0 → ₹950" in k
                and "<div class='as'>Same tests</div>" in k and "Report printed" in k and "Report values saved" in k), k[:900]


    safe("C3", C3)


    def C4():
        s, h = page()
        return card(h, ID_BR11) == "" and card(h, ID_CR13) == "", (card(h, ID_BR11)[:100], card(h, ID_CR13)[:100])


    safe("C4", C4)


    def C5():
        s, h = tbl()
        i_l, i_c = h.find(">LOGIN<"), h.find(">WHAT WAS DONE<")
        s2, hb = tbl("?login=BHA")
        s3, hd = tbl("?code=D")
        s4, hq = tbl("?q=1865")
        rows = lambda x: x.count("<tr") - 1
        return (s == 200 and 0 <= i_l < i_c and "<b>AAR</b>&nbsp;· Staff (shared login) · " in h and "<b>BHA</b>&nbsp;· Dr Bhawna · " in h
                and "<b>MGR</b>&nbsp;· Dr Manoj · " in h and "<b>D</b>&nbsp;· Bill deleted · " in h
                and "<b>BR</b>&nbsp;· Booking amount reduced · " in h and s2 == 200 and rows(hb) >= 1
                and all(("BHA · " in r) for r in hb.split("<tr")[2:]) and s3 == 200 and rows(hd) >= 1
                and all(("color:#a10b45'>D<" in r) for r in hd.split("<tr")[2:]) and rows(hq) == 1 and "Zahid Madeup" in hq), (
            rows(hb), rows(hd), rows(hq), i_l, i_c)


    safe("C5", C5)


    def C6():
        s, h = tbl("?code=M")
        keys = [x.split("'")[0] for x in h.split("data-wk='")[1:]]
        as_("ranjit")
        r0 = cl.post("/finance/lab/api/activity_mark_many", json={"keys": keys, "v": "ok"}).status_code
        as_("manoj")
        r1 = cl.post("/finance/lab/api/activity_mark_many", json={"keys": ["row|labpc|1; drop"], "v": "ok"}).status_code
        r2 = cl.post("/finance/lab/api/activity_mark_many", json={"keys": keys, "v": "ok"})
        s2, h2 = tbl("?code=M")
        s3, h3 = tbl("?code=M&st=ok")
        s4, h4 = tbl("?code=D")
        return (len(keys) >= 2 and r0 == 403 and r1 == 400 and r2.status_code == 200 and (r2.get_json() or {}).get("n") == len(keys)
                and "Nothing for this choice" in h2 and h3.count("OK · Manoj") == len(keys) and "data-wk='" in h4), (
            len(keys), r0, r1, r2.status_code, h3.count("OK · Manoj"))


    safe("C6", C6)


    def C7():
        s, h = page()
        s2, h2 = tbl("?st=all")
        b1, n1 = bad_handlers(h)
        b2, n2 = bad_handlers(h2)
        return not b1 and not b2 and n1 >= 3 and n2 >= 3, (b1[:2], b2[:2], n1, n2)


    safe("C7", C7)


    def C8():
        LD = sys.modules["lab_door"]
        bad = [n for n in dir(LD) if n.startswith("S1") and n.endswith("_FAILED") and getattr(LD, n) is not None]
        return not bad, bad


    safe("C8", C8)
    done()

URL = "/finance/lab/activity"
if PART == "same":
    D = [(NOW.date() - dt.timedelta(days=k)).isoformat() for k in (1, 5, 10, 30, 80, 100)]

    def chain(fn):
        """a view's wraps, outermost first, by file and name"""
        out = []
        while fn is not None and len(out) < 20:
            co = getattr(fn, "__code__", None)
            out.append("%s:%s" % (os.path.basename(co.co_filename), co.co_name) if co else type(fn).__name__)
            inner = [x.cell_contents for x in (getattr(fn, "__closure__", None) or ()) if callable(x.cell_contents)
                     and hasattr(x.cell_contents, "__code__")]
            fn = inner[0] if inner else None
        return [re.sub(r"^lab_activity.py:.*", "lab_activity.py", x) for x in out]

    def dump():
        got = {"pages": {}, "json": {}}
        urls = ([URL, URL + "?d=bad"] + [URL + "?d=" + d for d in [TODAY] + D]
                + [URL + "?d=%s&login=%s&act=%s" % (TODAY, lg, ac) for lg, ac in (("AAR", ""), ("AAR", "DP"), ("BHA", "D"),
                                                                                   ("", "M"), ("ZZZ", "A"))]
                + [URL + "/table" + q for q in ("", "?st=all", "?st=ok", "?st=check", "?login=BHA", "?code=BR", "?code=M&login=AAR",
                                                "?q=1865", "?q=madeup&st=all", "?q=nobody", "?from=%s&to=%s" % (TODAY, D[2]),
                                                "?from=x&to=y&st=zz", "?st=all&code=cp", "?q=%3Cb%3E")])

        def take(tag):
            for x in urls:
                s, h = get(x)
                got["pages"][tag + x] = [s, re.sub(r"<style>.*?</style>", "<style/>", h, flags=re.S)]
            for d in [TODAY] + D:
                got["json"][tag + d] = cl.get("/finance/lab/api/activity?d=" + d).get_json()
            DUE._kept.update(sig=None, ans=None)
            z = DUE.read()
            got["json"][tag + "due"] = [z["items"], z["sources"][0]["n"], z["sources"][0]["ok"]]
        take("before ")
        as_("bhawna")
        hh = get(URL + "/table?st=all", "bhawna")[1]
        ks = [x.split("'")[0] for x in hh.split("data-wk='")[1:]]
        got["json"]["marks"] = [cl.post(p, json=b).status_code for p, b in (
            (URL.replace("/lab/", "/lab/api/") + "_mark", {"k": ks[0], "v": "ok"}),
            (URL.replace("/lab/", "/lab/api/") + "_mark", {"k": ks[1], "v": "check"}),
            (URL.replace("/lab/", "/lab/api/") + "_mark", {"k": ks[2], "v": "ok"}),
            (URL.replace("/lab/", "/lab/api/") + "_mark", {"k": ks[2], "v": "undo"}),
            (URL.replace("/lab/", "/lab/api/") + "_mark", {"k": ks[2]}), (URL.replace("/lab/", "/lab/api/") + "_mark", {}),
            (URL.replace("/lab/", "/lab/api/") + "_mark_many", {"keys": ks[3:6], "v": "ok"}),
            (URL.replace("/lab/", "/lab/api/") + "_mark_many", {"keys": ks[6:7], "v": "undo"}),
            (URL.replace("/lab/", "/lab/api/") + "_mark_many", {"keys": ks[-3:], "v": "check"}),
            (URL.replace("/lab/", "/lab/api/") + "_mark_many", {"keys": [], "v": "ok"}))]
        c = sqlite3.connect(os.environ["LAB_DB"])
        got["json"]["stored"] = c.execute("SELECT akey, verdict, who FROM lab_act_mark ORDER BY akey").fetchall()
        c.execute("UPDATE lab_act_mark SET at=?", (TODAY + " 12:34:56",))
        c.commit()
        take("after ")
        c.close()
        for hm_ in ((12, 0), (20, 35)):
            c = A.ro()
            w = A.wanted(c, NOW.replace(hour=hm_[0], minute=hm_[1]))
            c.close()
            for _k, _u, p in w:
                p.pop("ts")
            got["json"]["wanted %d" % hm_[0]] = w
        got["routes"] = sorted("%s %s %s" % (r, ",".join(sorted(r.methods)), r.endpoint) for r in app.url_map.iter_rules())
        got["chains"] = dict((ep, chain(fn)) for ep, fn in app.view_functions.items())
        got["failed"] = list((n_, getattr(lab_door, n_)) for n_ in vars(lab_door) if n_.startswith("S1") and n_.endswith("_FAILED"))
        LBS = sys.modules["lab_bhawna"]
        got["binds"] = dict((n_, chain(fn)) for n_, fn in (
            ("centre_of_ref", J.centre_of_ref), ("_bal_row", J._bal_row), ("hand_over", J.hand_over), ("bk_day_items",
             J.bk_day_items), ("modules", LBS.W.modules), ("staff_data", LBS.staff_data), ("offtime_rows", LBS.offtime_rows),
            ("_signed", lab_door._signed), ("_thin_names", lab_door._thin_names), ("_w_finish", lab_door._w_finish)))
        got["after"] = [chain(x) for v in app.after_request_funcs.values() for x in v]
        return json.loads(json.dumps(got, ensure_ascii=False))

    if os.environ.get("W1398_DUMP"):
        with open(os.environ["W1398_DUMP"], "w", encoding="utf-8") as fh:
            json.dump(dump(), fh, ensure_ascii=False)
        done()
    X = os.path.join(TMP, "old.json")
    rr = run_part("same", WAS, X)
    new = dump()
    with open(X, encoding="utf-8") as fh:
        old = json.load(fh)

    # the one wording the fold changes: a changed / vanished log line is now laid beside the BILL line before it, as the cards are
    def norm(s):
        return re.sub(r"(Labmate&#x27;s own log line of|Labmate's own log line of) .*? is (?=no longer in|different in)", r"\1 * is ", s)

    def S1():
        bad = [k for k in old["pages"] if [old["pages"][k][0], norm(old["pages"][k][1])] != [new["pages"][k][0], norm(new["pages"][k][1])]]
        w = ""
        if bad:
            a, b = norm(old["pages"][bad[0]][1]), norm(new["pages"][bad[0]][1])
            i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
            w = "OLD ..%s | NEW ..%s" % (a[max(0, i - 40):i + 80], b[max(0, i - 40):i + 80])
        big = max(len(v[1]) for v in new["pages"].values())
        return (not bad and len(old["pages"]) == len(new["pages"]) >= 50 and big > 100000
                and any("Labmate's own log altered" in v[1] for v in new["pages"].values())), (len(bad), bad[:3], w)

    def S2():
        bad = [k for k in old["json"] if norm(json.dumps(old["json"][k], ensure_ascii=False)) != norm(json.dumps(new["json"][k], ensure_ascii=False))]
        n_ = len(new["json"]["wanted 20"])
        return (not bad and new["json"]["marks"] == [200, 200, 200, 200, 400, 400, 200, 400, 200, 200] and n_ >= 10), (
            bad[:4], new["json"]["marks"], n_, [(old["json"][k], new["json"][k]) for k in bad[:1]])

    def S3():
        return (old["routes"] == new["routes"] and len(new["routes"]) > 60 and old["chains"].keys() == new["chains"].keys()
                and old["chains"] == new["chains"]), ([k for k in old["chains"] if old["chains"][k] != new["chains"].get(k)][:5],
                                                      len(old["routes"]), len(new["routes"]))

    def S4():
        return (old["failed"] == new["failed"] and len(new["failed"]) == 13 and not any(x[1] for x in new["failed"])
                and old["binds"] == new["binds"] and old["after"] == new["after"]), (old["failed"], new["failed"], [
                    (k, old["binds"][k], new["binds"][k]) for k in old["binds"] if old["binds"][k] != new["binds"][k]][:2])
    for k_, fn_ in (("S1", S1), ("S2", S2), ("S3", S3), ("S4", S4)):
        safe(k_, fn_)
    done()

if PART == "fast":
    def names_():
        c = sqlite3.connect(os.environ["LAB_DB"])
        z = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='lm_activity'")]
        c.close()
        return z

    def F1():
        n0 = "lm_activity_bill" in names_()
        A.tick(now=NOW.replace(hour=12, minute=0))
        return not n0 and "lm_activity_bill" in names_(), (n0, names_())

    def F2():
        """every statement the pages ask of the log: by the bill index or the time index, never the whole log"""
        asked = set()
        keep = sqlite3.connect

        def spy(*a, **k):
            c = keep(*a, **k)
            c.set_trace_callback(lambda q: asked.add(q) if "lm_activity" in q and "sqlite_master" not in q else None)
            return c
        sqlite3.connect = spy
        try:
            get(URL)
            get(URL + "/table")
            c = J.con()
            J.entry_info(c, "labpc", "b3_0")
            c.execute("CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT)")
            c.execute("INSERT INTO lm_report VALUES ('labpc','b3_0','Y',?)", (TODAY + " 09:00:00",))
            J.print_info(c, "labpc", "b3_0")
            c.close()
        finally:
            sqlite3.connect = keep
        c = sqlite3.connect(os.environ["LAB_DB"])
        bad, n_ = [], 0
        for q in asked:
            if not q.lstrip().upper().startswith("SELECT"):
                continue
            n_ += 1
            p = " ".join(r[3] for r in c.execute("EXPLAIN QUERY PLAN " + q))
            if not ("lm_activity_bill (source=? AND refno=?" in p or "lm_activity_at (at>" in p):
                bad.append((q[-110:], p))
        c.close()
        return not bad and n_ > 50, (n_, len(bad), bad[:2])

    def F3():
        return lm_md5() == MD0, "Labmate's rows changed"

    def F4():
        t = []
        for x in (URL, URL + "/table"):
            t0 = time.time()
            s, h = get(x)
            t.append(round(time.time() - t0, 2))
            if s != 200 or len(h) < 50000:
                return False, (x, s, len(h))
        print("F4 times on a log of %d lines: the cards %.2f s, the table %.2f s" % (NID[0] - 100, t[0], t[1]))
        return max(t) < 4.0, t
    for k_, fn_ in (("F1", F1), ("F2", F2), ("F3", F3), ("F4", F4)):
        safe(k_, fn_)
    done()
