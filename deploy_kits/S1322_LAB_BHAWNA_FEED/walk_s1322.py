#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1322.py -- S1322_LAB_BHAWNA_FEED (NK Pathology, session 701, 14-Dec-2026): Dr Bhawna's home feed, through the
real Flask mount (lab_door.init) on a MADE-UP lab.db and finance.db (S1304's harness). B1 who may . B2 the JSON . B3
Called . B4 the report check page . B5 Ask to correct -> the lab page -> Corrected . B6 the Portal home bar (hers only)
. B7 Labmate's tables untouched. No server file, no real data.
  python3 walk_s1322.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1322_")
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

app = Flask("w1322")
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


# ================================================================================= S1322: Dr Bhawna's home feed
L2 = sqlite3.connect(os.environ["LAB_DB"])
L2.executescript("""
CREATE TABLE IF NOT EXISTS lm_results (source TEXT, refno TEXT, rid TEXT, code TEXT, value TEXT, unit TEXT, nfrom TEXT,
  nto TEXT, reported TEXT, rep_note TEXT, login TEXT, printed TEXT, booked TEXT, asof TEXT, PRIMARY KEY (source, refno, rid));
CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT,
  reporting TEXT, promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
L2.commit()
L2.close()
L = sqlite3.connect(os.environ["LAB_DB"])
R_CRIT = bill(11, "MADE UP CRIT")
R_URG = bill(12, "MADE UP URGENT")
R_PRN = bill(13, "MADE UP PRINTED")
R_DTH = bill(14, "MADE UP DTH", company="DTH OPD")
L.execute("UPDATE bills SET refby='DR MADEUP' WHERE refno=?", (R_CRIT,))
L.executemany("INSERT INTO lm_results VALUES ('labpc',?,?,?,?,?,?,?,?,NULL,?,NULL,NULL,NULL)", [
    (R_CRIT, "1", "G01S01T02", "6.2", "g/dL", "12", "16", TODAY + " 08:10:00", "RANJIT"),
    (R_CRIT, "2", "G02S01T10", "1.9", "mg/dL", "0.6", "1.2", TODAY + " 08:11:00", "RANJIT"),
    (R_URG, "1", "G01S01T02", "", "g/dL", "12", "16", None, None),
    (R_PRN, "1", "G01S01T02", "13.1", "g/dL", "12", "16", TODAY + " 07:40:00", "SUKHVEER")])
L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
          (R_PRN, TODAY + " 07:50:00"))
L.commit()
L.close()
c0 = J.con()
c0.execute("INSERT INTO lab_sample (machine, day, lab_no, kind, slip_no, urgent, who, at) VALUES ('labpc', ?, '12', 'lab',"
           " '5012', 1, 'shivani', ?)", (TODAY, TODAY + " 07:30:00"))
c0.commit()
c0.close()
setv("lab.journey.on", "1")
setv("lab.desk.logins", "bhawna")
M0 = lm_md5()
HOME, CALLED, REP, REPAPI = "/finance/lab/api/bhawna_home", "/finance/lab/api/bhawna_called", "/finance/lab/report", \
    "/finance/lab/report/api"
LB = sys.modules.get("lab_bhawna")


def gj(p):
    r = cl.get(p)
    try:
        return r.status_code, r.get_json() or {}
    except Exception:                                                      # noqa: BLE001
        return r.status_code, {}


# ---- B1 who may: nobody / a lab staff -> 403; Dr Bhawna (journey on) and the owner -> 200; journey off: her 403
def b1():
    out = {}
    for u in ("", "ranjit", "bhawna", "manoj"):
        as_(u)
        out[u] = (gj(HOME)[0], get(REP + "?k=labpc|" + R_CRIT)[0])
    setv("lab.journey.on", "0")
    as_("bhawna")
    off_b = gj(HOME)[0]
    as_("manoj")
    off_m = gj(HOME)[0]
    setv("lab.journey.on", "1")
    ok = (LB is not None and out[""][0] == 403 and out["ranjit"][0] == 403 and out["bhawna"] == (200, 200) and
          out["manoj"] == (200, 200) and off_b == 403 and off_m == 200 and out["ranjit"][1] == 403)
    return ok, "%s off %s/%s module %s %s" % (out, off_b, off_m, LB is not None, getattr(lab_door, "S1322_FAILED", "-"))


safe("B1", b1)


# ---- B2 the JSON: counts, the critical Hb 6.2 with its patient, the urgent row first with its step, DTH flagged,
#      PS in hand, yesterday not checked (no staff money)
def b2():
    as_("bhawna")
    code, j = gj(HOME)
    cr = j.get("critical") or []
    urg = j.get("urgent") or []
    pend = j.get("pending") or []
    keys = {"counts", "critical", "urgent", "pending", "to_sign", "agilus", "ps", "yesterday"}
    hb = [x for x in cr if x["test"] == "HAEMOGLOBIN"]
    ok = (code == 200 and keys <= set(j) and j["counts"]["urgent"] == 1 and j["counts"]["reported"] == 1 and
          len(hb) == 1 and hb[0]["value"] == "6.2" and hb[0]["name"] == "MADE UP CRIT" and hb[0]["ref_doctor"] ==
          "DR MADEUP" and hb[0]["lab_no"] == "11" and not [x for x in cr if "CREATININE" in x["test"]] and
          len(urg) == 1 and urg[0]["name"] == "MADE UP URGENT" and urg[0]["step"] == "Sample in" and
          urg[0]["report_url"].endswith("labpc|" + R_URG) and
          any(x["dth"] for x in pend if x["name"] == "MADE UP DTH") and
          [x["step"] for x in pend if x["name"] == "MADE UP CRIT"] == ["Entered · not printed"] and
          not [x for x in pend if x["name"] == "MADE UP PRINTED"] and set(j["ps"]) == {"lab", "dth"} and
          j["yesterday"]["matches"] is None)
    return ok, json.dumps({k: j.get(k) for k in ("counts", "critical", "urgent", "yesterday")})[:400]


safe("B2", b2)


# ---- B3 'Called': who and when kept; the critical leaves her list; a lab staff cannot mark it; a made-up rid refused
def b3():
    as_("ranjit")
    a = post(CALLED, {"bkey": "labpc|" + R_CRIT, "rid": "1"})[0]
    as_("bhawna")
    bad = post(CALLED, {"bkey": "labpc|" + R_CRIT, "rid": "99"})[0]
    code, r = post(CALLED, {"bkey": "labpc|" + R_CRIT, "rid": "1"})
    j = gj(HOME)[1]
    row = lc("SELECT called_by, called_at FROM lab_crit_call WHERE bkey=? AND rid='1'", ("labpc|" + R_CRIT,))
    ok = (a == 403 and bad == 404 and code == 200 and r.get("called_by") == "bhawna" and row and row[0][0] == "bhawna"
          and row[0][1] and not [x for x in j.get("critical") or [] if x["test"] == "HAEMOGLOBIN"])
    return ok, "%s %s %s %s %s" % (a, bad, code, r, row)


safe("B3", b3)


# ---- B4 the report check page: Hb in red marked CRITICAL, creatinine red, the five steps, entered by RANJIT
def b4():
    as_("bhawna")
    code, h = get(REP + "?k=labpc|" + R_CRIT)
    ok = (code == 200 and h.count("class='rr bad'") == 2 and "CRITICAL" in h and "Entered by RANJIT" in h and
          h.count("class='y'") == 4 and h.count("class='n'") == 1 and "Looks right" in h and "Ask to correct" in h and
          "MADE UP CRIT" in h)
    return ok, "%s bad %d y %d n %d" % (code, h.count("class='rr bad'"), h.count("class='y'"), h.count("class='n'"))


safe("B4", b4)


# ---- B5 'Ask to correct' goes to the lab: a card on the lab page for the staff; 'Corrected' closes it
def b5():
    as_("bhawna")
    a = post(REPAPI, {"a": "fix", "k": "labpc|" + R_CRIT, "note": "Hb recheck"})
    row = lc("SELECT for_login, note, who FROM lab_rep_check WHERE kind='fix'")
    as_("ranjit")
    h1 = get("/finance/lab/pending")[1]
    b = post(REPAPI, {"a": "fixed", "k": "labpc|" + R_CRIT})
    h2 = get("/finance/lab/pending")[1]
    as_("bhawna")
    h3 = get(REP + "?k=labpc|" + R_CRIT)[1]
    ok = (a[0] == 200 and row == [("ranjit", "Hb recheck", "bhawna")] and "Hb recheck" in h1 and "MADE UP CRIT" in h1 and
          b[0] == 200 and "Hb recheck" not in h2 and "corrected by ranjit" in h3)
    return ok, "%s %s %s %s" % (a, row, "Hb recheck" in h1, b)


safe("B5", b5)


# ---- B6 the green Portal home bar: on her lab pages only; not for the owner, a lab staff, or the JSON
def b6():
    as_("bhawna")
    hd = get("/finance/lab/desk")[1]
    hr = get(REP + "?k=labpc|" + R_CRIT)[1]
    js = cl.get(HOME).get_data(as_text=True)
    as_("manoj")
    ho = get("/finance/lab/desk")[1]
    as_("ranjit")
    hs = get("/finance/lab/pending")[1]
    ok = ("s1322bar" in hd and "href='/portal/'" in hd and "s1322bar" in hr and hd.count("s1322bar") == 1 and
          "s1322bar" not in js and "s1322bar" not in ho and "s1322bar" not in hs)
    return ok, "desk %s rep %s json %s owner %s staff %s" % ("s1322bar" in hd, "s1322bar" in hr, "s1322bar" in js,
                                                            "s1322bar" in ho, "s1322bar" in hs)


safe("B6", b6)


# ---- B7 Labmate's tables untouched by any of it
safe("B7", lambda: (lm_md5() == M0, "changed"))

print("WALK %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
