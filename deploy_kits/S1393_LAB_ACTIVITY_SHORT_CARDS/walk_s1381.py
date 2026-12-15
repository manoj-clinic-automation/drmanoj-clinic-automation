#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1381.py -- S1381_LAB_SARAN_START (NK Pathology, session 709, 15-Dec-2026): Saran Hospital's account starts at
the setting lab.saran.start (his word 18:27: September 2026), through the real Flask mount on a MADE-UP lab.db and
finance.db (S1376's harness). No server file, no real data.
  R1 no setting: the account starts 2026-09 -- an August bill is not on it, October's is, nothing carried in .
  R2 setting 2026-11: October gone at once (the kept copy follows the setting) . R3 a bad setting -> 2026-09 .
  R4 setting 2026-08: August on, carried into October . R5 the statement refuses a month before the start (its
  default month instead), opens October . R6 Saran's August bill stays off the patient lists (the centre's, as before).
  python3 -B walk_s1381.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'WALK n/m' last."""
import datetime as dt
import json
import os
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1381_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
os.environ["LAB_PUSH_STUB"] = os.path.join(TMP, "pushes.jsonl")
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
os.environ["LAB_DTH_DB"] = os.path.join(TMP, "dth", "lab.db")
os.environ["LAB_BEAT_DTH"] = os.path.join(TMP, "lab_heartbeat_dth.json")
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

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"), ("lab.desk.logins", "bhawna"), ("lab.journey.on", "1"),
    ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.reception.logins", "shivani,shavez"),
    ("lab.journey.since", (NOW.date() - dt.timedelta(days=5)).isoformat())])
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
CREATE TABLE lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT, reporting TEXT,
 promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
for i, (g, s, t, d) in enumerate([("G01", "S01", "T02", "HAEMOGLOBIN"), ("G03", "S01", "T11", "URINE CULTURE")]):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": "100", "Reptday": "3" if g == "G03" else "0",
         "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])


def day_ago(n):
    return (NOW.date() - dt.timedelta(days=n)).isoformat()


def bb(ref, day, srl, name, printed=False, code="G01S01T02"):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled)"
              " VALUES ('labpc', ?, ?, ?, ?, '1 NKP', 900, 900, 0, 0)", (ref, day + " 08:%02d:00" % (int(srl) % 60),
                                                                           str(srl), name))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, code))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                  (ref, day + " 09:00:00"))
    L.commit()


L.close()

from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

app = Flask("w1381")
lab_door.init(app, lambda: f)
cl = app.test_client()
LC = sys.modules.get("lab_centre")
import lab_journey as _J                                                  # noqa: E402
_L = sqlite3.connect(os.environ["LAB_DB"])
for ref, day, srl, bal in (("sa8", "2026-08-10", 61, 500), ("sa10", "2026-10-12", 62, 700)):
    _L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, refby, net, receipt, bal, cancelled)"
               " VALUES ('labpc', ?, ?, ?, 'SARAN MADE UP', '', 'G.S. KHANDUJA, M.B.B.S.', ?, 0, ?, 0)",
               (ref, day + " 10:00:00", str(srl), bal, bal))
    _L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, 'G01S01T02')", (ref,))
_L.commit()
_L.close()


def put(v):
    f.execute("DELETE FROM setting WHERE key='lab.saran.start'")
    if v is not None:
        f.execute("INSERT INTO setting VALUES ('lab.saran.start', ?, NULL)", (v,))
    f.commit()


def acc():
    c = _J.con()
    try:
        return dict((r["month"], r) for r in LC.account(c))
    finally:
        c.close()


def R1():
    put(None)
    a = acc()
    return (min(a) >= "2026-09" and "2026-08" not in a and a.get("2026-10", {}).get("due") == 700
            and a["2026-10"]["carry_in"] == 0), sorted(a.items())[:3]


safe("R1", R1)


def R2():
    put("2026-11")
    a = acc()
    return "2026-10" not in a and min(a or {"9": 0}) >= "2026-11", sorted(a)


safe("R2", R2)


def R3():
    put("Sept")
    a = acc()
    return "2026-08" not in a and "2026-10" in a, sorted(a)


safe("R3", R3)


def R4():
    put("2026-08")
    a = acc()
    return (a.get("2026-08", {}).get("due") == 500 and a.get("2026-10", {}).get("carry_in") == 500), sorted(a.items())[:3]


safe("R4", R4)


def R5():
    put("2026-10")
    WHO["user"] = "manoj"
    h8 = cl.get(LC.PAGE + "?m=2026-09").get_data(as_text=True)
    hd = cl.get(LC.PAGE).get_data(as_text=True)
    h10 = cl.get(LC.PAGE + "?m=2026-10").get_data(as_text=True)
    st = cl.get(LC.PAGE + "?m=2026-10").status_code
    return st == 200 and h8 == hd and h10 != hd and "700" in h10, (st, h8 == hd, h10 != hd)


safe("R5", R5)


def R6():
    put("2026-09")
    c = _J.con()
    try:
        b = c.execute("SELECT refby, company FROM bills WHERE refno='sa8'").fetchone()
        return LC.is_saran(b[0], b[1]) and _J.centre_of_ref(b[0], b[1]) == "Saran Hospital", _J.centre_of_ref(b[0], b[1])
    except TypeError:
        return False, "centre_of_ref signature"
    finally:
        c.close()


safe("R6", R6)
print("WALK %d/%d" % (sum(RES), len(RES)))
