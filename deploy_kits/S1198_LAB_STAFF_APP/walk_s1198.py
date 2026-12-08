#!/usr/bin/env python3
"""walk_s1198.py -- [3/6] of kit S1198_LAB_STAFF_APP: the staff list, the discharge and the owner's page, mounted the
real way (lab_door.init on a Flask app) on a MADE-UP lab.db in Labmate's / lab_k2's shapes and a made-up finance
setting table; the clock frozen at 09-Dec-2026 09:00 IST. Made-up names only.
  python3 walk_s1198.py <kit to/ dir> [mutant]        last line: WALK <green>/<total>
A mutant changes lab_staff.py in a copy; the control wants every mutant to turn at least one check red.
"""
import datetime as dt
import os
import shutil
import sqlite3
import sys
import tempfile
import types

TO = os.path.abspath(sys.argv[1])
MUT = sys.argv[2] if len(sys.argv) > 2 else ""
MUTANTS = {
    "gate": ('    return bool(u) and str(setting("lab.staff.on", "0")).strip() == "1" and u in staff_logins()',
             '    return bool(u) and u in staff_logins()'),
    "today": ("        if not d or d >= day:", "        if not d:"),
    "rcpt": ("    m = RCPT_RE.search(s)\n    if m:\n        return m.group(1)", "    m = None"),
    "reuse": ('    r = c.execute("SELECT MAX(stamp_no) FROM lab_discharge WHERE stamp_fy=?", (sfy,)).fetchone()',
              '    r = c.execute("SELECT MAX(stamp_no) FROM lab_discharge WHERE stamp_fy=? AND cancelled_at IS NULL",'
              ' (sfy,)).fetchone()'),
    "cancel24": ("    if not owner and now() - t > dt.timedelta(hours=24):", "    if False:"),
    "json": ("    if not request.is_json:\n        return _bad(\"JSON only\", 415)\n    j = request.get_json(silent=True)"
             " or {}\n    a = str(j.get(\"a\") or \"\")\n    key", "    j = request.get_json(silent=True) or dict("
             "request.form)\n    a = str(j.get(\"a\") or \"\")\n    key"),
    "fy": ("    sfy = fy_of(today())\n    c.execute(\"BEGIN IMMEDIATE\")", "    sfy = fy_of(dod)\n    c.execute(\"BEGIN"
           " IMMEDIATE\")"),
    "register": ("AND COALESCE(TRIM(paid_month),'')='' AND COALESCE(dod,'')<>''", "AND COALESCE(dod,'')<>''"),
}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
W = tempfile.mkdtemp(prefix="w1198_")
MOD = os.path.join(W, "mod")
shutil.copytree(TO, MOD, ignore=shutil.ignore_patterns("__pycache__"))
if MUT:
    p = os.path.join(MOD, "lab_staff.py")
    s = open(p, encoding="utf-8").read()
    a, b = MUTANTS[MUT]
    assert s.count(a) == 1, "mutant %s does not apply" % MUT
    open(p, "w", encoding="utf-8").write(s.replace(a, b))
LAB = os.path.join(W, "lab.db")
FIN = os.path.join(W, "fin.db")
os.environ["LAB_DB"] = LAB

# ------------------------------------------------------------------------------------------------- made-up data
c = sqlite3.connect(LAB)
c.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE test_master (source TEXT, key TEXT, row TEXT, asof TEXT, PRIMARY KEY (source, key));
CREATE TABLE admissions_labmate (ipd_no TEXT, fy TEXT, class TEXT, companies TEXT, first_bill TEXT, last_bill TEXT,
 bills INTEGER, net_total REAL, PRIMARY KEY (ipd_no, fy));
CREATE TABLE admissions (id INTEGER PRIMARY KEY AUTOINCREMENT, fy TEXT, scheme TEXT, sheet TEXT, sno INTEGER, month TEXT,
 name TEXT, name_key TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT,
 bill_dates TEXT, remarks TEXT, source TEXT, loaded_from TEXT, loaded_at TEXT);
""")
B = [  # refno, date, srl, name, company, oth, ipd, net, receipt, cancelled
    ("B1", "2026-11-10", "11", "Asha Old", "DTH OPD", "", None, 300, 0, 0),
    ("B2", "2026-12-06", "21", "Ramesh Kumar", "DTH IPD", "IPD-1290", "1290", 1450, 0, 0),
    ("B3", "2026-12-06", "22", "Rcpt Typed", "DTH OPD", "R-5521", None, 500, 0, 0),
    ("B4", "2026-12-07", "23", "Bare Number", "DTH OPD", "5522", None, 400, 0, 0),
    ("B5", "2026-12-07", "42", "Sunita Devi", "DTH AYUSHMAN", "", None, 900, 0, 0),
    ("B6", "2026-11-20", "43", "Old Tpa", "DTH CASHLESS", "", None, 700, 0, 0),
    ("B7", "2026-12-07", "64", "Kamla Devi", "1 NKP", "IPD 1272", None, 450, 0, 0),
    ("B8", "2026-12-02", "71", "Rajesh Gupta", "DTH AYUSHMAN", "IPD NO=1244", "1244", 750, 0, 0),
    ("B8b", "2026-12-04", "72", "Rajesh Gupta", "DTH AYUSHMAN", "IPD NO=1244", "1244", 650, 0, 0),
    ("B9", "2026-12-08", "81", "Mohd Salim", "DTH AYUSHMAN", "IPD 1281", "1281", 900, 0, 0),
    ("B10", "2026-12-06", "91", "Cancelled One", "DTH OPD", "", None, 200, 0, 1),
    ("B11", "2026-12-09", "92", "Today One", "DTH OPD", "", None, 250, 0, 0),
    ("B12", "2026-11-12", "93", "Geeta Rani", "DTH CASHLESS", "IPD 1190", "1190", 3250, 0, 0),
    ("B13", "2026-12-07", "94", "Paid Nkp", "1 NKP", "R 7788", None, 600, 600, 0),
]
for (ref, d, srl, nm, comp, oth, ipd, net, rc, can) in B:
    y, m = int(d[:4]), int(d[5:7])
    a0 = y if m >= 4 else y - 1
    c.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, company, oth_refno, ipd_no, net, receipt,"
              " cancelled) VALUES ('labpc',?,?,?,?,?,?,?,?,?,?,?)",
              (ref, d, "%d-%02d" % (a0, (a0 + 1) % 100), srl, nm, comp, oth, ipd, net, rc, can))
c.execute("INSERT INTO bill_tests VALUES ('labpc','B8','CBC',NULL,'x')")
c.execute("INSERT INTO bill_tests VALUES ('labpc','B8b','LFT',NULL,'x')")
c.execute("INSERT INTO test_master VALUES ('labpc','h1','{\"booked_code\": \"CBC\", \"desc\": \"HB,TLC,DLC\", "
          "\"name\": \"Arial\"}','x')")
c.execute("INSERT INTO test_master VALUES ('labpc','h2','{\"booked_code\": \"LFT\", \"desc\": \"LIVER FUNCTION TEST\", "
          "\"name\": \"Verdana\"}','x')")
for row in (("1244", "2026-27", "ayushman", "2026-12-02", "2026-12-04", 2, 1400),
            ("1281", "2026-27", "ayushman", "2026-12-08", "2026-12-08", 1, 900),
            ("1290", "2026-27", "dth_ipd", "2026-12-06", "2026-12-06", 1, 1450),
            ("1190", "2026-27", "tpa", "2026-11-12", "2026-11-12", 1, 3250)):
    c.execute("INSERT INTO admissions_labmate VALUES (?,?,?,'{}',?,?,?,?)", row)
for (fy, sch, nm, ipd, doa, dod, amt, paid) in (
        ("2026-27", "tpa", "Geeta Rani", "1190", "2026-11-12", "2026-11-18", 3250, ""),
        ("2026-27", "ayushman", "Paid Person", "1100", "2026-10-01", "2026-10-05", 999, "Nov 2026"),
        ("2026-27", "ayushman", "Still In", "1250", "2026-12-03", "", 500, "")):
    c.execute("INSERT INTO admissions (fy, scheme, name, ipd, doa, dod, amount, paid_month, source) VALUES"
              " (?,?,?,?,?,?,?,?,'excel')", (fy, sch, nm, ipd, doa, dod, amt, paid))
c.commit()
c.close()
f = sqlite3.connect(FIN)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT)")
for k, v in (("darpan.owners", "manoj"), ("lab.staff.logins", "ranjeet,sukhveer"), ("lab.staff.on", "0"),
             ("lab.staff.since", "2026-12-01")):
    f.execute("INSERT INTO setting VALUES (?,?,NULL)", (k, v))
f.commit()
f.close()

# ------------------------------------------------------------------------------------------------ the real mount
WHO = {"user": "manoj"}
fa = types.ModuleType("finance_app")
fa.current_user = lambda: {"user": WHO["user"], "role": "x"}
sys.modules["finance_app"] = fa
sys.path.insert(0, MOD)
from flask import Flask                                                     # noqa: E402
import lab_door                                                             # noqa: E402
import lab_staff as LS                                                      # noqa: E402

CLOCK = [dt.datetime(2026, 12, 9, 9, 0, tzinfo=IST)]
LS.now = lambda: CLOCK[0]
app = Flask("w1198")
app.config["TESTING"] = True
lab_door.init(app, lambda: sqlite3.connect(FIN))
cl = app.test_client()
res = []


def check(name, ok, why=""):
    res.append(bool(ok))
    print("%s %s%s" % ("ok " if ok else "RED", name, ("  -- " + why) if (why and not ok) else ""))


def as_(u):
    WHO["user"] = u


def get(path):
    r = cl.get(path)
    return r.status_code, r.get_data(as_text=True)


def post(path, body):
    r = cl.post(path, json=body)
    try:
        return r.status_code, r.get_json() or {}
    except Exception:                                                       # noqa: BLE001
        return r.status_code, {}


def setv(k, v):
    f2 = sqlite3.connect(FIN)
    f2.execute("INSERT INTO setting VALUES (?,?,NULL) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    f2.commit()
    f2.close()


S = "/finance/lab/subah"
as_("manoj")
st, h = get(S)
check("W1 the owner opens the staff list; the logo", st == 200 and "सुबह की लिस्ट" in h and "/finance/lab/logo.png" in h,
      str(st))
as_("ranjeet")
check("W2 Ranjeet refused while lab.staff.on = 0", get(S)[0] == 403)
setv("lab.staff.on", "1")
as_("sukhveer")
st, h = get(S)
check("W3 Sukhveer admitted once on", st == 200, str(st))
as_("shivani")
check("W4 another login refused", get(S)[0] == 403 and post(S + "/api", {"a": "receipt"})[0] == 403)
as_("sukhveer")
st, h = get(S)
check("W5 DTH PAID: the bill with no receipt asked; R-5521, a bare 5522, a cancelled and today's bill not",
      "Ramesh Kumar" in h and "Rcpt Typed" not in h and "Bare Number" not in h and "Cancelled One" not in h
      and "Today One" not in h)
check("W6 the backlog before the start day as one batch", "नवंबर–दिसंबर के पुराने: 1" in h and "Asha Old" not in h
      and "Asha Old" in get(S + "?batch=receipt")[1])
check("W7 IPD asked for the Ayushman bill without one; the older TPA bill in the batch", "Sunita Devi" in h and
      "Old Tpa" not in h and "Old Tpa" in get(S + "?batch=ipd")[1])
check("W8 a 1 NKP bill carrying an IPD raises the company doubt; one with a Labmate receipt... still asked once",
      "Kamla Devi" in h and "IPD 1272" in h)
check("W9 UHID + admission date asked (new IPD and a few older)", "Mohd Salim" in h and "IPD 1281" in h and
      "IPD 1190" in h)
check("W10 the IPD open 7 days asked; the one admitted yesterday not", h.count("7 दिन से खुला IPD") == 1 and
      "href='/finance/lab/subah/discharge/ipd?ipd=1244" in h and "ipd=1281&fy=2026-27'>डिस्चार्ज करें" not in h)
check("W11 the discharge register line: the unpaid admission only", "Geeta Rani" in h and "Paid Person" not in h
      and "Still In" not in h)
r = cl.post(S + "/api", data={"a": "receipt", "key": "labpc|B2", "v": "5521"})
check("W12 a form post (not JSON) refused", r.status_code == 415, str(r.status_code))
st, j = post(S + "/api", {"a": "receipt", "key": "labpc|B2", "v": "abc"})
check("W13a a receipt that is not a number refused", st == 400)
st, j = post(S + "/api", {"a": "receipt", "key": "labpc|B2", "v": "05521"})
db = sqlite3.connect(LAB)
row = db.execute("SELECT value, who, via FROM lab_answer WHERE kind='bill' AND key='labpc|B2' AND field='receipt'"
                 ).fetchone()
check("W13 the receipt saved with who and via; the line leaves the list", st == 200 and row == ("5521", "sukhveer",
                                                                                             "staff")
      and "Ramesh Kumar" not in get(S)[1], str(row))
st, j = post(S + "/api", {"a": "ipd", "key": "labpc|B5", "v": "1301"})
check("W14 the IPD saved; the line leaves", st == 200 and "Sunita Devi" not in get(S)[1])
st, j = post(S + "/api", {"a": "uhid", "key": "1281|2026-27", "uhid": "447123", "doa": "2026-12-08"})
st2, j2 = post(S + "/api", {"a": "uhid", "key": "1190|2026-27", "uhid": "447000", "doa": "2026-12-10"})
check("W15 UHID + date saved; a future date refused", st == 200 and st2 == 400 and "Mohd Salim" not in get(S)[1])
st, j = post(S + "/api", {"a": "register", "key": "1", "v": "haan"})
check("W16 the register answer taken; no other unpaid admission to ask", st == 200 and
      "डिस्चार्ज रजिस्टर में एंट्री" not in get(S)[1])
st, j = post(S + "/api", {"a": "company", "key": "labpc|B7", "v": "tpa"})
as_("manoj")
st2, hf = get("/finance/lab/fix")
nid = db.execute("SELECT id FROM lab_answer WHERE kind='company' AND key='labpc|B7'").fetchone()[0]
st3, j3 = post("/finance/lab/fix/api", {"a": "change", "id": nid})
setrow = db.execute("SELECT value, who FROM lab_answer WHERE kind='company' AND key='labpc|B7' AND field='set'"
                    ).fetchone()
check("W17 the company note reaches the owner as information; his Change is recorded",
      st == 200 and st2 == 200 and "Change to TPA" in hf and st3 == 200 and setrow == ("tpa", "manoj"), str(setrow))
st, j = post("/finance/lab/fix/api", {"a": "stamp_start", "fy": "2026-27", "v": "147"})
as_("sukhveer")
st2, h = get(S + "/discharge")
r = cl.get(S + "/discharge?ipd=1244")
check("W18 the discharge list shows the open Ayushman/TPA IPDs; a typed IPD goes to its summary",
      st == 200 and st2 == 200 and "IPD 1244" in h and "IPD 1281" in h and "IPD 1290" not in h and r.status_code == 302,
      "%s %s %s" % (st, st2, r.status_code))
st, h = get(S + "/discharge/ipd?ipd=1244&fy=2026-27")
check("W19 the summary: every bill, the test names from the description, the total",
      st == 200 and "HB,TLC,DLC" in h and "LIVER FUNCTION TEST" in h and "₹ 1,400" in h and "Arial" not in h)
st, j = post(S + "/api", {"a": "discharge", "ipd": "1244", "fy": "2026-27", "dod": "2026-12-09"})
st2, j2 = post(S + "/api", {"a": "discharge", "ipd": "1281", "fy": "2026-27", "dod": "2026-12-09"})
s1 = db.execute("SELECT stamp_fy, stamp_no FROM lab_discharge WHERE ipd='1244'").fetchone()
s2 = db.execute("SELECT stamp_fy, stamp_no FROM lab_discharge WHERE ipd='1281'").fetchone()
st3, h3 = get(j.get("go", "/x"))
check("W20 the stamp numbers continue the paper series (147, 148); the number shown on the same screen",
      st == 200 and st2 == 200 and s1 == ("2026-27", 147) and s2 == ("2026-27", 148) and
      "<div class='n'>147</div>" in h3 and "बुकिंग स्लिप" in h3, "%s %s" % (s1, s2))
st, j = post(S + "/api", {"a": "discharge", "ipd": "1244", "fy": "2026-27", "dod": "2026-12-09"})
h = get(S + "/discharge")[1]
check("W21 a second discharge of the same IPD refused; it leaves the open list and the 7-day line",
      st == 400 and "IPD 1244" not in h and "ipd=1244&fy" not in get(S)[1])
d2 = db.execute("SELECT id FROM lab_discharge WHERE ipd='1281'").fetchone()[0]
st, j = post(S + "/api", {"a": "cancel", "id": d2})
st2, j2 = post(S + "/api", {"a": "discharge", "ipd": "1281", "fy": "2026-27", "dod": "2026-12-09"})
n3 = db.execute("SELECT stamp_no FROM lab_discharge WHERE ipd='1281' AND cancelled_at IS NULL").fetchone()
check("W22 the staff cancel within 24 h; the number is never reused (149 next)", st == 200 and st2 == 200 and
      n3 == (149,), str(n3))
CLOCK[0] = dt.datetime(2026, 12, 10, 10, 0, tzinfo=IST)
d1 = db.execute("SELECT id FROM lab_discharge WHERE ipd='1244'").fetchone()[0]
st, j = post(S + "/api", {"a": "cancel", "id": d1})
as_("manoj")
st2, j2 = post(S + "/api", {"a": "cancel", "id": d1})
check("W23 after 24 h the staff cannot cancel; the owner can", st == 400 and st2 == 200, "%s %s" % (st, st2))
st, j = post("/finance/lab/fix/api", {"a": "stamp_start", "fy": "2026-27", "v": "500"})
check("W24 the starting number cannot be set once numbers are issued", st == 400)
db.execute("UPDATE bills SET oth_refno='R-9999' WHERE refno='B2'")
db.commit()
st, h = get("/finance/lab/fix")
st2, j2 = post("/finance/lab/fix/api", {"a": "keep", "key": "labpc|B2", "f": "receipt"})
check("W25 Labmate typing a different receipt later is shown as a conflict; Keep closes it",
      st == 200 and "Labmate changed after an answer" in h and "Keep 5521" in h and st2 == 200 and
      "Keep 5521" not in get("/finance/lab/fix")[1])
as_("sukhveer")
check("W26 the owner's page and its taps refuse the staff", get("/finance/lab/fix")[0] == 403 and
      post("/finance/lab/fix/api", {"a": "seen", "id": 1})[0] == 403)
CLOCK[0] = dt.datetime(2026, 12, 9, 9, 0, tzinfo=IST)
db.execute("INSERT INTO admissions_labmate VALUES ('1255','2026-27','tpa','{}','2026-12-01','2026-12-02',1,100)")
db.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, company, oth_refno, ipd_no, net, receipt,"
           " cancelled) VALUES ('labpc','B20','2026-12-01','2026-27','5','Snooze Me','DTH CASHLESS','IPD 1255','1255',"
           "100,0,0)")
db.commit()
h1 = get(S)[1]
st, j = post(S + "/api", {"a": "still_in", "key": "1255|2026-27"})
check("W27 'abhi bharti hai' holds the 7-day line for a week", "ipd=1255&fy=2026-27'>डिस्चार्ज करें" in h1 and st == 200
      and "ipd=1255&fy=2026-27'>डिस्चार्ज करें" not in get(S)[1])
r = cl.get("/finance/lab/logo.png")
check("W28 the logo is served", r.status_code == 200 and r.mimetype == "image/png" and r.data[:4] == b"\x89PNG")
as_("manoj")
check("W29 S1194's discharge page still answers on the same blueprint", cl.get("/finance/lab/discharge").status_code
      == 200 and getattr(lab_door, "S1198_FAILED", "x") is None)
CLOCK[0] = dt.datetime(2027, 4, 1, 10, 0, tzinfo=IST)
c2 = LS.con_rw()
did, no = LS.file_discharge(c2, "1190", "2026-27", "2027-03-31", "sukhveer")
sfy = c2.execute("SELECT stamp_fy FROM lab_discharge WHERE id=?", (did,)).fetchone()[0]
c2.close()
check("W30 the series follows the FILING day: filed 01-Apr-2027 -> 2027-28 number 1", sfy == "2027-28" and no == 1,
      "%s %s" % (sfy, no))
db.close()
if not os.environ.get("KEEPW"):
    shutil.rmtree(W, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
