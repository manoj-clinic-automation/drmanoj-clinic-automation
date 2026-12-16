#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(S1345 edition, 15-Dec-2026: W2's night sample is late only after the lab's 10:00 morning time -- before 10:01 IST its real lateness must be 0, after it more than 0; the check was green only after 10:00.)
walk_s1330.py -- S1330_LAB_CRIT_UNITS (NK Pathology, session 702, 14-Dec-2026): S1329's walk + W8 the critical units: Dr Bhawna's home feed, through the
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
TMP = tempfile.mkdtemp(prefix="w1330_")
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


# ================================================================================= S1329: the parent's shape + carried
YDAY = (NOW.date() - dt.timedelta(days=1)).isoformat()
OLD5 = (NOW.date() - dt.timedelta(days=5)).isoformat()


def old_bill(day, hhmm, srl, name, printed=False, code="G01S01T02"):
    L3 = sqlite3.connect(os.environ["LAB_DB"])
    N[0] += 1
    ref = "r%d" % N[0]
    L3.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled) VALUES"
               " ('labpc', ?, ?, ?, ?, '', 300, 300, 0, 0)", (ref, day + " " + hhmm + ":00", str(srl), name))
    L3.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, code))
    if printed:
        L3.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                   (ref, day + " 23:00:00"))
    L3.commit()
    L3.close()
    return ref


R_Y = old_bill(YDAY, "21:40", 31, "MADE UP NIGHT")
R_YP = old_bill(YDAY, "20:10", 32, "MADE UP NIGHT PRINTED", printed=True)
R_O = old_bill(OLD5, "19:00", 33, "MADE UP FIVE DAYS")
D2 = (NOW.date() - dt.timedelta(days=1)).isoformat()
D6 = (NOW.date() - dt.timedelta(days=6)).isoformat()
D9 = (NOW.date() - dt.timedelta(days=9)).isoformat()
R_CUL = old_bill(D2, "10:00", 34, "MADE UP CULTURE", code="G03S01T11")
R_FN = old_bill(D6, "11:00", 35, "MADE UP FNAC", code="G04S01T12")
R_CUL9 = old_bill(D9, "09:00", 36, "MADE UP OLD CULTURE", code="G03S01T11")
M0 = lm_md5()


def ev_count():
    return lc("SELECT COUNT(*) FROM lab_event")[0][0], lc("SELECT COUNT(*) FROM lab_match")[0][0]


# ---- W1 the parent's keys, every url a path on this site under /finance/lab
def w1():
    as_("bhawna")
    code, j = gj(HOME)
    rows = (j.get("urgent") or []) + (j.get("pending") or [])
    need = {"ok", "counts", "ps", "critical", "called_url", "urgent", "pending", "pending_more", "to_sign",
            "to_sign_url", "agilus", "money"}
    rk = {"name", "lab_no", "tests", "doctor", "dth", "due", "late_min", "step", "url"}
    cr = j.get("critical") or []
    urls = [r["url"] for r in rows] + [j.get("called_url"), j.get("to_sign_url"), (j.get("agilus") or {}).get("url"),
                                        (j.get("money") or {}).get("url")]
    ok = (code == 200 and j.get("ok") is True and need <= set(j) and rows and all(rk <= set(r) for r in rows) and
          all(isinstance(r["tests"], str) and isinstance(r["late_min"], int) for r in rows) and
          cr and all({"id", "test", "value", "name", "lab_no", "doctor"} <= set(x) for x in cr) and
          cr[0]["doctor"] == "DR MADEUP" and cr[0]["lab_no"] == R_CRIT and
          all(isinstance(u, str) and u.startswith("/finance/lab") for u in urls) and
          isinstance(j["money"]["total_p"], int) and {"n", "oldest_days", "url"} <= set(j["agilus"]) and
          len(j["pending"]) <= 2 and isinstance(j["pending_more"], int) and
          {"lab_no_short", "tests_list", "ref_doctor", "promised_by", "report_url"} <= set(rows[0]))   # old keys kept
    return ok, json.dumps({k: j.get(k) for k in ("counts", "critical", "urgent", "pending", "pending_more", "money")})[:600]


safe("W1", w1)


def long_all(j):
    return (j.get("urgent") or []) + (j.get("pending") or []) + (j.get("pending_all") or [])


# ---- W2 carried: last night's unprinted sample is on her list, marked when it came in; printed one and 5-day-old one not;
#      lab.carry.days 7 brings the 5-day one; 0 brings none
def w2():
    as_("bhawna")
    e0 = ev_count()
    j = gj(HOME)[1]
    allr = (j.get("urgent") or []) + (j.get("pending") or [])
    full = j["counts"]["pending"]
    night = [r for r in allr if r["name"] == "MADE UP NIGHT"]
    names = [r["name"] for r in allr]
    e1 = ev_count()
    setv("lab.carry.short", "7")
    j7 = gj(HOME)[1]
    setv("lab.carry.short", None)
    setv("lab.carry.days", "0")
    j0 = gj(HOME)[1]
    setv("lab.carry.days", None)
    ok = (len(night) == 1 and night[0]["carried"] is True and
          night[0]["due"] == "yday 21:40" and night[0]["late_min"] == 0 and (night[0]["late_min_real"] > 0 if J.now() >= J.now().replace(hour=10, minute=1, second=0, microsecond=0) else night[0]["late_min_real"] == 0) and
          [r["name"] for r in j["pending_all"]].index("MADE UP NIGHT") < [r["name"] for r in j["pending_all"]].index("OLD ONE") and "MADE UP NIGHT PRINTED" not in names and "MADE UP FIVE DAYS" not in names and
          "MADE UP FIVE DAYS" in [r["name"] for r in long_all(j7)] and j0["counts"]["carried"] == 0 and
          e0 == e1)
    return ok, "carried %s night %s names %s ev %s->%s c7 %s c0 %s full %s" % (j["counts"].get("carried"), len(night), names, e0, e1,
                                                                       j7["counts"].get("carried"), j0["counts"].get("carried"), (full, j0["counts"]["pending"]))


safe("W2", w2)


# ---- W3 'Called' with the parent's {id}; it leaves her list; a made-up id refused
def w3():
    as_("bhawna")
    j = gj(HOME)[1]
    cid = [x["id"] for x in j["critical"] if x["test"] == "HAEMOGLOBIN"][0]
    bad = post(j["called_url"], {"id": "labpc|%s#99" % R_CRIT})[0]
    code, k = post(j["called_url"], {"id": cid})
    after = [x for x in gj(HOME)[1]["critical"] if x["id"] == cid]
    return (bad == 404 and code == 200 and k.get("ok") is True and k.get("called_by") == "bhawna" and not after,
            "bad %s code %s %s after %s" % (bad, code, k, after))


safe("W3", w3)


# ---- W4 no 'Portal home' bar of NK's own any more (the parent's S1321 draws it)
def w4():
    as_("bhawna")
    hd = get(WEB.DESK)[1]
    hr = get(REP + "?k=labpc|" + R_CRIT)[1]
    return ("s1322bar" not in hd and "s1322bar" not in hr and "Portal home" not in hd and len(hd) > 200,
            "desk %s rep %s" % ("s1322bar" in hd, "s1322bar" in hr))


safe("W4", w4)


# ---- W5 who may is unchanged: a lab staff 403, the owner 200
def w5():
    as_("ranjit")
    a = gj(HOME)[0]
    as_("manoj")
    b = gj(HOME)[0]
    return a == 403 and b == 200, "%s %s" % (a, b)


safe("W5", w5)

# ---- W7 long tests (his word 13:00): a culture of yesterday within its 3 days -> 'due dd-mm', long, after today's;
#      an FNAC of 6 days ago -> 'variable · day 7'; an ordinary test of 5 days ago not carried; a culture 9 days old
#      still carried (over due: its came-in time); counts.long
def w7():
    as_("bhawna")
    j = gj(HOME)[1]
    rows = {r["name"]: r for r in (j.get("pending_all") or [])}
    cul, fn, c9 = rows.get("MADE UP CULTURE"), rows.get("MADE UP FNAC"), rows.get("MADE UP OLD CULTURE")
    names = [r["name"] for r in j.get("pending_all") or []]
    ok = (cul and cul["long"] and cul["due"].startswith("due ") and cul["late_min"] == 0 and
          fn and fn["variable"] and fn["due"] == "variable · day 7" and fn["late_min"] == 0 and
          c9 and c9["overdue"] and "MADE UP FIVE DAYS" not in names and j["counts"]["long"] >= 3 and
          names.index("MADE UP CULTURE") > names.index("MADE UP NIGHT") and names[-1] in ("MADE UP CULTURE", "MADE UP FNAC"))
    return ok, "cul %s fn %s c9 %s names %s long %s" % (cul and cul["due"], fn and fn["due"], c9 and c9["due"], names,
                                                        j["counts"].get("long"))


safe("W7", w7)

# ---- W8 critical limits read the live units (read live 13:3x): TLC '/cu mm' 16110 not critical, 45000 and 1500 critical;
#      Serum Ionic Calcium 4.35 mg/dL not, 2.9 yes, 1.7 mmol/L yes; total calcium 6.0 yes; platelets '/cu mm' 15000 yes,
#      150000 not; Hb 6.2 yes
def w8():
    LBm = sys.modules.get("lab_bhawna")
    cases = [("TOTAL LEUCOCYTIC COUNT", "/cu mm", "16110", None), ("TOTAL LEUCOCYTIC COUNT", "/cu mm", "45000", "high"),
             ("TOTAL LEUCOCYTIC COUNT", "/cu mm", "1500", "low"), ("Serum Ionic Calcium", "mg/dL", "4.35", None),
             ("Serum Ionic Calcium", "mg/dL", "2.9", "low"), ("Ionised Calcium", "mmol/L", "1.7", "high"),
             ("Serum Calcium", "mg/dL", "6.0", "low"), ("PLATELET COUNT", "/cu mm", "15000", "low"),
             ("PLATELET COUNT", "/cu mm", "150000", None), ("HAEMOGLOBIN", "g/dL", "6.2", "low")]
    bad = [(n, u, v, LBm.is_critical(n, u, v)) for n, u, v, want in cases if LBm.is_critical(n, u, v) != want]
    return not bad, bad


safe("W8", w8)

# ---- W6 Labmate's tables untouched by any of it
safe("W6", lambda: (lm_md5() == M0, "changed"))

print("WALK %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
