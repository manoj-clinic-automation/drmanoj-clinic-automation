#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1308.py -- S1308 reader every 2 minutes . S1309 reception supplements . S1310 the centre by referrer (NK
Pathology, session 701). The setup is walk_s1304's. Walks the kit's lab_door.py + lab_collect.py through the real Flask mount (lab_door.init) on
a MADE-UP lab.db (Labmate's bills in the live shape: group headers, subgroups and members on bill_tests -- F-2157 --
req_no, ipd_no, company) and a made-up finance.db (settings only). No server file, no real data; every phone number
is built at run time (the number gate). Labmate's tables proven unchanged.
  python3 walk_s1304.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1308_")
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
     ("G01", "S05", "T01", "Neutrophil", "0", "", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0")]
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

app = Flask("w1308")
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


ST = {"m0": lm_md5()}
setv("lab.journey.on", "1")
setv("lab.collect.on", "1")
HERE = os.path.dirname(os.path.abspath(__file__))


def addbill(ref, srl, name, company, refby, net, req=None, day=TODAY, tm="09:00:00"):
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, refby, net, receipt, bal, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?)", (ref, day + " " + tm, str(srl), name, company,
                                                                          refby, net, net, req))
    c.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, 'G01S01T02')", (ref,))
    c.commit()
    c.close()
    ST["m0"] = lm_md5()                                # the walk's own made-up bills; nothing else may change them


def setat(rid, hours_ago, day=None):
    t = (NOW - dt.timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S")
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("UPDATE lab_collect SET at=?, day=COALESCE(?, day) WHERE id=?", (t, day, rid))
    c.commit()
    c.close()


# ---- R1 the reader's cron line: */15 -> */2 with --now (nice); other lines untouched; undo; a changed line refused
def r1():
    cs = os.path.join(HERE, "cron_s1308.py")
    live = ("*/15 * * * * [ -e /root/labdata/_off/READER_OFF ] || TZ=Asia/Kolkata /root/labdata/rvenv/bin/python3 -B "
            "/root/labdata/lab_reader.py run >> /root/labdata/reader.log 2>&1 # S1190_LAB_READER")
    tab = "MAILTO=\"\"\n0 3 * * * echo other\n%s\n*/2 * * * * echo tick # S1281_LAB_JOURNEY\n" % live
    p = subprocess.run([sys.executable, cs, "apply"], input=tab, capture_output=True, text=True)
    new = p.stdout
    q = subprocess.run([sys.executable, cs, "undo"], input=new, capture_output=True, text=True)
    bad = subprocess.run([sys.executable, cs, "apply"], input=tab.replace("*/15", "*/10"), capture_output=True, text=True)
    again = subprocess.run([sys.executable, cs, "apply"], input=new, capture_output=True, text=True)
    want = live.replace("*/15 * * * *", "*/2 * * * *").replace("TZ=Asia/Kolkata /root", "TZ=Asia/Kolkata nice -n 10 /root") \
        .replace("lab_reader.py run >>", "lab_reader.py run --now >>").replace("# S1190_LAB_READER", "# S1190_LAB_READER S1308")
    ok = (p.returncode == 0 and want in new.splitlines() and new.count("\n") == tab.count("\n") and
          "0 3 * * * echo other" in new and q.returncode == 0 and q.stdout == tab and bad.returncode != 0 and
          again.returncode == 3)
    return ok, "rc %s/%s/%s/%s %s" % (p.returncode, q.returncode, bad.returncode, again.returncode, p.stderr[-200:])


safe("R1", r1)


# ---- S1 Labmate leads: a bill with no reception entry is grey "Labmate", not on his list; the old rule back on the setting
def s1():
    addbill("rs1", 3, "MADE UP WALKIN", "1 NKP", "SELF", 300)
    as_("manoj")
    s, h = get("/finance/lab/check")
    row = [x for x in h.split("<tr") if "MADE UP WALKIN" in x]
    setv("lab.journey.lead", "reception")
    s2, h2 = get("/finance/lab/check")
    row2 = [x for x in h2.split("<tr") if "MADE UP WALKIN" in x]
    setv("lab.journey.lead", None)
    ok = (s == 200 and row and "class='grey'" in row[0] and ">Labmate<" in row[0] and "Labmate, with what reception" in h
          and s2 == 200 and row2 and "class='amber'" in row2[0] and "not entered at reception" in row2[0] and
          "today's slips vs Labmate" in h2)
    return ok, "%s %s | %s | %s" % (s, s2, row[:1], row2[:1])


safe("S1", s1)


# ---- S2 a sample taken at a centre 4 h ago with no Labmate bill: amber on his check + his alert; 1 h ago: not yet;
#      from yesterday: red; arrived: never
def s2():
    as_("vikky")
    a = cp({"a": "centre_save", "slip": "7931", "cash": "400"})
    b = cp({"a": "centre_save", "slip": "7932", "cash": "400"})
    d = cp({"a": "centre_save", "slip": "7933", "cash": "400"})
    ids = dict((s_, i) for i, s_ in lc("SELECT id, slip_no FROM lab_collect WHERE slip_no IN ('7931','7932','7933')"))
    setat(ids["7931"], 4)
    setat(ids["7932"], 1)
    setat(ids["7933"], 30, (dt.date.fromisoformat(TODAY) - dt.timedelta(days=1)).isoformat())
    as_("manoj")
    s, h = get("/finance/lab/check")
    rows = [x for x in h.split("<tr")[1:] if "Taken by Vikki" in x]
    al = lc("SELECT level FROM lab_alert WHERE akey LIKE 'pre|%|notbilled|owner' ORDER BY id")
    get("/finance/lab/check")
    al2 = lc("SELECT COUNT(*) FROM lab_alert WHERE akey LIKE 'pre|%|notbilled|owner'")[0][0]
    ok = (a[1].get("ok") and b[1].get("ok") and d[1].get("ok") and s == 200 and len(rows) == 2 and
          any("class='amber'" in r and "7931" in r for r in rows) and any("class='red'" in r and "7933" in r for r in rows)
          and not any("7932" in r for r in rows) and sorted(x[0] for x in al) == ["amber", "red"] and al2 == 2)
    return ok, "%s %s %s %s" % (s, len(rows), al, al2)


safe("S2", s2)


# ---- S3 the centre by the referring doctor: a self-paying bill with no slip -> Dr Mehta; a scheme bill never
def s3():
    addbill("rs3", 4, "MADE UP CENTRE", "1 NKP", "DR D S MEHTA", 650)
    addbill("rs4", 5, "MADE UP SCHEME", "DTH AYUSHMAN", "DR D S MEHTA", 650)
    its = dict((x["name"], x["origin"]) for x in J.items(J.con(), TODAY))
    return its.get("MADE UP CENTRE") == "Dr Mehta" and its.get("MADE UP SCHEME") == "Ayushman", str(its)


safe("S3", s3)


# ---- S4 a centre's entry whose slip Labmate did not carry links by the referrer + the amount -- exactly one, else none
def s4():
    as_("ranjit")
    a = cp({"a": "centre_save", "slip": "7941", "cash": "720"})
    addbill("rs5", 6, "MADE UP REF ONE", "1 NKP", "DR D S MEHTA", 720, req="No")
    as_("ranjit")
    get("/finance/lab/c?t=s")
    r1_ = lc("SELECT state, bkey FROM lab_collect WHERE slip_no='7941'")
    b = cp({"a": "centre_save", "slip": "7942", "cash": "880"})
    addbill("rs6", 7, "MADE UP TWIN A", "1 NKP", "DR D S MEHTA", 880)
    addbill("rs7", 8, "MADE UP TWIN B", "1 NKP", "DR MEHTA", 880)
    get("/finance/lab/c?t=s")
    r2_ = lc("SELECT state, bkey FROM lab_collect WHERE slip_no='7942'")
    e = cp({"a": "centre_save", "slip": "7943", "cash": "990"})
    addbill("rs8", 9, "MADE UP SCHEME TWO", "DTH AYUSHMAN", "DR D S MEHTA", 990)
    get("/finance/lab/c?t=s")
    r3_ = lc("SELECT state, bkey FROM lab_collect WHERE slip_no='7943'")
    ok = (a[1].get("ok") and r1_ == [("arrived", "labpc|rs5")] and b[1].get("ok") and r2_ == [("here", None)] and
          e[1].get("ok") and r3_ == [("here", None)])
    return ok, "%s %s %s" % (r1_, r2_, r3_)


safe("S4", s4)


# ---- S5 Dr Bhawna's desk and the reception page still open; Labmate's tables never written
def s5():
    as_("bhawna")
    a = get("/finance/lab/desk")[0]
    as_("shivani")
    b = get("/finance/lab/r")[0]
    return a == 200 and b == 200 and lm_md5() == ST["m0"], "%s %s" % (a, b)


safe("S5", s5)

print("WALK %d/%d" % (sum(RES), len(RES)))
if os.environ.get("W1308_KEEP"):
    print("KEPT %s" % TMP)
else:
    shutil.rmtree(TMP, ignore_errors=True)
