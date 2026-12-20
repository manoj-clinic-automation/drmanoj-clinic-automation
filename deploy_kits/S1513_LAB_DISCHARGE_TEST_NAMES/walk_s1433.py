#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1433.py -- S1433_LAB_LOG_TEST_NAMES (NK Pathology, session 730, 17-Dec-2026), through the real Flask mount on MADE-UP databases
(the scaffold of walk_s1425). python3 -B walk_s1433.py <to/ folder> <the folder with the other live lab files> -> 'WALK n/m'.
  N1 a needle test with no line: named FNAC from Labmate's log, on Dr Bhawna's list, no 'not entered' anywhere . N2 a culture beside it
  N3 an empty log, or none: as before . N4 the latest line of the log wins . N5 a bill with its lines: the log is not read; FNAC there too
  N6 short names, parts of the urine test . N7 a name Labmate's list does not hold: as written . N8 the old alert closes by itself
  N9 the activity page writes FNAC . N10 report ready, given . N11 where and by when, for a name with no code . N12 an ordinary test gets
  its time and can be late . N13 no such table: as before . L1 Labmate untouched"""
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
OUT = os.environ.get("W1433_OUT")
TMP = tempfile.mkdtemp(prefix="w1433_")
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
    """lines of Labmate's own log: (act, the tests as it writes them, the hour)"""
    c = sqlite3.connect(os.environ["LAB_DB"], timeout=20)
    for act, words, hm in rows:
        AID[0] += 1
        c.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, bill_date, srlno, p_charge, disc, net, receipt, bal, booked_test) VALUES "
                  "('labpc',?,?,'AAR','LAB',?,?,?,'1',1200,0,1200,1200,0,?)", (9000 + AID[0], "%s %s:00" % (iso(0), hm), act, bk.split("|")[1], iso(0), words))
    c.commit()
    c.close()


B = {}
B["usg"] = bill(0, "09:00", 1, "NEEDLE ONE", (), net=1200)
B["two"] = bill(0, "09:05", 2, "NEEDLE TWO", (), net=2000)
B["emp"] = bill(0, "09:10", 3, "NOTHING ONE", (), net=500)
B["nol"] = bill(0, "09:15", 4, "NOTHING TWO", (), net=500)
B["chg"] = bill(0, "09:20", 5, "CHANGED ONE", (), net=1000)
B["lin"] = bill(0, "09:25", 6, "HAS LINES", ("CBC", "FINE NEED.ASPIRATION CYTOLOGY"), net=900)
B["bil"] = bill(0, "09:30", 7, "SHORT NAMES", (), net=200)
B["uri"] = bill(0, "09:35", 8, "URINE ONE", (), net=150)
B["unk"] = bill(0, "09:40", 9, "STRANGE ONE", (), net=700)
B["his"] = bill(0, "09:45", 10, "TISSUE ONE", (), net=1500)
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
app = Flask("w1433")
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
log(B["usg"], ("A", "", "09:00"), ("M", "ULTRASOUND GUIDED FN", "09:01"), ("M", "ULTRASOUND GUIDED FN", "09:02"))
log(B["two"], ("A", "", "09:05"), ("M", "PUS CULTURE|ULTRASOUND GUIDED FN", "09:06"), ("RA", "", "09:07"))
log(B["emp"], ("A", "", "09:10"), ("M", "", "09:11"))
log(B["chg"], ("M", "CBC", "09:21"), ("M", "PAP", "09:22"), ("P", "CBC^Hb^11", "09:23"))
log(B["lin"], ("M", "PAP", "09:26"))
log(B["bil"], ("M", "T Bil|Conj|Unc", "09:31"))
log(B["uri"], ("M", "UR/M |C|M", "09:36"))
log(B["unk"], ("M", "NEW 'TEST' <b>X", "09:41"))
log(B["his"], ("M", "HISTOPATHOLOGY TISSU", "09:46"))
MD0 = lm_md5()


def tt(k):
    return [t[:2] for t in it(k)["tests"]]


def N1():
    d = it("usg")
    desk, st = text(get("bhawna", "desk")[1]), text(get("bhawna", "statement")[1])
    r = [text(row_of("NEEDLE ONE", u, p)) for u, p in (("shivani", "r"), ("ranjit", "pending"), ("bhawna", "desk"))]
    al = "".join(get(u, p)[1] for u, p in (("shivani", "r"), ("shivani", "r/reports"), ("ranjit", "pending"), ("bhawna", "desk"), ("bhawna", "statement"), ("bhawna", "alerts"),
                                            ("shivani", "statement"), ("ranjit", "subah"), ("bhawna", "api/bhawna_home"), ("ranjit", "api/staff_home")))
    return (tt("usg") == [("G15S01T52", "FNAC")] and not d["no_test"] and d["doc"] == ["FNAC"] and J.doc_waits(d) and d["due"] is None and d["status"][1] == "Dr Bhawna के पास" and
            "Your reports to write" in desk and "FNAC" in r[2] and all("FNAC" in x for x in r[1:]) and "not entered" not in r[0] and "ULTRASOUND" not in al.upper() and
            not any("not entered" in x or "चुनें" in x for x in r) and "NEEDLE ONE" in st), (tt("usg"), d["status"], r, "ULTRASOUND" in al.upper())


def N2():
    d = it("two")
    return tt("two") == [("G09S01T03", "PUS CULTURE AND SENSITIVITY REPORT"), ("G15S01T52", "FNAC")] and d["doc"] == ["FNAC"] and d["hours"] >= 48, (tt("two"), d["hours"])


def N3():
    return [(it(k)["no_test"], tt(k)) for k in ("emp", "nol")] == [(True, [])] * 2 and "Test not entered" in text(row_of("NOTHING ONE", "bhawna", "desk")) and \
        "चुनें" in text(row_of("NOTHING TWO", "ranjit", "pending")), (tt("emp"), tt("nol"), text(row_of("NOTHING ONE", "bhawna", "desk")))


def N4():
    return tt("chg") == [("G05S01T27", "PAP SMEAR REPORT")], tt("chg")


def N5():
    return tt("lin") == [("G01S01T01", "CBC"), ("G20S02T01", "FNAC")], tt("lin")


def N6():
    return tt("bil") == [("G02S01T13", "Bil")] and tt("uri") == [("G03S01", "Urine R/M")] and \
        tt("his") == [("G20S01T01", "HISTOPATHOLOGY TISSUE")], (tt("bil"), tt("uri"), tt("his"))


import zlib                                                                 # noqa: E402

LOGC = "LOG%08X" % zlib.crc32(b"new test b x")


def N7():
    h = row_of("STRANGE ONE", "ranjit", "pending")
    raw = get("ranjit", "pending")[1]
    return tt("unk") == [(LOGC, "NEW 'TEST' <b>X")] and "<b>X" not in raw and "NEW" in text(h), (tt("unk"), text(h))


def N8():
    J.tick()
    left = notest_open()
    want = sorted("b%s|notest|bhawna" % B[k] for k in ("emp", "nol"))
    return len(ALERTS0) == 9 and left == want, (ALERTS0, left, want)


def N9():
    t = text(get("manoj", "activity")[1]) + text(get("manoj", "activity/table")[1])
    import lab_activity as LA
    return LA.short("ULTRASOUND GUIDED FN") == LA.short("FINE NEED.ASPIRATION CYTOLOGY") == "FNAC" and LA.short("COMPLETE HAEMOGRAM") == "CBC" and \
        "ULTRASOUND" not in t.upper(), (LA.short("ULTRASOUND GUIDED FN"), re.findall(r".{30}ULTRASOUND.{30}", t.upper())[:2])


def N10():
    m = api({"a": "made", "bk": B["usg"]}, u="bhawna")
    a = text(row_of("NEEDLE ONE"))
    h = api({"a": "back", "bk": B["usg"]}, u="shivani")
    g = api({"a": "handover", "bk": B["usg"], "to": "मरीज़"})
    d = it("usg")
    return m.get("ok") and "तैयार" in a and g.get("ok") and not g.get("left") and d["over"] and not J.doc_waits(d), (m, a, h, g)


def N11():
    p = api({"a": "place", "bk": B["unk"], "lab": "Agilus", "due": iso(-4), "tests": [LOGC]}, u="ranjit")
    t = text(row_of("STRANGE ONE", "ranjit", "pending"))
    q = api({"a": "place", "bk": B["two"], "lab": "MDC", "due": iso(-2), "tests": ["G09S01T03"]}, u="ranjit")
    d = it("two")
    return p.get("ok") and "Agilus में" in t and q.get("ok") and d["outs"] and list(d["outs"]) == ["G09S01T03"], (p, t, q, d["outs"])


def N12():
    d = it("bil")
    return d["due"] is not None and d["late_min"] and not d["variable"], (d["due"], d["late_min"])


def N13():
    p = os.path.join(TMP, "old.db")
    shutil.copy(os.environ["LAB_DB"], p)
    c = sqlite3.connect(p)
    c.execute("DROP TABLE lm_activity")
    try:
        return J.tests_of(c, *B["usg"].split("|")) == [] and [t[1] for t in J.tests_of(c, *B["lin"].split("|"))] == ["CBC", "FNAC"], J.tests_of(c, *B["usg"].split("|"))
    finally:
        c.close()


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for _n in ("N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N10", "N11", "N12", "N13", "L1"):
    safe(_n, globals()[_n])
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
