#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1441.py -- S1441_LAB_PROLACTIN_OWN (NK Pathology, session 730, 17-Dec-2026, his 'prolactin in lab, others agilus'), through the
real Flask mount on MADE-UP databases (the scaffold of walk_s1440). python3 -B walk_s1441.py <to/ folder> <the other live lab files> -> 'WALK n/m'.
  P1 prolactin alone: in our lab, no page says Agilus . P2 his bill's five tests: FSH, LH and E2 go out, prolactin and thyroid do not
  P3 the same from Labmate's log, before any result . P4 the search page: in our lab, no Agilus number . P5 FSH, LH, E2 keep their numbers;
  the list is as long . P6 an old list that marks prolactin SRL does not bring it back . P7 the rate stays 500 . L1 Labmate untouched"""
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
OUT = os.environ.get("W1441_OUT")
TMP = tempfile.mkdtemp(prefix="w1441_")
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
MASTER = (("G06", "S01", "T10", "SERUM PROLACTIN LEVEL", "PROLACTIN"), ("G06", "S01", "T08", "FOLLICLE STIMULATING HORMONE", "FSH"), ("G06", "S01", "T09", "LUTEINIZING HORMONE", "L.H."),
          ("G06", "S01", "T13", "SERUM ESTRADIOL LEVEL (E2)", "E2 (J)"), ("G06", "S02", "T10", "THYROID PROFILE", "T3,T4,TSH"),
          ("G01", "S01", "T01", "CBC", "CBC"), ("G02", "S01", "T13", "TOTAL BILIRUBIN", "T Bil"), ("G02", "S01", "T14", "Direct Bilirubin", "Conj"),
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


H5 = ("SERUM PROLACTIN LEVEL", "FOLLICLE STIMULATING HORMONE", "LUTEINIZING HORMONE", "SERUM ESTRADIOL LEVEL (E2)", "THYROID PROFILE")
B = {}
B["one"] = bill(0, "09:00", 1, "PROL ALONE", H5[:1], net=500)
B["five"] = bill(0, "09:05", 2, "FIVE LINES", H5, net=3100)
B["log"] = bill(0, "09:10", 3, "FIVE LOGGED", (), net=3100)
with open(os.environ["LAB_MASTERS_SRC"], "w", encoding="utf-8") as fh:
    json.dump({"sources": {"tat": {"rows": [{"name": "SERUM PROLACTIN LEVEL", "by": "SRL", "time": "SAME DAY", "mrp": 500}]}}}, fh)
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
app = Flask("w1441")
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
log(B["log"], ("A", "", "09:10", 0), ("M", "FSH |L.H.|PROLACTIN|T3,T4,TSH|E2 (J)", "09:11", 3100), ("M", "", "09:12", 3100))
MD0 = lm_md5()


def tt(k):
    return [t[:2] for t in it(k)["tests"]]


def away(k):
    return sorted(t[1] for t in it(k)["tests"] if t[3])


OUT3 = ["FOLLICLE STIMULATING HORMONE", "LUTEINIZING HORMONE", "SERUM ESTRADIOL LEVEL (E2)"]


def P1():
    r = [text(row_of("PROL ALONE", u, p)).split("कहाँ है")[0] for u, p in (("shivani", "r"), ("shivani", "r/reports"), ("ranjit", "pending"), ("bhawna", "desk"))]
    return away("one") == [] and not J.goes_out(it("one")) and r[0] and not any("Agilus" in x for x in r), (away("one"), r)


def P2():
    return away("five") == OUT3 and len(it("five")["tests"]) == 5 and "Agilus" in J.away_labs(it("five")), away("five")


def P3():
    return away("log") == OUT3 and len(it("log")["tests"]) == 5, (away("log"), it("log")["tests"])


def found(name):
    h = get("shivani", "test?old=1")[1]
    return next((text("<div" + x) for x in h.split("<div class='fr'")[1:] if ">%s<" % name in x), "")


def P4():
    t = found("Prolactin")
    return t and "हमारी lab में" in t and "3206" not in t and "Agilus" not in t and "₹500" in t, t


def P5():
    import lab_finder as F
    t = [found(n) for n in ("FSH", "LH", "Estradiol (E2)")]
    return all("Agilus" in a and n in a for a, n in zip(t, ("3174", "3198", "3155"))) and len(F.ROWS) == 66 and F.lab_of("SERUM PROLACTIN LEVEL") == "", (t, len(F.ROWS))


def P6():
    return "serum prolactin level" in " ".join(J.srl_from_sources()) and away("one") == [], (J.srl_from_sources(), away("one"))


def P7():
    import lab_finder as F
    r = F.row_of("SERUM PROLACTIN LEVEL")
    t = text(get("manoj", "masters?tab=rates&show=all")[1])
    i = t.find("SERUM PROLACTIN LEVEL")
    return F.CARD.get("G06S01T10") == 500 and F.price_of(r, {}) == 500 and i >= 0, (F.CARD.get("G06S01T10"), t[max(0, i - 50):i + 160])


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for _n in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "L1"):
    safe(_n, globals()[_n])
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
