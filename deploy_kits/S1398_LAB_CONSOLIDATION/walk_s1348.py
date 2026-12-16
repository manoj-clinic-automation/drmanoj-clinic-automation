#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(S1376 edition, 15-Dec-2026: D1 -- counts may carry more keys (to_ok). S1349 edition, 15-Dec-2026: A10 -- the module list grows, version >= 5.)
walk_s1348.py -- S1348_LAB_ALERTS (NK Pathology, session 708, 15-Dec-2026) on S1338's harness: S1338's D1-D8
(D4/D5 on the new files: a printed off-time report is amber -- keep the laptop open until Dr Bhawna answers, his FINAL
05:21) + A1-A13 her alerts, the result page, OK / Change / Retest, Sukhveer's page, the push tick. Was: walk_s1338.py -- S1338_LAB_STAFF_FEED (on S1334's harness); was: S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026): the balance ledger through the
real Flask mount (lab_door.init) on a MADE-UP lab.db and finance.db (S1330's harness). B1 the ledger's rows (1 NKP
only; DTH, the bulk, a paid bill and a bill older than the window never) . B2 who opens what . B3 the reports card .
B4 hand-over to the patient BLOCKED . B5 to a centre's staff allowed (the balance sits on him) . B6 released on a
doctor's word (named, told) . B7 taken at reception . B8 staff money per patient . B9 Let go (both doctors only) .
B10 her tile's balance line . B11 the tab . B12 over-take refused . B13 the counter's cash at hand-over . B14 Labmate's
tables untouched. No server file, no real data.
  python3 walk_s1334.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1348_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []
NEW = os.path.isfile(os.path.join(TO, "lab_alerts.py"))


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
     ("G01", "S05", "T01", "Neutrophil", "0", "", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0"),
     ("G03", "S01", "T11", "URINE CULTURE", "400", "", "3"), ("G04", "S01", "T12", "FNAC", "800", "", "0")]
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

app = Flask("w1338")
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



# ================================================================================= S1334: the balance ledger
L2 = sqlite3.connect(os.environ["LAB_DB"])
L2.executescript("""
CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT,
  reporting TEXT, promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
L2.commit()
L2.close()
L = sqlite3.connect(os.environ["LAB_DB"])


def day_ago(n):
    return (NOW.date() - dt.timedelta(days=n)).isoformat()


def bb(ref, day, srl, name, company, bal, req=None, refby=None, printed=True):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, refby, net, receipt, bal, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, ?, 900, ?, ?, 0, ?)",
              (ref, day + " 08:%02d:00" % (int(srl) % 60), str(srl), name, company, refby, 900 - bal, bal, req))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, 'G01S01T02')", (ref,))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                  (ref, day + " 09:00:00"))


bb("y1", day_ago(1), 41, "YDAY UNPRINTED", "1 NKP", 0, printed=False)
bb("t1", TODAY, 42, "TODAY PENDING", "1 NKP", 0, printed=False)
bb("o1", day_ago(3), 43, "OLD BAL UNDECIDED", "1 NKP", 300)
bb("o2", day_ago(3), 44, "OLD BAL TWO", "1 NKP", 100)
bb("o3", day_ago(2), 45, "OLD PRINTED NO BAL", "1 NKP", 0)
L.commit()
L.close()
setv("lab.journey.on", "1")
setv("lab.desk.logins", "bhawna")
setv("lab.reception.logins", "shivani,shavez")
setv("lab.staff.on", "1")
setv("lab.staff.logins", "ranjit,sukhveer")
setv("lab.backlog.logins", "shavez")
setv("lab.backlog.cut", TODAY)
setv("lab.journey.since", day_ago(5))
M0 = lm_md5()
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
DTHDB = os.path.join(TMP, "dth", "lab.db")
BEAT = os.path.join(TMP, "lab_heartbeat_dth.json")
os.environ["LAB_DTH_DB"] = DTHDB
os.environ["LAB_BEAT_DTH"] = BEAT
import time as _t


def beat(age):
    with open(BEAT, "w") as fh:
        json.dump({"received_ts": int(_t.time() - age)}, fh)


def sj(u, p):
    as_(u)
    r = cl.get(p)
    return r.status_code, (r.get_json(silent=True) or {})


def D1():
    s, j = sj("ranjit", "/finance/lab/api/staff_home")
    car = [r for r in j.get("carried", []) if r.get("name") == "YDAY UNPRINTED"]
    pen = [r for r in j.get("pending", []) + j.get("urgent", []) if r.get("name") == "TODAY PENDING"]
    keys = set((j.get("counts") or {}).keys()) >= {"samples", "reported", "pending", "urgent", "carried"}   # S1376 edition: + to_ok
    return (s == 200 and j.get("ok") and keys and car and car[0].get("since") and car[0]["url"].startswith("/") and pen
            and j.get("desk_url", "").startswith("/") and "subah" in j and j["offtime"]["on"] is False,
            "%s %s car %s pen %s" % (s, list(j.keys()), car, pen))


safe("D1", D1)


def D2():
    s1, _ = sj("shivani", "/finance/lab/api/staff_home")
    s2, j2 = sj("manoj", "/finance/lab/api/staff_home?as=sukhveer")
    s3, j3 = sj("sukhveer", "/finance/lab/api/staff_home")
    return s1 == 403 and s2 == 200 and j2.get("login") == "sukhveer" and j2["offtime"]["on"] and s3 == 200, \
        "%s %s %s" % (s1, s2, s3)


safe("D2", D2)


def D3():
    as_("sukhveer")
    s, j = post("/finance/lab/api/offtime", {"ipd": "1234"})
    beat(30)
    s2, j2 = sj("sukhveer", "/finance/lab/api/staff_home")
    rows = j2["offtime"]["rows"]
    as_("ranjit")
    s3, j3 = post("/finance/lab/api/offtime", {"ipd": "abc"})
    return s == 200 and rows and rows[0]["ipd"] == "1234" and rows[0]["tone"] == "amber" and s3 == 400, \
        "%s %s %s %s" % (s, j, rows, s3)


safe("D3", D3)


def D4():
    d = sqlite3.connect(DTHDB)
    d.executescript("CREATE TABLE IF NOT EXISTS bills (source TEXT, refno TEXT, bill_date TEXT, oth_refno TEXT, ipd_no TEXT,"
                    " cancelled INTEGER); CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT,"
                    " first_print TEXT);")
    d.execute("INSERT INTO bills VALUES ('dthpc','d1',?, 'IPD-1234', '1234', 0)", (TODAY + " 22:10:00",))
    d.commit()
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    t1 = j["offtime"]["rows"][0]["tone"]
    d.execute("INSERT INTO lm_report VALUES ('dthpc','d1','Y',?)", (TODAY + " 22:30:00",))
    d.commit()
    d.close()
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    t2 = j["offtime"]["rows"][0]["tone"]
    return t1 == "blue" and t2 == ("amber" if NEW else "green"), "%s %s" % (t1, t2)


safe("D4", D4)


def D5():
    c = J.con()
    old = (NOW - dt.timedelta(minutes=40)).strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO lab_event (kind, who, at, value) VALUES ('offtime','sukhveer',?,'5678')", (old,))
    c.commit()
    c.close()
    beat(3600)
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    r = [x for x in j["offtime"]["rows"] if x["ipd"] == "5678"]
    g = [x for x in j["offtime"]["rows"] if x["ipd"] == "1234"]
    return r and r[0]["tone"] == "red" and g and g[0]["tone"] == ("amber" if NEW else "green"), "%s" % j["offtime"]["rows"]


safe("D5", D5)


def D6():
    s, j = sj("shavez", "/finance/lab/api/balance_line")
    s2, j2 = sj("shivani", "/finance/lab/api/balance_line")
    s3, j3 = sj("manoj", "/finance/lab/api/balance_line")
    return (s == 200 and j.get("ok") and j.get("url_staff") == "/finance/lab/r/balance" and j.get("n") == 2 and s2 == 403
            and s3 == 200 and j3.get("url_staff"), "%s %s %s %s" % (s, j, s2, s3))


safe("D6", D6)


def D7():
    s, j = sj("shavez", "/finance/lab/api/adhoore")
    as_("shavez")
    wp({"a": "bk", "k": "bk_paid", "bk": "labpc|o2"})
    wp({"a": "kept", "bk": "labpc|o3"})
    s2, j2 = sj("shavez", "/finance/lab/api/adhoore")
    s3, _ = sj("ranjit", "/finance/lab/api/adhoore")
    return (s == 200 and j.get("n") == 2 and j["url"] == "/finance/lab/backlog" and j2["parts"] == {"backlog": 1, "kept": 1}
            and s3 == 403, "%s %s %s %s" % (s, j, j2, s3))


safe("D7", D7)


def D8():
    return lm_md5() == M0, "Labmate's tables changed"


safe("D8", D8)


# ================================================================================= S1348: Dr Bhawna's alerts
try:
    import lab_alerts as AL                                               # noqa: E402
except ImportError:                                                       # the old files: every A check red
    AL = None

STUB = os.path.join(TMP, "push_stub.jsonl")
os.environ["LAB_PUSH_STUB"] = STUB
dd = sqlite3.connect(DTHDB)
dd.executescript("CREATE TABLE IF NOT EXISTS lm_results (source TEXT, refno TEXT, rid TEXT, code TEXT, value TEXT, unit TEXT,"
                 " nfrom TEXT, nto TEXT, reported TEXT, login TEXT);")
dd.executemany("INSERT INTO lm_results VALUES ('dthpc','d1',?,?,?,?,?,?,NULL,'AAR')",
               [("1", "G01S01T02", "14.1", "g/dL", "13", "17"), ("2", "G02S01T10", "6.1", "mmol/L", "3.5", "5.1"),
                ("3", "G04S01T12", "", "", "", "")])
dd.commit()
dd.close()


def dmd5():
    with open(DTHDB, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def ev(ipd, mins_ago=5):
    c = J.con()
    at = (NOW - dt.timedelta(minutes=mins_ago)).strftime("%Y-%m-%d %H:%M:%S")
    cur = c.execute("INSERT INTO lab_event (kind, who, at, value) VALUES ('offtime','sukhveer',?,?)", (at, ipd))
    c.commit()
    c.close()
    return cur.lastrowid


def dbill(ref, ipd, printed=True):
    d = sqlite3.connect(DTHDB)
    d.execute("INSERT INTO bills VALUES ('dthpc', ?, ?, ?, ?, 0)", (ref, TODAY + " 23:00:00", "IPD-" + ipd, ipd))
    if printed:
        d.execute("INSERT INTO lm_report VALUES ('dthpc', ?, 'Y', ?)", (ref, TODAY + " 23:20:00"))
    d.commit()
    d.close()


def eid_of(ipd):
    return lc("SELECT MAX(id) FROM lab_event WHERE kind='offtime' AND value=?", (ipd,))[0][0]


def rv(body, u):
    as_(u)
    return post(AL.API_REVIEW, body)


def stub_lines():
    if not os.path.exists(STUB):
        return []
    with open(STUB, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


DM0 = dmd5()
LM1 = lm_md5()
E1 = eid_of("1234")


def A1():
    """who opens what"""
    out = []
    for u, p, want in (("bhawna", AL.PAGE_ALERTS, 200), ("manoj", AL.PAGE_ALERTS, 200), ("sukhveer", AL.PAGE_ALERTS, 403),
                       ("shivani", AL.API_ALERTS, 403), ("bhawna", AL.API_ALERTS, 200),
                       ("bhawna", "%s?e=%d" % (AL.PAGE_CHECK, E1), 200), ("sukhveer", "%s?e=%d" % (AL.PAGE_CHECK, E1), 403),
                       ("sukhveer", "%s?e=%d" % (AL.PAGE_DO, E1), 200), ("manoj", "%s?e=%d" % (AL.PAGE_DO, E1), 200),
                       ("bhawna", "%s?e=%d" % (AL.PAGE_DO, E1), 403), ("", AL.API_ALERTS, 403)):
        as_(u)
        out.append((u, p, cl.get(p).status_code, want))
    return all(a == b for _u, _p, a, b in out), str([x for x in out if x[2] != x[3]])


safe("A1", A1)


def A2():
    """her list: the result to check and the early close, red, newest first; each opens its page"""
    s, j = sj("bhawna", AL.API_ALERTS)
    it = j.get("items") or []
    chk = [x for x in it if x["kind"] == "offtime_check" and "1234" in x["text"]]
    ear = [x for x in it if x["kind"] == "early_close" and "5678" in x["text"]]
    return (s == 200 and chk and ear and chk[0]["level"] == "red" and chk[0]["url"] == "%s?e=%d" % (AL.PAGE_CHECK, E1)
            and j["red_n"] >= 2 and it[0]["level"] == "red" and j["url"] == AL.PAGE_ALERTS), str(j)[:500]


safe("A2", A2)


def A3():
    """her result page: the values, out of range marked, the empty line left out, three buttons"""
    as_("bhawna")
    s, h = get("%s?e=%d" % (AL.PAGE_CHECK, E1))
    hi = re.findall(r"<tr class='hi'>(.*?)</tr>", h)
    return (s == 200 and "HAEMOGLOBIN" in h and "SERUM CREATININE" in h and len(hi) == 1 and "6.1 ▲" in hi[0] and
            "FNAC" not in h.split("<table")[1].split("</table>")[0] and ">OK<" in h and ">Change<" in h and ">Retest<" in h
            and "DTH IPD 1234" in h), "hi %s" % hi


safe("A3", A3)


def A4():
    """refusals: Change with no words, Retest with no test, a made-up answer, the lab staff answering"""
    a = rv({"e": E1, "decision": "change", "note": " "}, "bhawna")
    b = rv({"e": E1, "decision": "retest", "tests": []}, "bhawna")
    c2 = rv({"e": E1, "decision": "maybe"}, "bhawna")
    d2 = rv({"e": E1, "decision": "ok"}, "sukhveer")
    e2 = rv({"e": 999999, "decision": "ok"}, "bhawna")
    return [x[0] for x in (a, b, c2, d2, e2)] == [400, 400, 400, 403, 400], str((a, b, c2, d2, e2))


safe("A4", A4)


def A5():
    """OK: his box says close now; off her list; a second answer refused"""
    s, j = rv({"e": E1, "decision": "ok"}, "bhawna")
    s2, h = sj("sukhveer", "/finance/lab/api/staff_home")
    row = [r for r in h["offtime"]["rows"] if r["ipd"] == "1234"]
    s3, j3 = sj("bhawna", AL.API_ALERTS)
    gone = not [x for x in j3["items"] if x["kind"] == "offtime_check" and "1234" in x["text"]]
    s4, j4 = rv({"e": E1, "decision": "retest", "tests": ["X"]}, "bhawna")
    return (s == 200 and row and row[0]["tone"] == "green" and "OK" in row[0]["say"] and row[0]["url"].endswith("e=%d" % E1)
            and gone and s4 == 400 and "Already" in j4.get("message", "")), "%s %s %s %s" % (s, row, gone, j4)


safe("A5", A5)


def A6():
    """Change: blue with her words on his box and his page; his 'done' sends it back to her (again)"""
    ev("2222")
    dbill("d22", "2222")
    e = eid_of("2222")
    s0, h0 = sj("sukhveer", "/finance/lab/api/staff_home")
    r0 = [r for r in h0["offtime"]["rows"] if r["ipd"] == "2222"]
    s, j = rv({"e": e, "decision": "change", "note": "Remark: sample haemolysed"}, "bhawna")
    s2, h = sj("sukhveer", "/finance/lab/api/staff_home")
    row = [r for r in h["offtime"]["rows"] if r["ipd"] == "2222"]
    as_("sukhveer")
    sp, hp = get("%s?e=%d" % (AL.PAGE_DO, e))
    s3, j3 = rv({"e": e, "a": "done"}, "sukhveer")
    s4, j4 = sj("bhawna", AL.API_ALERTS)
    again = [x for x in j4["items"] if x["kind"] == "offtime_check" and "2222" in x["text"]]
    s5, j5 = rv({"e": e, "a": "done"}, "sukhveer")
    return (r0 and r0[0]["tone"] == "amber" and "खुला रखें" in r0[0]["say"] and s == 200 and row and row[0]["tone"] == "blue"
            and "haemolysed" in row[0]["say"] and sp == 200 and "बदल दिया" in hp and "haemolysed" in hp and s3 == 200
            and again and "(again)" in again[0]["title"] and s5 == 400), "%s %s %s %s %s" % (r0, row, s3, again, s5)


safe("A6", A6)


def A7():
    """Retest: red with the tests; his page's button; done"""
    e = eid_of("2222")
    s, j = rv({"e": e, "decision": "retest", "tests": ["SERUM CREATININE"]}, "bhawna")
    s2, h = sj("sukhveer", "/finance/lab/api/staff_home")
    row = [r for r in h["offtime"]["rows"] if r["ipd"] == "2222"]
    as_("sukhveer")
    sp, hp = get("%s?e=%d" % (AL.PAGE_DO, e))
    s3, j3 = rv({"e": e, "a": "done"}, "sukhveer")
    return (s == 200 and row and row[0]["tone"] == "red" and "SERUM CREATININE" in row[0]["say"] and "नया सैंपल ले लिया" in hp
            and s3 == 200), "%s %s %s" % (s, row, s3)


safe("A7", A7)


def A8():
    """the push tick: the first run only marks; then each new thing once, to the right logins, each with its own page"""
    r1 = AL.tick()
    n1 = len(stub_lines())
    ev("3333")
    dbill("d33", "3333")
    e3 = eid_of("3333")
    r2 = AL.tick()
    L2 = stub_lines()
    rv({"e": e3, "decision": "change", "note": "Unit: mg/dL"}, "bhawna")
    r3 = AL.tick()
    L3 = stub_lines()[len(L2):]
    ev("4444", mins_ago=30)
    e4 = eid_of("4444")
    r4 = AL.tick()
    L4 = stub_lines()[len(L2) + len(L3):]
    r5 = AL.tick()
    ok = (r1["first"] and r1["marked"] >= 1 and n1 == 0 and r2["sent"] == 1 and L2[-1]["user"] == "bhawna" and
          L2[-1]["payload"]["url"] == "%s?e=%d" % (AL.PAGE_CHECK, e3) and len(L3) == 1 and L3[0]["user"] == "sukhveer" and
          L3[0]["payload"]["url"] == "%s?e=%d" % (AL.PAGE_DO, e3) and "mg/dL" in L3[0]["payload"]["body"] and
          sorted(x["user"] for x in L4) == ["bhawna", "manoj", "sukhveer"] and
          all(("e=%d" % e4) in x["payload"]["url"] for x in L4) and r5["sent"] == 0 and
          all(x["payload"]["url"].startswith("/finance/lab/offtime") for x in stub_lines()))
    return ok, "r %s %s %s %s %s | L2 %s | L3 %s | L4 %s" % (r1, r2, r3, r4, r5, L2[-1:], L3, [(x["user"], x["payload"]["url"]) for x in L4])


safe("A8", A8)


def A9():
    """the switch: _off/PUSH_OFF stops the tick"""
    os.makedirs(os.path.dirname(AL.PUSH_OFF), exist_ok=True)
    open(AL.PUSH_OFF, "w").close()
    ev("5555")
    dbill("d55", "5555")
    n0 = len(stub_lines())
    r = AL.tick()
    n1 = len(stub_lines())
    os.remove(AL.PUSH_OFF)
    r2 = AL.tick()
    return r.get("off") and n1 == n0 and r2["sent"] == 1, "%s %s %s %s" % (r, n0, n1, r2)


safe("A9", A9)


def A10():
    """her tile's data carries the alerts; the module list v5 has lab.alerts live"""
    s, j = sj("bhawna", "/finance/lab/api/bhawna_home")
    a = j.get("alerts") or {}
    s2, m = sj("manoj", "/finance/lab/api/modules")
    la = [x for x in m.get("modules", []) if x["id"] == "lab.alerts"]
    return (s == 200 and a.get("url") == AL.PAGE_ALERTS and a.get("n", 0) >= 1 and a.get("items") and
            all("url" in x for x in a["items"]) and m.get("version", 0) >= 5 and la and la[0]["state"] == "live" and
            la[0]["door"] == AL.API_ALERTS), "%s %s" % (a, la)


safe("A10", A10)


def A11():
    """Seen clears one of her amber lines (a report given on balance)"""
    c = J.con()
    J._alert(c, "bal|labpc|zz|release|1", {"sid": None, "bkey": "labpc|zz"}, "amber", "bhawna", "Lab No. 9 · MADE UP · Rs 400")
    c.commit()
    aid = c.execute("SELECT id FROM lab_alert WHERE akey='bal|labpc|zz|release|1'").fetchone()[0]
    c.close()
    s, j = sj("bhawna", AL.API_ALERTS)
    has = [x for x in j["items"] if x["id"] == aid and x["title"] == "Report given on balance" and x["level"] == "amber"]
    as_("bhawna")
    s2, j2 = post(AL.API_ALERTS, {"id": aid})
    s3, j3 = sj("bhawna", AL.API_ALERTS)
    gone = not [x for x in j3["items"] if x["id"] == aid]
    as_("bhawna")
    s4, h4 = get(AL.PAGE_ALERTS)
    return has and s2 == 200 and gone and s4 == 200 and "Lab alerts" in h4, "%s %s %s" % (has, s2, gone)


safe("A11", A11)


def A12():
    """read only where it must be: the DTH copy unchanged, Labmate's tables unchanged"""
    return dmd5() != "" and lm_md5() == LM1, "dth %s lm %s" % (dmd5() == DM0, lm_md5() == LM1)


safe("A12", A12)


def A13():
    """the DTH copy is opened read only: a write through the page's own reader is refused"""
    d = AL._dro()
    try:
        d.execute("CREATE TABLE x (a)")
        return False, "the DTH copy took a write"
    except sqlite3.OperationalError as ex:
        return "readonly" in str(ex).lower(), str(ex)
    finally:
        d.close()


safe("A13", A13)
print("WALK %d/%d" % (sum(RES), len(RES)))
