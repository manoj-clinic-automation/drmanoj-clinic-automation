#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1440.py -- S1440_LAB_BLANK_RESAVE (NK Pathology, session 730, 17-Dec-2026), through the real Flask mount on MADE-UP databases
(the scaffold of walk_s1433). python3 -B walk_s1440.py <to/ folder> <the folder with the other live lab files> -> 'WALK n/m'.
  R1 his bill of 17-Dec: made, five tests added, saved again with a blank list: named on every page, no 'not entered' . R2 two blank saves
  R3 the tests taken off (the charge falls): still 'not entered' . R4 the charge changed with a blank list: nothing is guessed
  R5 a later list after a blank one wins . R6 a free bill, charge 0 all along . R7 the activity page: no test 'removed' by a blank save,
  not on the evening list for it; a real removal is still told . R8 the old alert closes by itself . R9 an empty log: as before
  R10 a bill with its lines: untouched . L1 Labmate untouched"""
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
OUT = os.environ.get("W1440_OUT")
TMP = tempfile.mkdtemp(prefix="w1440_")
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
    ("lab.collect.on", "1"), ("lab.journey.since", iso(3)), ("lab.backlog.cut", iso(3)), ("lab.backlog.until", iso(-5)),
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
MASTER = (("G01", "S01", "T01", "CBC", "CBC"), ("G02", "S01", "T13", "TOTAL BILIRUBIN", "T Bil"), ("G02", "S01", "T14", "Direct Bilirubin", "Conj"),
          ("G02", "S01", "T15", "Indirect Bilirubin", "Unc"), ("G05", "S01", "T27", "PAP SMEAR REPORT", "PAP"),
          ("G09", "S01", "T03", "PUS CULTURE AND SENSITIVITY REPORT", "PUS CULTURE"), ("G15", "S01", "T52", "ULTRASOUND GUIDED FNAC", "ULTRASOUND GUIDED FNAC"),
          ("G20", "S02", "T01", "FINE NEED.ASPIRATION CYTOLOGY", "FNAC"), ("G20", "S01", "T01", "HISTOPATHOLOGY TISSUE", "HISTOPATHOLOGY TISSUE"),
          ("G20", "S01", "T03", "HISTOPATHOLOGY TISSUE (A+B)", "HISTOPATHOLOGY TISSUE (A+B)"), ("G02", "S09", "T01", "FNAC OLD", "PAP"))
for i, (g, sg, t, nm, sh) in enumerate(MASTER):
    CODE[nm] = g + sg + t
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": g, "subgroup": sg, "Tgrpcod": t, "Desc": nm, "Shortname": sh, "Charge": "100",
              "Reptday": "2" if "CULTURE" in nm else "0", "TestNotInUse": "True" if nm == "FNAC OLD" else "False"})))
L.execute("INSERT INTO lm_master VALUES ('subgroup',0,?)", (json.dumps({"Group": "G03", "Tgrpcod": "S01", "Desc": "URINE ROUTINE", "Shortname": "UR/M", "Reptday": "0"}),))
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


AID = [0]


def log(bk, *rows):
    """lines of Labmate's own log: (act, the tests as it writes them, the hour, the charge)"""
    c = sqlite3.connect(os.environ["LAB_DB"], timeout=20)
    for act, words, hm, ch in rows:
        AID[0] += 1
        c.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, bill_date, srlno, p_charge, disc, net, receipt, bal, booked_test) VALUES "
                  "('labpc',?,?,'AAR','LAB',?,?,?,'1',?,0,?,?,0,?)", (9000 + AID[0], "%s %s:00" % (iso(0), hm), act, bk.split("|")[1], iso(0), ch, ch, ch, words))
    c.commit()
    c.close()


B = {}
B["his"] = bill(0, "09:00", 1, "HORMONE ONE", (), net=3100)
B["two"] = bill(0, "09:05", 2, "BLANK TWICE", (), net=1200)
B["off"] = bill(0, "09:10", 3, "TAKEN OFF", (), net=0)
B["chg"] = bill(0, "09:15", 4, "CHARGE MOVED", (), net=900)
B["lat"] = bill(0, "09:20", 5, "LATER LIST", (), net=1500)
B["fre"] = bill(0, "09:25", 6, "FREE ONE", (), net=0)
B["emp"] = bill(0, "09:30", 7, "NOTHING ONE", (), net=500)
B["lin"] = bill(0, "09:35", 8, "HAS LINES", ("CBC",), net=900)
L.commit()
L.close()
DL.commit()
DL.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_receipt_user", "lm_report", "lm_activity"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


with open(BEAT, "w", encoding="utf-8") as fh:
    json.dump({"received_ts": int(time.time()) - 60}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_one_exam as _X1471                                              # noqa: E402 -- S1471: this walk speaks Labmate's names; walk_s1471 holds the cards' names
_X1471.card = lambda n, code=None: _X1471.say(n)
import lab_staff as LS                                                    # noqa: E402
import lab_look as LK                                                     # noqa: E402
import lab_journey_web as W                                               # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1440")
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


def rep(p="r/reports"):
    return text(get("shivani", p)[1].split("id='dhoondo'")[0])



def row_of(nm, u="shivani", p="r/reports"):
    h = get(u, p)[1]
    return next((H.unescape("<div class='kr'" + x.split("<section")[0]) for x in h.split("<div class='kr'")[1:] if nm in x), "")


def it(k):
    c = J.con()
    try:
        return J.item_of(c, None, B[k])
    finally:
        c.close()


def give(k, to="मरीज़", **kw):
    return api(dict({"a": "handover", "bk": B[k], "to": to}, **kw))


def lists(nm):
    return [bool(row_of(nm, u, p)) for u, p in (("shivani", "r/reports"), ("shivani", "r"), ("ranjit", "pending"), ("bhawna", "desk"))]


ALERTS0 = None


def notest_open():
    c = J.con()
    try:
        return sorted(r[0] for r in c.execute("SELECT akey FROM lab_alert WHERE akey LIKE '%|notest|%' AND seen_at IS NULL"))
    finally:
        c.close()


J.tick()                                                                   # the log has not come yet: every bill with no line rings
ALERTS0 = notest_open()
FIVE = "FSH |L.H.|PROLACTIN|T3,T4,TSH|E2 (J)"
log(B["his"], ("A", "", "09:00", 0), ("M", FIVE, "09:01", 3100), ("M", "", "09:02", 3100))
log(B["two"], ("A", "", "09:05", 0), ("M", "CBC|PAP", "09:06", 1200), ("RA", "", "09:07", 1200), ("M", "", "09:08", 1200), ("M", " ", "09:09", 1200))
log(B["off"], ("A", "", "09:10", 0), ("M", "PAP", "09:11", 800), ("M", "", "09:12", 0))
log(B["chg"], ("A", "", "09:15", 0), ("M", "PAP", "09:16", 800), ("M", "", "09:17", 900))
log(B["lat"], ("M", "CBC", "09:20", 500), ("M", "", "09:21", 500), ("M", "HISTOPATHOLOGY TISSU", "09:22", 1500), ("M", "", "09:23", 1500))
log(B["fre"], ("A", "", "09:25", 0), ("M", "CBC", "09:26", 0), ("M", "", "09:27", 0))
log(B["emp"], ("A", "", "09:30", 500), ("M", "", "09:31", 500))
log(B["lin"], ("M", "PAP", "09:36", 900), ("M", "", "09:37", 900))
MD0 = lm_md5()


def tt(k):
    return [t[:2] for t in it(k)["tests"]]


def nm(k):
    return [x[1] for x in tt(k)]


def pages(name):
    return [text(row_of(name, u, p)) for u, p in (("shivani", "r"), ("ranjit", "pending"), ("bhawna", "desk"))]


def R1():
    d, r = it("his"), pages("HORMONE ONE")
    return nm("his") == ["FSH", "L.H.", "PROLACTIN", "T3,T4,TSH", "E2 (J)"] and not d["no_test"] and r[2] and "PROLACTIN" in r[2].upper() and \
        not any("not entered" in x or "चुनें" in x or "not in yet" in x for x in r), (nm("his"), r)


def R2():
    return nm("two") == ["CBC", "PAP SMEAR REPORT"], tt("two")


def R3():
    return nm("off") == [] and it("off")["no_test"], tt("off")


def R4():
    return nm("chg") == [] and it("chg")["no_test"] and "Test not entered" in text(row_of("CHARGE MOVED", "bhawna", "desk")), tt("chg")


def R5():
    return nm("lat") == ["HISTOPATHOLOGY TISSUE"], tt("lat")


def R6():
    return nm("fre") == ["CBC"], tt("fre")


def R7():
    import lab_activity as LA
    c = LA.ro()
    try:
        a = LA.analyse(c, iso(0))
    finally:
        c.close()
    of = lambda k: [x for x in a["lines"] if x["refno"] == B[k].split("|")[1]]   # noqa: E731
    h, o, t = of("his"), of("off"), of("two")
    gone = [x["what"] for k in ("his", "two", "lat", "fre", "lin") for x in of(k) if "removed" in x["what"] and "added" not in x["what"]]
    ck = [not gone, "added" in h[1]["what"], "tests same, amount same" in h[2]["what"], "Bill changed before print" not in h[2]["eve"], "Bill changed before print" in h[1]["eve"],
          "PAP removed" in o[2]["what"], bool(o[2]["red"]), not any("added" in x["what"] for x in t[2:]),
          not re.search(r"HORMONE ONE.{0,120}removed", text(get("manoj", "activity")[1]))]
    return all(ck), (ck, gone, [x["what"] for x in h], [x["eve"] for x in h + o])


def R8():
    J.tick()
    left = notest_open()
    want = sorted("b%s|notest|bhawna" % B[k] for k in ("off", "chg", "emp"))
    return len(ALERTS0) == 7 and left == want, (ALERTS0, left, want)


def R9():
    return nm("emp") == [] and it("emp")["no_test"], tt("emp")


def R10():
    return nm("lin") == ["CBC"], tt("lin")


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for _n in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "L1"):
    safe(_n, globals()[_n])
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
