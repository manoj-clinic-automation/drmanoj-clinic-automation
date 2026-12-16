#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1295.py -- S1295_LAB_TAT_CODES (NK Pathology, session 694). Walks the kit's lab_journey.py and
lab_masters_page.py on a MADE-UP lab.db (Labmate's masters in the live lm_master shape, bills, bill_tests) and a made-up
masters_sources.json (the outsource list's short names) through the real Flask mount. No server file, no real data.
  python3 walk_s1295.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1295_")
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


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date().isoformat()
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
T = [("G09", "S01", "T01", "URINE CULTURE AND SENSITIVITY REPORT", "600", "2"), ("G06", "S01", "T35", "VITAMIN D", "1400", "0"),
     ("G01", "S01", "T13", "ESR (WINTROBE)", "100", "0"), ("G01", "S01", "T12", "ESR (WGN)", "100", "0"),
     ("G02", "S01", "T06", "BLOOD SUGAR RANDOM", "100", "0")]
L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, cancelled INTEGER, PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
""")
for i, (g, s, t, d, ch, rd) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": ch, "Reptday": rd, "booked_code": ""})))
for i, code in enumerate(["G09S01T01", "G06S01T35", "G01S01T13", "G02S01T06"]):
    L.execute("INSERT INTO bills VALUES ('labpc', ?, ?, ?, 'MADE UP', 0)", ("r%d" % i, D0 + " 00:00:00", str(i + 1)))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", ("r%d" % i, code))
L.commit()
L.close()
with open(os.environ["LAB_MASTERS_SRC"], "w", encoding="utf-8") as fh:
    json.dump({"sources": {"tat": {"rows": [
        {"by": "SRL", "key": "urine c s", "name": "URINE C/S", "time": "3 days"},
        {"by": "In-house", "key": "vitamin d", "name": "VIT D", "time": "1 day"},
        {"by": "In-house", "key": "esr", "name": "ESR", "time": "2 hours"},
        {"by": "SRL", "key": "lh", "name": "LH", "time": "same day"},
        {"by": "SRL", "key": "psa", "name": "PSA", "time": "1 day"}]}}}, fh)


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master"):
        h.update(json.dumps(c.execute("SELECT * FROM %s ORDER BY 1, 2" % t).fetchall()).encode())
    c.close()
    return h.hexdigest()


M0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_masters_page as P                                              # noqa: E402

app = Flask("w1295")
lab_door.init(app, lambda: f)
cl = app.test_client()


def as_(u):
    WHO["user"] = u


def post(j):
    r = cl.post("/finance/lab/masters/api", data=json.dumps(j), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


def tl(ref):
    J._TM["sig"] = None
    c = J.con()
    try:
        return J.tests_of(c, "labpc", ref)[0]
    finally:
        c.close()


# ---- Q1 before the map: the list's short names meet nothing -- the culture is not SRL, no agreed time
u0, v0 = tl("r0"), tl("r1")
check("Q1", u0[3] is False and v0[2] != 6, (u0, v0))

# ---- Q2 the install's data step: the first map, only codes Labmate carries; a second run adds nothing
n1 = P.seed_tat_codes()
n2 = P.seed_tat_codes()
c = P.con_ro()
seeded = P.tat_code_answers(c)
c.close()
check("Q2", n1 == 3 and n2 == 0 and sorted(seeded) == ["esr", "urine c s", "vit d"] and seeded["urine c s"]["srl"] is True and
      seeded["esr"]["codes"] == ["G01S01T12", "G01S01T13"] and "lh" not in seeded and "psa" not in seeded, (n1, n2, seeded))

# ---- Q3 after the map: the culture carries the list's SRL mark; Vitamin D (in-house) does not
u1, v1 = tl("r0"), tl("r1")
check("Q3", u1[3] is True and v1[3] is False and tl("r3")[3] is False, (u1, v1))

# ---- Q4 an agreed time on a short-named row now reaches the Labmate test (VIT D 6 h; ESR 1 h on both its codes)
as_("manoj")
a1 = post({"a": "tat", "key": "vit d", "value": "6 h"})
a2 = post({"a": "tat", "key": "esr", "value": "1 h"})
check("Q4", a1[1].get("ok") and a2[1].get("ok") and tl("r1")[2] == 6 and tl("r2")[2] == 1, (a1, a2, tl("r1"), tl("r2")))

# ---- Q5 the Report times tab: the Labmate test column, the names met, the row not met marked
r = cl.get("/finance/lab/masters?tab=times")
h = r.get_data(as_text=True)
check("Q5", r.status_code == 200 and "<th>Labmate test</th>" in h and "URINE CULTURE AND SENSITIVITY REPORT" in h and
      "not met to a Labmate test" in h and "ESR (WGN)" in h, r.status_code)

# ---- Q6 typed codes: a code Labmate lacks refused; LH met by hand; a stranger 403; Labmate's tables untouched
b1 = post({"a": "tat_code", "key": "lh", "codes": "G99S99T99"})
b2 = post({"a": "tat_code", "key": "lh", "codes": "g02s01t06"})
b3 = post({"a": "tat_code", "key": "nope", "codes": "G02S01T06"})
as_("shivani")
b4 = post({"a": "tat_code", "key": "lh", "codes": "G02S01T06"})
as_("manoj")
check("Q6", not b1[1].get("ok") and b2[1].get("ok") and not b3[1].get("ok") and b4[0] == 403 and tl("r3")[3] is True and
      lm_md5() == M0, (b1, b2, b3, b4, tl("r3")))

# ---- Q7 cleared, then the old Undo puts the map back -- the journey follows each time (its cache keyed on the answers)
b5 = post({"a": "tat_code", "key": "urine c s", "codes": ""})
s5 = tl("r0")[3]
c = P.con_ro()
rid = c.execute("SELECT id FROM lab_answer WHERE kind='m_tat' AND field='code' AND key='urine c s' AND status IS NULL"
                " ORDER BY id DESC").fetchone()[0]
c.close()
b6 = post({"a": "undo", "id": rid})
s6 = tl("r0")[3]
check("Q7", b5[1].get("ok") and s5 is False and b6[1].get("ok") and s6 is True, (b5, s5, b6, s6))

# ---- Q8 the other actions still reach their doors (a rate on the S1293 door; the old 'sent')
x1 = post({"a": "sent"})
x2 = post({"a": "bulk", "rule": "b9", "n": 1})
check("Q8", x1[1].get("ok") and not x2[1].get("ok") and "Unknown rule" in (x2[1].get("error") or ""), (x1, x2))

print("WALK %d/%d" % (sum(RES), len(RES)))
