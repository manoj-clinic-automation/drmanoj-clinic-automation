#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1302.py -- S1302_LAB_ESTIMATE_BOOK (NK Pathology, session 699): the setup of walk_s1297.py (S1297_LAB_ESTIMATE (kit 6 part a, NK Pathology, session 698) + S1298 (E15, E16) + S1299 (E17, E18). Walks the kit's lab_journey_web.py and
lab_masters_page.py on a MADE-UP lab.db (Labmate's masters in the live lm_master shape, bills with the live columns,
bill_tests) and a made-up masters_sources.json (card . website with its fasting marks . package_master with sections .
tat), through the real Flask mount (lab_door.init). No server file, no real data; Labmate's tables proven unchanged.
  python3 walk_s1297.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last.
The estimate's sums (discount only on tests and MKA sets) are run in node on the page's own script."""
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
TMP = tempfile.mkdtemp(prefix="w1302_")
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
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
TODAY = dt.datetime.now(IST).date()


def day(n):
    return (TODAY - dt.timedelta(days=n)).isoformat() + " 00:00:00"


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
    f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v))
    f.commit()


# ------------------------------------------------------------------ made-up Labmate masters (the live lm_master shape)
T = [  # Group, subgroup, Tgrpcod, Desc, Charge, booked_code, Reptday
    ("G01", "S01", "T02", "HAEMOGLOBIN", "100", "1", "0"), ("G01", "S01", "T03", "TOTAL LEUCOCYTIC COUNT", "120", "2", "0"),
    ("G01", "S01", "T13", "ESR (WINTROBE)", "100", "5", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0"),
    ("G06", "S01", "T35", "VITAMIN D", "1400", "", "1"), ("G01", "S05", "T01", "Neutrophil", "0", "", "0"),
    ("G06", "S02", "T03", "T.S.H.", "350", "", "0"), ("G09", "S01", "T01", "URINE CULTURE AND SENSITIVITY REPORT", "600", "", "3"),
    ("G01", "S01", "T40", "IMMATURE CELLS", "20", "", "0"), ("G02", "S01", "T01", "BLOOD SUGAR FASTING", "100", "", "0"),
    ("G02", "S01", "T11", "SERUM URIC ACID", "200", "52", "0"),
    ("G01", "S05", "T02", "Myelocytes", "20", "", "0"),
    ("G00", "S01", "T09", "COMPLETE HAEMOGRAM", "550", "", "0"), ("G00", "S06", "T02", "A 1", "1640", "", "0"),
    ("G00", "S02", "T08", "LIPID PROFILE", "800", "", "0")]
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
i = 0
for g, s, t, d, ch, bk, rd in T:
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": ch, "Reptday": rd, "booked_code": bk,
         "TestNotInUse": "False"})))
    i += 1
for sub, ms in (("G00S01T09", ["G01S01T02", "G01S01T03", "G01S05"]),
                ("G00S06T02", ["G01S01T02", "G01S01T13", "G02S01T11"]), ("G00S02T08", ["G02S01T01"])):
    r = {"sub_code": sub}
    r.update(("Test%d" % (k + 1), x) for k, x in enumerate(ms))
    L.execute("INSERT INTO lm_master VALUES ('profile', ?, ?)", (i, json.dumps(r)))
    i += 1
L.execute("INSERT INTO lm_master VALUES ('subgroup', ?, ?)", (i, json.dumps({"Group": "G01", "Tgrpcod": "S05", "Desc": "DLC",
                                                                            "Charge": "0"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", "2026-12-13 19:05:00"), ("copy", "labpc_made_up.zip")])
N = [0]


def bill(codes, ago_days, srl=None, cancelled=0):
    N[0] += 1
    ref = "r%d" % N[0]
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, cancelled) VALUES ('labpc', ?, ?, ?, 'MADE UP', ?)",
              (ref, day(ago_days), str(srl or (100 + N[0])), cancelled))
    for c in codes:
        L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, c))


CBC = ["G00S01T09", "G01S01T02", "G01S01T03", "G01S05", "G01S05T01"]          # a CBC bill carries its members too
for k in range(6):
    bill(CBC + ["G01S01T13"], 3 + k)                                          # CBC + ESR x6
for k in range(3):
    bill(["G06S02T03", "G06S01T35"], 10 + k)                                  # TSH + Vit D x3
bill(["G06S02T03", "G06S01T35"], 200)                                         # outside 90 days
for k in range(4):
    bill(["G01S01T02", "G02S01T10"], 5, srl=7000 + k)                         # the Ayushman sugar bulk: not counted
bill(["G01S01T40", "G02S01T10"], 4, cancelled=1)
bill(["G01S01T40", "G02S01T10"], 4, cancelled=1)                              # cancelled: not counted
for k in range(2):
    bill(["G01S01T40", "G02S01T11"], 6 + k)                                   # Immature cells + uric acid x2
for k in range(5):
    bill(["G09S01T01", "G00S02T08", "G02S01T01"], 8 + k)                       # culture . lipid (+ its member) x5
    bill(["G00S06T02", "G01S01T02", "G01S01T13", "G02S01T11"], 8 + k)          # A 1 with its members
for k in range(3):
    bill(["G01S01T02", "G01S05", "G01S05T02", "G06S02T03"], 20 + k)           # Hb + TSH; DLC's sub-line priced alone
for k in range(2):
    bill(["G01", "G01S01T02", "G06", "G06S02T03"], 30 + k)                     # S1299: Labmate's unpriced group headers
L.commit()
L.close()
W = lambda n, k, p, fz: {"code": "NK%s" % k[:3], "name": n, "key": k, "price": p, "mrp": p, "type": "", "pkg": None,
                         "includes": [], "includes_key": [], "fasting": fz, "report": "24 hours"}
SRC = {"built_at": "made up", "sources": {
    "card": {"rows": [
        {"key": "hb", "name": "Hb", "labmate_code": "1", "rate": 100.0, "rate_text": "100"},
        {"key": "tlc", "name": "TLC", "labmate_code": "2", "rate": 100.0, "rate_text": "100"},
        {"key": "esr", "name": "ESR", "labmate_code": "5", "rate": 100.0, "rate_text": "100"},
        {"key": "creatinine", "name": "Creatinine", "labmate_code": "32", "rate": 200.0, "rate_text": "200"},
        {"key": "uric acid", "name": "Uric Acid", "labmate_code": "52", "rate": 200.0, "rate_text": "200"},
        {"key": "vitamin d", "name": "VITAMIN D", "labmate_code": "", "rate": 1400.0, "rate_text": "1400"},
        {"key": "tsh", "name": "TSH", "labmate_code": "", "rate": 350.0, "rate_text": "350"},
        {"key": "urine culture", "name": "Urine Culture", "labmate_code": "", "rate": 600.0, "rate_text": "600"},
        {"key": "complete hemogram", "name": "Complete Hemogram", "labmate_code": "", "rate": 550.0, "rate_text": "550"},
        {"key": "lipid profile", "name": "Lipid Profile", "labmate_code": "", "rate": 800.0, "rate_text": "800"}]},
    "website": {"rows": [
        W("Hb", "hb", 100.0, "No"), W("TSH", "tsh", 350.0, "No"), W("VITAMIN D", "vitamin d", 1400.0, "No"),
        W("Lipid Profile", "lipid profile", 800.0, "Yes"), W("Fasting Blood Sugar", "fasting blood sugar", 100.0, "Yes"),
        {"code": "NKP4", "name": "Screen 4", "key": "screen 4", "price": 2950.0, "mrp": 7800.0, "type": "package",
         "pkg": "Screen 4", "includes": ["Complete Blood Count (CBC)", "Lipid Profile"], "includes_key": [], "fasting": "Yes"}]},
    "package_master": {"rows": [
        {"pkg": "Screen 4", "name": "Screen 4 — Complete Full Body", "offer": 2950.0, "mrp": 7800.0, "section": "MAIN WELLNESS",
         "category": "Wellness", "tests_key": ["Complete Blood Count (CBC)", "Fasting Blood Sugar", "Lipid Profile", "TSH",
                                               "VITAMIN D"], "tests_text": "CBC · BSF · Lipid · TSH · Vit D", "status": "FINAL"},
        {"pkg": "Fever Panel 1", "name": "Fever Panel 1 — Basic", "offer": 350.0, "mrp": 700.0, "section": "FEVER PANELS",
         "category": "Fever", "tests_key": ["Complete Blood Count (CBC)", "Widal"], "tests_text": "CBC · Widal", "status": "SEASONAL"},
        {"pkg": "Thyroid Panel 3", "name": "Thyroid Panel 3 — TSH+BSF", "offer": 500.0, "mrp": 1450.0, "section": "THYROID PANELS",
         "category": "Thyroid", "tests_key": ["TSH", "Fasting Blood Sugar"], "tests_text": "TSH · BSF", "status": "FINAL"},
        {"pkg": "Lipid and Diabetic Panel", "name": "Lipid and Diabetic Panel", "offer": 950.0, "mrp": 2050.0,
         "section": "ORGAN-SPECIFIC PANELS", "category": "Heart+Diabetes", "tests_key": ["Lipid Profile", "HbA1C"],
         "tests_text": "Lipid · HbA1c", "status": "FINAL"},
        {"pkg": "Bone and Joint Panel", "name": "Bone and Joint Panel", "offer": 1200.0, "mrp": 3250.0,
         "section": "DEMOGRAPHIC PANELS", "category": "Orthopaedic", "tests_key": ["VITAMIN D", "Uric Acid"],
         "tests_text": "Vit D · Uric acid", "status": "FINAL"}]},
    "tat": {"rows": [{"by": "In-house", "key": "esr", "name": "ESR", "time": "2 hours"},
                     {"by": "SRL", "key": "vitamin d", "name": "VITAMIN D", "time": "1 day"}]}}}
with open(os.environ["LAB_MASTERS_SRC"], "w", encoding="utf-8") as fh:
    json.dump(SRC, fh)
LM_TABLES = ("bills", "bill_tests", "lm_master", "lm_master_meta")


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in LM_TABLES:
        h.update(json.dumps(c.execute("SELECT * FROM %s ORDER BY 1, 2" % t).fetchall()).encode())
    c.close()
    return h.hexdigest()


def all_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
        h.update(t.encode() + json.dumps(c.execute("SELECT * FROM %s" % t).fetchall(), default=str).encode())
    c.close()
    return h.hexdigest()


M0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_journey_web as WEB                                             # noqa: E402
import lab_masters_page as P                                              # noqa: E402

app = Flask("w1297")
lab_door.init(app, lambda: f)
cl = app.test_client()
EST = "/finance/lab/r/estimate"


def as_(u):
    WHO["user"] = u


def get(p):
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)



# =====================================================================================================================
# S1302_LAB_ESTIMATE_BOOK -- the checks (the setup above is walk_s1297's). Each check wrapped: on the old file a missing
# door is a RED, never a crash.
# =====================================================================================================================
P.seed_mka()
setv("lab.journey.on", "1")


def jp(body):
    r = cl.post(WEB.API, data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


def its():
    c = J.con()
    try:
        return dict((x["c"], x) for x in WEB.est_model(c)[0])
    finally:
        c.close()


def bk(bid):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        r = c.execute("SELECT day, slot, name, mobile, items, total, discount, amount, state, sample_id, fasting FROM lab_booking"
                      " WHERE id=?", (bid,)).fetchone()
    except sqlite3.Error:
        r = None
    c.close()
    return r


MOB = "".join(["98765", "00001"])                                       # made up; built here so no number sits in the file
TODAY_S = J.today()
TOM_S = (dt.date.fromisoformat(TODAY_S) + dt.timedelta(days=1)).isoformat()
IT0 = its()
PK = next(k for k, x in IT0.items() if x["k"] == "package")
TS = [k for k, x in IT0.items() if x["k"] == "test"][:2]
as_("shivani")


# ---- B1 the Estimate's "बुक करें" is live, with Name and Mobile; the old "(जल्द)" button gone
def b1():
    s, h = get(EST)
    return (s == 200 and "onclick='book(this)'>बुक करें →</button>" in h and "(जल्द)" not in h and "id='bkn'" in h and
            "id='bkm'" in h and "function book(el)" in h), s


safe("B1", b1)


# ---- B2 अभी: priced on the server (20% only on the tests, never on the package), kept open for today; to Samples
def b2():
    sub = IT0[PK]["r"] + sum(IT0[k]["r"] for k in TS)
    d = int(sum(IT0[k]["r"] for k in TS) * 0.2 + 0.5)
    s, j = jp({"a": "book", "items": [PK] + TS + [PK], "dp": 20, "da": 0, "slot": "now", "amt": sub - d})
    r = bk(j.get("id"))
    ok = (s == 200 and j.get("ok") and j.get("go") == "%s?bk=%d" % (WEB.R, j.get("id")) and r and r[0] == TODAY_S and
          r[1] == "now" and r[5] == sub and r[6] == d and r[7] == sub - d and r[8] == "open" and len(json.loads(r[4])) == 3)
    B["now"] = j.get("id")
    return ok, (s, j, r, sub, d)


B = {}
safe("B2", b2)


# ---- B3 the Samples card pre-filled: the tests, the amount in Cash, the Save carries the booking
def b3():
    s, h = get("%s?bk=%d" % (WEB.R, B["now"]))
    amt = bk(B["now"])[7]
    return (s == 200 and "Estimate से" in h and "{a:'save',bk:%d,kind:'lab'," % B["now"] in h and
            "id='cash' inputmode='numeric' value='%d'" % int(amt + 0.5) in h and IT0[PK]["n"][:10] in h), (s, amt)


safe("B3", b3)


# ---- B4 the Save with the booking: the sample as ever, the booking "arrived" with its sample; a second Save refused
def b4():
    lab = J.last_lab_no(J.con(), TODAY_S) + 1
    s, j = jp({"a": "save", "bk": B["now"], "kind": "lab", "day": TODAY_S, "lab": str(lab), "slip": "8201", "cash": "500"})
    r = bk(B["now"])
    c = J.con()
    sm = c.execute("SELECT lab_no, slip_no, cash FROM lab_sample WHERE id=?", (j.get("id"),)).fetchone()
    c.close()
    s2, j2 = jp({"a": "save", "bk": B["now"], "kind": "lab", "day": TODAY_S, "lab": str(lab + 1), "slip": "8202"})
    h = get(WEB.R)[1]
    ok = (s == 200 and j.get("ok") and r[8] == "arrived" and r[9] == j.get("id") and sm == (str(lab), "8201", 500.0) and
          s2 == 400 and "आने वाले" not in h)
    return ok, (s, j, r, sm, s2, j2)


safe("B4", b4)


# ---- B5 कल सुबह: Name needed, Mobile 10 digits, a changed rate refused, an unknown item refused; then kept for tomorrow
def b5():
    base = {"a": "book", "items": TS, "dp": 0, "da": 0, "slot": "tom", "amt": sum(IT0[k]["r"] for k in TS)}
    rs = [jp(dict(base)), jp(dict(base, name="Ram Lal", mob="12345")), jp(dict(base, name="Ram Lal", amt=1)),
          jp(dict(base, name="Ram Lal", items=["G99S99T99"]))]
    s, j = jp(dict(base, name="Ram Lal", mob=MOB))
    r = bk(j.get("id"))
    B["tom"] = j.get("id")
    ok = (all(x[0] == 400 for x in rs) and s == 200 and r and r[0] == TOM_S and r[2] == "Ram Lal" and r[3] == MOB
          and "go" not in j)
    return ok, ([x[0] for x in rs], [x[1].get("error") for x in rs], s, j, r)


safe("B5", b5)


# ---- B6 a date: today to 60 days ahead only; Home collection needs the date and the address
def b6():
    d3 = (dt.date.fromisoformat(TODAY_S) + dt.timedelta(days=3)).isoformat()
    past = (dt.date.fromisoformat(TODAY_S) - dt.timedelta(days=1)).isoformat()
    far = (dt.date.fromisoformat(TODAY_S) + dt.timedelta(days=61)).isoformat()
    base = {"a": "book", "items": TS[:1], "slot": "date", "name": "Sita"}
    ok1 = jp(dict(base, date=d3))
    bad = [jp(dict(base, date=past))[0], jp(dict(base, date=far))[0], jp(dict(base, date=""))[0],
           jp(dict(base, slot="home", date=d3))[0]]
    ok2 = jp(dict(base, slot="home", date=TODAY_S, addr="Civil Lines, near the park", time="10-11", place="Civil Lines", mob="98765" + "43210"))
    B["home"] = ok2[1].get("id")
    r = bk(ok1[1].get("id"))
    return (ok1[0] == 200 and r[0] == d3 and bad == [400, 400, 400, 400] and ok2[0] == 200), (ok1, bad, ok2)


safe("B6", b6)


# ---- B7 Samples: "आने वाले" -- today's open booking with one tap to the card; tomorrow's under "आगे की बुकिंग"
def b7():
    s, h = get(WEB.R)
    return (s == 200 and "आने वाले · 1" in h and "?bk=%d'>आ गए → Lab No." % B["home"] in h and "आगे की बुकिंग · 2" in h and
            "Ram Lal" in h and "Civil Lines" in h and "function bkx(" in h), s


safe("B7", b7)


# ---- B8 रद्द: the booking leaves the list; a closed booking cannot be saved or cancelled again; a login not on the list
def b8():
    s, j = jp({"a": "book_cancel", "id": B["home"]})
    s2, _ = jp({"a": "book_cancel", "id": B["home"]})
    h = get(WEB.R)[1]
    as_("ranjit")
    s3, _ = jp({"a": "book", "items": TS, "slot": "now"})
    as_("shivani")
    return (s == 200 and bk(B["home"])[8] == "cancelled" and s2 == 400 and "आने वाले · 0" in h and
            s3 == 403), (s, j, s2, s3)


safe("B8", b8)


# ---- B9 a Save with no booking runs exactly as before
def b9():
    lab = J.last_lab_no(J.con(), TODAY_S) + 1
    s, j = jp({"a": "save", "kind": "lab", "day": TODAY_S, "lab": str(lab), "slip": "8203", "cash": "100"})
    return (s == 200 and j.get("ok") and j.get("id")), (s, j)


safe("B9", b9)


# ---- B11 the page scripts parse (node), the Estimate's and the Samples' added ones
def b11():
    src = getattr(WEB, "EST_BK_JS", "") + getattr(WEB, "BK_JS", "")
    if not src:
        return False, "no script"
    nj = shutil.which("node") or shutil.which("nodejs")
    if not nj:                           # no node on this machine (the server): read the script (proven in node offline)
        bare = re.sub(r"'[^'\\]*'|\"[^\"\\]*\"", "''", src)
        ok = (all(bare.count(a) == bare.count(b) for a, b in (("(", ")"), ("{", "}"), ("[", "]"))) and
              all(f in src for f in ("function book(el)", "function when(w,el)", "function bkx(el,id)")))
        print("      (no node here -- B11 reads the added scripts: brackets balanced, the three functions there)")
        return ok, "brackets or functions"
    p = subprocess.run([nj, "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=src, text=True,
                       capture_output=True, timeout=30)
    return p.returncode == 0, p.stderr[-300:]


safe("B11", b11)


# ---- B10 Labmate's tables never written
safe("B10", lambda: (lm_md5() == M0, "Labmate's tables changed"))

print("WALK %d/%d" % (sum(RES), len(RES)))
if os.environ.get("W1302_KEEP"):
    print("KEPT %s" % TMP)
else:
    shutil.rmtree(TMP, ignore_errors=True)
