#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1301.py -- S1301_LAB_MKA_FROM_LABMATE on S1300_LAB_PACKAGES_SCREEN (NK Pathology, session 699): the setup of walk_s1297.py (S1297_LAB_ESTIMATE (kit 6 part a, NK Pathology, session 698) + S1298 (E15, E16) + S1299 (E17, E18). Walks the kit's lab_journey_web.py and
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
TMP = tempfile.mkdtemp(prefix="w1301_")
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
    ("G00", "S02", "T08", "LIPID PROFILE", "800", "", "0"), ("G00", "S06", "T05", "RAM", "1250", "", "0"),
    ("G00", "S06", "T07", "MKA BONE PROFILE", "2100", "", "0"), ("G00", "S06", "T08", "MKA EMPTY", "0", "", "0"),
    ("G00", "S06", "T01", "A-1 +", "2870", "", "0"), ("G00", "S06", "T03", "A", "940", "", "0"),
    ("G00", "S06", "T10", "LIVER FUNCTION TEST", "800", "", "0")]  # S1300 + S1301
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
                ("G00S06T02", ["G01S01T02", "G01S01T13", "G02S01T11"]), ("G00S02T08", ["G02S01T01"]),
                ("G00S06T05", ["G00S01T09", "G01S01T13"]), ("G00S06T07", ["G06S01T35", "G02S01T11"]),
                ("G00S06T01", ["G01S01T02", "G02S01T11"]), ("G00S06T03", ["G02S01T11", "G01S01T13"]),
                ("G00S06T10", ["G02S01T10"])):  # S1300 + S1301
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
         "pkg": "Screen 4", "includes": ["Complete Blood Count (CBC)", "Lipid Profile"], "includes_key": [], "fasting": "Yes"},
        {"code": "NKD1", "name": "Diabetic Care Panel 1", "key": "diabetic care panel 1", "price": 600.0, "mrp": 1200.0,  # S1300
         "type": "PACKAGE", "pkg": "Diabetic Care Panel 1", "includes": ["Fasting Blood Sugar", "HbA1C"],
         "includes_key": ["Fasting Blood Sugar", "HbA1C"], "fasting": "Yes"}]},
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
# S1300_LAB_PACKAGES_SCREEN -- the checks (the setup above is walk_s1297's, with Labmate's MKA PROFILES (G00S06) and a
# website-only package added). Each check is wrapped: on the old file a missing door is a RED, never a crash.
# =====================================================================================================================
setv("lab.journey.on", "1")
P.seed_mka()
apiw = lambda j: cl.post("/finance/lab/masters/api", data=json.dumps(j), content_type="application/json")


def api(j):
    r = apiw(j)
    return r.status_code, (r.get_json(silent=True) or {})


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


def m5():
    c = P.con_ro()
    try:
        return P.model5(c)
    finally:
        c.close()


def est():
    c = P.con_ro()
    try:
        return dict((e["code"], e) for e in P.estimate_rates(c))
    finally:
        c.close()


def items():
    c = J.con()
    try:
        return dict((x["c"], x) for x in WEB.est_model(c)[0])
    finally:
        c.close()


def pk(key):
    return next((d for d in m5()["m"]["pkgs"] if d["key"] == key), None)


def ans_row(kind, key):
    c = P.con_ro()
    try:
        r = c.execute("SELECT value, who, note FROM lab_answer WHERE kind=? AND key=? AND status IS NULL ORDER BY id DESC LIMIT 1",
                      (kind, key)).fetchone()
    finally:
        c.close()
    return (json.loads(r[0]), r[1], r[2]) if r and r[0] else None


OTHERS = lambda: [t for t in ("bills", "bill_tests", "lm_master", "lm_master_meta")]
as_("manoj")
PT = "/finance/lab/masters?tab=packages"


# ---- P1 every package of the master and the website is on the screen, each with its group; a website-only panel is
#         grouped by its name; the counts
def p1():
    s, h = get(PT)
    m = m5()
    keys = set(d["key"] for d in m["m"]["pkgs"])
    sec = dict((d["key"], d["section"]) for d in m["m"]["pkgs"])
    t = m["pk_tiles"]
    ok = (s == 200 and keys == {"Screen 4", "Fever Panel 1", "Thyroid Panel 3", "Lipid and Diabetic Panel",
                                "Bone and Joint Panel", "Diabetic Care Panel 1"} and sec["Diabetic Care Panel 1"] ==
          "DIABETIC CARE PANELS" and sec["Screen 4"] == "MAIN WELLNESS" and t["pk"] == 6 and t["pk_left"] == 6 and
          "Packages to verify" in h and "+ Add a package" in h and "+ Add a set" in h and h.count("Group: <b>") == 6)
    return ok, (s, keys, sec, t)


safe("P1", p1)


# ---- P2 the taps on the screen: Screen 4 (master and website differ) two taps; a master-only package one ✓ Correct;
#         the five camp-sheet sets wait for a ✓; Labmate's MKA profiles beside the sets
def p2():
    s, h = get(PT)
    ok = (s == 200 and "✓ Master right" in h and "✓ Website right" in h and h.count("✓ Correct</button>") >= 5 and
          h.count("from the 2024 camp sheet — verify") == 5 and "= A 1" in h and "= RAM" in h and
          "= MKA BONE PROFILE" in h and "no charge in Labmate" in h and "Labmate&#39;s MKA PROFILES" not in h and
          "Labmate's MKA PROFILES (G00S06…)" in h and "MKA BONE PROFILE" in h)
    return ok, (s, h.count("✓ Correct</button>"), h.count("from the 2024 camp sheet — verify"), "= RAM" in h, "= A 1" in h)


safe("P2", p2)


# ---- P3 ✓ Correct on a master-only package writes the values in force (tests . offer . MRP . group), kept as his
def p3():
    s, j = api({"a": "pkg_ok", "key": "Fever Panel 1", "src": "now"})
    r = ans_row("m_pkg", "Fever Panel 1")
    d = pk("Fever Panel 1")
    h = get(PT)[1]
    ok = (s == 200 and j.get("ok") and r and r[0]["offer"] == 350 and r[0]["mrp"] == 700 and r[0]["group"] == "FEVER PANELS"
          and r[0]["tests"] == ["Complete Blood Count (CBC)", "Widal"] and r[1] == "manoj" and str(r[2]).startswith("confirmed")
          and d["state"] == "agreed" and m5()["pk_tiles"]["pk_left"] == 5 and "✓ verified · manoj" in h)
    return ok, (s, j, r)


safe("P3", p3)


# ---- P4 "✓ Website right" on Screen 4 takes the website's tests and price
def p4():
    s, j = api({"a": "pkg_ok", "key": "Screen 4", "src": "web"})
    r = ans_row("m_pkg", "Screen 4")
    e = est().get("PKG:Screen 4") or {}
    ok = (s == 200 and r and r[0]["offer"] == 2950 and r[0]["mrp"] is None and
          r[0]["tests"] == ["Complete Blood Count (CBC)", "Lipid Profile"] and e.get("rate") == 2950 and
          e.get("tests") == ["Complete Blood Count (CBC)", "Lipid Profile"] and e.get("section") == "MAIN WELLNESS")
    return ok, (s, j, r, e)


safe("P4", p4)


# ---- P5 a website-only package joins the Estimate once verified, in its group (Diabetic)
def p5():
    before = "PKG:Diabetic Care Panel 1" in est()
    s, j = api({"a": "pkg_ok", "key": "Diabetic Care Panel 1", "src": "now"})
    e = est().get("PKG:Diabetic Care Panel 1") or {}
    it = items().get("PKG:Diabetic Care Panel 1") or {}
    ok = (not before and s == 200 and e.get("rate") == 600 and e.get("mrp") == 1200 and
          e.get("section") == "DIABETIC CARE PANELS" and it.get("g") == "Diabetic")
    return ok, (before, s, j, e, it)


safe("P5", p5)


# ---- P6 Add a package: in model()['pkgs'], the Estimate in its group, the website vendor's list, the Estimate screen
def p6():
    s, j = api({"a": "pkg_add", "name": "Joint Care Plus", "group": "DEMOGRAPHIC PANELS",
                "tests": ["VITAMIN D", "SERUM URIC ACID", "VITAMIN D"], "offer": "1500", "mrp": "3000"})
    d = pk("Joint Care Plus")
    e = est().get("PKG:Joint Care Plus") or {}
    it = items().get("PKG:Joint Care Plus") or {}
    ven = m5()["vendor"]
    as_("shivani")
    eh = get(EST)
    as_("manoj")
    ok = (s == 200 and d and d.get("added") and d["agreed_v"]["tests"] == ["VITAMIN D", "SERUM URIC ACID"] and
          e.get("rate") == 1500 and e.get("mrp") == 1600 and e.get("section") == "DEMOGRAPHIC PANELS" and
          it.get("g") == WEB.OTHER_GROUP and it.get("t") == ["VITAMIN D", "SERUM URIC ACID"] and
          any(x.startswith("New package for the website: Joint Care Plus (Age and gender panels)") for x in ven) and
          eh[0] == 200 and "Joint Care Plus" in eh[1] and "Joint Care Plus" in get(PT)[1])
    return ok, (s, j, d and d.get("agreed_v"), e, it, eh[0])


safe("P6", p6)


# ---- P7 refusals: a name already there (package or set, any case), no group, no test, MRP below the offer, a login not
#         on the list; nothing written by any of them
def p7():
    c = P.con_ro()
    n0 = c.execute("SELECT COUNT(*) FROM lab_answer").fetchone()[0]
    c.close()
    good = {"a": "pkg_add", "name": "New One", "group": "FEVER PANELS", "tests": ["ESR"], "offer": 300, "mrp": 600}
    rs = [api(dict(good, name="screen  4")), api(dict(good, name="ram")), api(dict(good, group="")),
          api(dict(good, tests=[])), api(dict(good, mrp=100)), api(dict(good, name="Fever Panel 1 — Basic"))]
    as_("ranjit")
    r403 = api(good)
    as_("manoj")
    c = P.con_ro()
    n1 = c.execute("SELECT COUNT(*) FROM lab_answer").fetchone()[0]
    c.close()
    ok = all(s == 400 for s, _j in rs) and r403[0] == 403 and n0 == n1
    return ok, ([s for s, _j in rs], [j.get("error") for _s, j in rs], r403[0], n0, n1)


safe("P7", p7)


# ---- P8 Change on an added package (its group too) keeps it an added package; the Estimate follows the new group
def p8():
    s, j = api({"a": "pkg", "key": "Joint Care Plus", "tests": ["VITAMIN D", "T.S.H."], "offer": "1600", "mrp": "",
                "group": "THYROID PANELS"})
    r = ans_row("m_pkg", "Joint Care Plus")
    it = items().get("PKG:Joint Care Plus") or {}
    ok = (s == 200 and r and r[0].get("added") is True and r[0]["group"] == "THYROID PANELS" and r[0]["mrp"] == 1750 and
          r[0]["offer"] == 1600 and it.get("g") == "Thyroid" and it.get("r") == 1600)
    return ok, (s, j, r, it)


safe("P8", p8)


# ---- P9 ✓ Correct on a camp-sheet set: same tests and rate, now his; the chip turns
def p9():
    b = ans_row("m_mka", "PP3")
    s, j = api({"a": "mka_ok", "key": "PP3"})
    r = ans_row("m_mka", "PP3")
    m = m5()
    d = next(x for x in m["mka"] if x["key"] == "PP3")
    ok = (s == 200 and r and r[0]["tests"] == b[0]["tests"] and r[0]["rate"] == 4400 and r[1] == "manoj" and
          d["verified"] and not d["seed"] and m["pk_tiles"]["mka_left"] == 6)  # S1301: + A, MKA BONE PROFILE from Labmate
    return ok, (s, j, r and r[1])


safe("P9", p9)


# ---- P10 Add a set: read from the answers -- the MKA row of the Estimate, the save door (Change) and estimate_rates
def p10():
    s, j = api({"a": "mka_add", "name": "Knee Care", "tests": ["VITAMIN D", "SERUM URIC ACID"], "rate": "1800"})
    e1 = est().get("MKA:Knee Care") or {}
    as_("shivani")
    eh = get(EST)[1]
    as_("manoj")
    s2, j2 = api({"a": "mka", "key": "Knee Care", "tests": ["VITAMIN D"], "rate": "1900"})
    e2 = est().get("MKA:Knee Care") or {}
    s3, _j3 = api({"a": "mka", "key": "ZZZ", "tests": ["VITAMIN D"], "rate": "100"})
    ok = (s == 200 and "Knee Care" in P.MKA_SETS and e1.get("rate") == 1800 and e1.get("kind") == "mka" and
          "Knee Care · ₹1,800" in eh and s2 == 200 and e2.get("rate") == 1900 and e2.get("tests") == ["VITAMIN D"] and
          s3 == 400)
    return ok, (s, j, e1, s2, j2, e2, s3, "Knee Care · ₹1,800" in eh)


safe("P10", p10)


# ---- P11 a Labmate MKA profile added as a set (its members, Labmate's charge); then beside it; twice refused; a
#          profile with no charge refused
def p11():
    s, j = api({"a": "mka_lm", "code": "G00S06T07"})
    r = ans_row("m_mka", "MKA BONE PROFILE")
    m = m5()
    row = next(x for x in m["lm_mka"] if x["code"] == "G00S06T07")
    s2, _ = api({"a": "mka_lm", "code": "G00S06T07"})
    s3, _ = api({"a": "mka_lm", "code": "G00S06T08"})
    ok = (s == 400 and r is None and row["set"] == "MKA BONE PROFILE" and s2 == 400 and s3 == 400 and
          "MKA:MKA BONE PROFILE" in est())  # S1301: a Labmate profile is a set already
    return ok, (s, j, r, row, s2, s3)


safe("P11", p11)


# ---- P12 Undo of an added package's answer takes it off the screen and the Estimate
def p12():
    c = P.con_ro()
    rid = c.execute("SELECT MAX(id) FROM lab_answer WHERE kind='m_pkg' AND key='Joint Care Plus' AND status IS NULL").fetchone()[0]
    c.close()
    s, j = api({"a": "undo", "id": rid})
    d = pk("Joint Care Plus")
    still = "PKG:Joint Care Plus" in est()
    return (s == 200 and d is not None and d["agreed_v"]["group"] == "DEMOGRAPHIC PANELS"), (s, j, d and d["agreed_v"])


safe("P12", p12)


def p12b():
    c = P.con_ro()
    rid = c.execute("SELECT MAX(id) FROM lab_answer WHERE kind='m_pkg' AND key='Joint Care Plus' AND status IS NULL").fetchone()[0]
    c.close()
    s, j = api({"a": "undo", "id": rid})
    return (s == 200 and pk("Joint Care Plus") is None and "PKG:Joint Care Plus" not in est()), (s, j)


safe("P12b", p12b)


# ---- P13 every tab still opens; the Packages tab with markup in a name cannot break the page
def p13():
    api({"a": "mka_add", "name": "X</script><b>y", "tests": ["ESR"], "rate": 10})
    codes = [get("/finance/lab/masters?tab=%s" % t)[0] for t in ("rates", "packages", "times", "outputs")]
    h = get(PT)[1]
    return (codes == [200] * 4 and "X</script><b>y" not in h and "X&lt;/script&gt;" in h), codes


safe("P13", p13)


# ---- P14 Labmate's tables never written; only lab_answer rows changed
def p14():
    return lm_md5() == M0, "Labmate's tables changed"


safe("P14", p14)


# =====================================================================================================================
# S1301_LAB_MKA_FROM_LABMATE -- the Q checks
# =====================================================================================================================
def mk(key):
    return next((d for d in m5()["mka"] if d["key"] == key), None)


# ---- Q1 Labmate's A-1 + stands beside his A1 plus
def q1():
    d = mk("A1 plus")
    h = get(PT)[1]
    return (d is not None and (d.get("lm") or {}).get("code") == "G00S06T01" and "= A1 plus" in h), (d and d.get("lm"))


safe("Q1", q1)


# ---- Q2 the other Labmate MKA profiles with a charge are sets "from Labmate — verify", priced at Labmate's charge on
#         the Estimate meanwhile; the MKA row of reception's Estimate carries them
def q2():
    e = est()
    a, b = mk("A"), mk("MKA BONE PROFILE")
    h = get(PT)[1]
    as_("shivani")
    eh = get(EST)[1]
    as_("manoj")
    ok = (a and a.get("from_lm") == "G00S06T03" and b and b.get("from_lm") == "G00S06T07" and
          (e.get("MKA:A") or {}).get("rate") == 940 and (e.get("MKA:A") or {}).get("how") == "only Labmate has a rate" and
          (e.get("MKA:A") or {}).get("tests") == ["SERUM URIC ACID", "ESR (WINTROBE)"] and "A · ₹940" in eh and
          h.count("from Labmate — verify") == 2)
    return ok, (a, e.get("MKA:A"), h.count("from Labmate — verify"), "A · ₹940" in eh)


safe("Q2", q2)


# ---- Q3 not a set: the duplicate LFT (a test on the Rates tab), a profile with no charge
def q3():
    keys = set(d["key"] for d in m5()["mka"])
    return ("LIVER FUNCTION TEST" not in keys and "MKA EMPTY" not in keys and "MKA:LIVER FUNCTION TEST" not in est()), keys


safe("Q3", q3)


# ---- Q4 ✓ Correct on a set from Labmate makes it his: its members and Labmate's charge, kept with who and the code
def q4():
    s, j = api({"a": "mka_ok", "key": "A"})
    r = ans_row("m_mka", "A")
    d = mk("A")
    e = est().get("MKA:A") or {}
    h = get(PT)[1]
    ok = (s == 200 and r and r[0] == {"tests": ["SERUM URIC ACID", "ESR (WINTROBE)"], "rate": 940, "from": "G00S06T03"} and
          r[1] == "manoj" and d and d["verified"] and not d.get("from_lm") and e.get("how") == "decided" and
          h.count("from Labmate — verify") == 1)
    return ok, (s, j, r, d and d.get("verified"), e.get("how"))


safe("Q4", q4)


# ---- Q5 Change on a set from Labmate (the existing editor) -- his rate, and the engineer's list carries Labmate's change
def q5():
    s, j = api({"a": "mka", "key": "MKA BONE PROFILE", "tests": ["VITAMIN D", "SERUM URIC ACID"], "rate": "2500"})
    e = est().get("MKA:MKA BONE PROFILE") or {}
    eng = m5()["eng"]
    ok = (s == 200 and e.get("rate") == 2500 and
          "G00S06T07 MKA BONE PROFILE (MKA set MKA BONE PROFILE): Labmate ₹2,100 → ₹2,500" in eng)
    return ok, (s, j, e, [x for x in eng if "MKA set" in x])


safe("Q5", q5)


# ---- Q6 his word 01:49: A1 plus at ₹3,200 -- verified; Labmate's A-1 + at ₹2,870 goes on the engineer's list (Outputs)
def q6():
    d = mk("A1 plus")
    s, j = api({"a": "mka", "key": "A1 plus", "tests": d["v"]["tests"], "rate": "3200"})
    d2 = mk("A1 plus")
    o = get("/finance/lab/masters?tab=outputs")[1]
    line = "G00S06T01 A-1 + (MKA set A1 plus): Labmate ₹2,870 → ₹3,200"
    return (s == 200 and d2["verified"] and line in m5()["eng"] and line in o), (s, j, d2 and d2.get("verified"))


safe("Q6", q6)


# ---- Q7 Labmate's tables never written
safe("Q7", lambda: (lm_md5() == M0, "Labmate's tables changed"))

print("WALK %d/%d" % (sum(RES), len(RES)))
if os.environ.get("W1301_KEEP"):
    print("KEPT %s" % TMP)
else:
    shutil.rmtree(TMP, ignore_errors=True)
