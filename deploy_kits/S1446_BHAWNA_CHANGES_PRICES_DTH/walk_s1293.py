#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1293.py (S1299 copy, P5 one clause retired by design) -- S1293_LAB_RATES_FINALISE (kit 5, NK Pathology, session 694). Walks the kit's lab_masters_page.py on
a MADE-UP lab.db (Labmate's masters in the live lm_master shape, bills, bill_tests) and a made-up masters_sources.json
(the live shape: card . website . package_master . tat) through the real Flask mount (lab_door.init on a Flask app, as
finance_app does). No server file, no real data; Labmate's tables are proven unchanged.
  python3 walk_s1293.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last.
control_s1293.py runs this walk on copies of the kit with one rule broken in each; every one must go red."""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1293_")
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


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
TODAY = dt.datetime.now(IST).date()


def day(n):
    return (TODAY - dt.timedelta(days=n)).isoformat() + " 00:00:00"


f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa

# ------------------------------------------------------------------ made-up Labmate masters (the live lm_master shape)
T = [  # Group, subgroup, Tgrpcod, Desc, Charge, booked_code
    ("G01", "S01", "T02", "HAEMOGLOBIN", "100", "1"), ("G01", "S01", "T03", "TOTAL LEUCOCYTIC COUNT", "120", "2"),
    ("G01", "S01", "T05", "ESR (WINTROBE)", "100", "5"), ("G03", "S01", "T07", "SERUM CREATININE", "200", "32"),
    ("G06", "S01", "T35", "VITAMIN D", "1400", ""), ("G01", "S05", "T01", "Neutrophil", "0", ""),
    ("G05", "S01", "T09", "OLD UNUSED TEST", "300", "99"), ("G08", "S01", "T21", "WIDAL TEST", "200", "22"),
    ("G08", "S01", "T83", "WIDAL TEST", "200", ""), ("G01", "S01", "T29", "GENERAL BLOOD PICTURE", "450", "202"),
    ("G11", "S01", "T01", "GENERAL BLOOD PICTURE", "450", ""), ("G04", "S01", "T01", "FASTING BLOOD SUGAR", "100", ""), ("G03", "S01", "T09", "SERUM URIC ACID", "250", "52"),
    ("G00", "S01", "T09", "COMPLETE HAEMOGRAM", "550", ""), ("G00", "S06", "T02", "A 1", "1640", ""),
    ("G00", "S06", "T10", "LIVER FUNCTION TEST", "800", ""), ("G00", "S02", "T10", "LIVER FUNCTION TEST", "1310", ""),
    ("G00", "S02", "T14", "LIVER FUNCTION TESTS - LFT", "750", "")]
L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, cancelled INTEGER, PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
""")
i = 0
for g, s, t, d, ch, bk in T:
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": ch, "Reptday": "0", "booked_code": bk,
         "TestNotInUse": "False"})))
    i += 1
for sub, ms in (("G00S01T09", ["G01S01T02", "G01S01T03", "G01S05"]), ("G00S06T02", ["G01S01T02", "G01S01T05"]),
                ("G00S06T10", ["G01S01T02"]), ("G00S02T10", ["G01S01T02"]), ("G00S02T14", ["G01S01T02"])):
    r = {"sub_code": sub}
    r.update(("Test%d" % (k + 1), x) for k, x in enumerate(ms))
    L.execute("INSERT INTO lm_master VALUES ('profile', ?, ?)", (i, json.dumps(r)))
    i += 1
L.execute("INSERT INTO lm_master VALUES ('subgroup', ?, ?)", (i, json.dumps({"Group": "G01", "Tgrpcod": "S05", "Desc": "DLC",
                                                                            "Charge": "0"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", "2026-12-13 19:05:00"), ("copy", "labpc_made_up.zip")])
BILLED = {  # code -> (bills in the last year, bills 400-700 days ago)
    "G01S01T02": (30, 2), "G01S01T03": (25, 0), "G01S01T05": (12, 0), "G03S01T07": (9, 0), "G06S01T35": (7, 1),
    "G01S05T01": (20, 0), "G08S01T21": (14, 0), "G08S01T83": (3, 0), "G01S01T29": (5, 0), "G04S01T01": (2, 0), "G03S01T09": (4, 0),
    "G00S01T09": (40, 0), "G00S06T02": (1, 0), "G00S06T10": (6, 0), "G00S02T10": (0, 1), "G11S01T01": (0, 1)}
n = 0
for code, (a, b) in BILLED.items():
    for k in range(a + b):
        n += 1
        ref = "r%d" % n
        L.execute("INSERT INTO bills VALUES ('labpc', ?, ?, ?, 'MADE UP', 0)", (ref, day(5 + k % 200 if k < a else 420 + k), str(n)))
        L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, code))
L.execute("INSERT INTO bills VALUES ('labpc', 'rold', ?, '9999', 'MADE UP', 0)", (day(800),))
L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', 'rold', 'G05S01T09')")
L.execute("INSERT INTO bills VALUES ('labpc', 'rcan', ?, '9998', 'MADE UP', 1)", (day(10),))
L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', 'rcan', 'G05S01T09')")    # cancelled: not use
L.commit()
L.close()
SRC = {"built_at": "made up", "sources": {
    "card": {"rows": [
        {"key": "hb", "name": "Hb", "labmate_code": "1", "rate": 100.0, "rate_text": "100"},
        {"key": "tlc", "name": "TLC", "labmate_code": "2", "rate": 100.0, "rate_text": "100"},
        {"key": "esr", "name": "ESR", "labmate_code": "5", "rate": 100.0, "rate_text": "100"},
        {"key": "creatinine", "name": "Creatinine", "labmate_code": "32", "rate": 200.0, "rate_text": "200"},
        {"key": "vitamin d", "name": "VITAMIN D", "labmate_code": "", "rate": 1400.0, "rate_text": "1400"},
        {"key": "widal test", "name": "Widal Test", "labmate_code": "22", "rate": 200.0, "rate_text": "200"},
        {"key": "gbp", "name": "GBP", "labmate_code": "202", "rate": 450.0, "rate_text": "450"},
        {"key": "complete hemogram", "name": "Complete Hemogram", "labmate_code": "", "rate": 500.0, "rate_text": "500"},
        {"key": "uric acid", "name": "Uric Acid", "labmate_code": "52", "rate": 200.0, "rate_text": "200"},
        {"key": "old unused test", "name": "Old Unused Test", "labmate_code": "99", "rate": 300.0, "rate_text": "300"},
        {"key": "bt ct", "name": "BT/CT", "labmate_code": "", "rate": None, "rate_text": "100/100"}]},
    "website": {"rows": [
        {"code": "NK014", "name": "Hb", "key": "hb", "price": 100.0, "mrp": 100.0, "type": "", "pkg": None, "includes": [], "includes_key": []},
        {"code": "NK015", "name": "TLC", "key": "tlc", "price": 100.0, "mrp": 100.0, "type": "", "pkg": None, "includes": [], "includes_key": []},
        {"code": "NK017", "name": "ESR", "key": "esr", "price": 100.0, "mrp": 100.0, "type": "", "pkg": None, "includes": [], "includes_key": []},
        {"code": "NK069", "name": "Creatinine", "key": "creatinine", "price": 250.0, "mrp": 250.0, "type": "", "pkg": None, "includes": [], "includes_key": []},
        {"code": "NK094", "name": "VITAMIN D", "key": "vitamin d", "price": 1100.0, "mrp": 1100.0, "type": "", "pkg": None, "includes": [], "includes_key": []},
        {"code": "NK063", "name": "Fasting Blood Sugar", "key": "fasting blood sugar", "price": 1.0, "mrp": 1.0, "type": "", "pkg": None, "includes": [], "includes_key": []},
        {"code": "NK090", "name": "Complete Blood Count (CBC)", "key": "complete blood count cbc", "price": 550.0, "mrp": 550.0, "type": "", "pkg": None, "includes": [], "includes_key": []},
        {"code": "NKP4", "name": "Screen 4", "key": "screen 4", "price": 2500.0, "mrp": 7800.0, "type": "package", "pkg": "Screen 4",
         "includes": ["Complete Blood Count (CBC)", "VITAMIN D"], "includes_key": ["Complete Blood Count (CBC)", "VITAMIN D"]}]},
    "package_master": {"rows": [{"pkg": "Screen 4", "name": "Screen 4 — Complete Full Body", "offer": 2950.0, "mrp": 7800.0,
                                 "tests_key": ["Complete Blood Count (CBC)", "VITAMIN D"], "tests_text": "CBC, Vit D", "status": "FINAL"}]},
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


M0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_masters_page as P                                              # noqa: E402

app = Flask("w1293")
lab_door.init(app, lambda: f)
cl = app.test_client()


def as_(u):
    WHO["user"] = u


def get(p):
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(j, raw=False):
    r = cl.post("/finance/lab/masters/api", data=json.dumps(j) if not raw else j,
                content_type="application/json" if not raw else "text/plain")
    return r.status_code, (r.get_json(silent=True) or {})


def m5():
    c = P.con_ro()
    try:
        return P.model5(c)
    finally:
        c.close()


# ---- P1 mounted; owner and Dr Bhawna only
as_("manoj")
p1 = get("/finance/lab/masters")
as_("bhawna")
p1b = get("/finance/lab/masters")
as_("shivani")
p1c = get("/finance/lab/masters")
x1 = post({"a": "rate", "key": "tlc", "src": "card"})
as_("manoj")
x2 = post({"a": "rate"}, raw=True)
check("P1", getattr(lab_door, "S1201_FAILED", "x") is None and p1[0] == 200 and "Rates — finalise" in p1[1] and p1b[0] == 200
      and p1c[0] == 403 and x1[0] == 403 and x2[0] == 415, (getattr(lab_door, "S1201_FAILED", "x"), p1[0], p1b[0], p1c[0], x1, x2))

# ---- P2 only the tests in use: the unused test and the sub-line are never rows; the unused counted
m = m5()
codes = [r["code5"] for r in m["rows"]]
check("P2", "G05S01T09" not in codes and "G01S05T01" not in codes and "G01S01T03" in codes and m["tiles"]["unused"] == 1 and
      "OLD UNUSED TEST" not in p1[1] and "1 unused folded away" in p1[1] and "G11S01T01" in codes, (codes, m["tiles"]))

# ---- P3 bills in the last year beside each row; sorted busiest first
bills = dict((r["code5"], r["bills"]) for r in m["rows"] + m["profs"])
check("P3", bills.get("G01S01T02") == 30 and bills.get("G01S01T03") == 25 and bills.get("G00S01T09") == 40 and
      bills.get("G11S01T01") == 0 and codes[0] == "G01S01T02", (bills, codes[:3]))

# ---- P4 the rows' states: all agree, differs, the website's typo; the profiles met to the card and the website
st = dict((r["code5"], r["state"]) for r in m["rows"] + m["profs"])
cbc = m["by_key"].get("lm:G00S01T09") or {}
check("P4", st.get("G01S01T02") == "same" and st.get("G01S01T03") == "waiting" and st.get("G04S01T01") == "waiting" and
      cbc.get("card") == 500 and cbc.get("web") == 550 and cbc.get("lm") == 550 and "G00S06T02" in st and
      "G00S02T14" not in st, (st, cbc))

# ---- P5 the tabs: Left to decide holds only waiting rows; Agree rows read 'nothing to do' under All
lt = get("/finance/lab/masters?tab=rates&show=left")
al = get("/finance/lab/masters?tab=rates&show=all")
check("P5", lt[0] == 200 and "TOTAL LEUCOCYTIC COUNT" in lt[1] and   # S1299 copy: the ">HAEMOGLOBIN<" clause retired --
      # a one-source profile (G00S06T10, Labmate only, its member HAEMOGLOBIN drawn under it) is LEFT to verify by design
      "Agree — nothing to do" in al[1]
      and ">30<" in al[1] and "Left to decide · %d" % m["tiles"]["left"] in lt[1] and lt[1].count("<tr class=''>") == m["tiles"]["left"]
      and "Left to decide · %d" % m["tiles"]["left"] in lt[1], (lt[0], m["tiles"]))

# ---- P6 a Pick: the card on TLC -> decided; Goes to: card list + website? no (web 100 = card) + Labmate (120)
y = post({"a": "rate", "key": "tlc", "src": "card"})
m = m5()
r = m["by_key"]["tlc"]
check("P6", y[1].get("ok") and r["state"] == "agreed" and r["rate"] == 100 and r["goes"] == ["card list", "Labmate (engineer's list)"]
      and any("G01S01T03" in e and "₹120 → ₹100" in e for e in m["eng"]), (y, r.get("goes"), m["eng"]))

# ---- P7 a typed rate; the refusals (zero, too big, the website's typo, an unknown row)
y1 = post({"a": "rate", "key": "fasting blood sugar", "value": "120"})
y2 = post({"a": "rate", "key": "fasting blood sugar", "value": "0"})
y3 = post({"a": "rate", "key": "fasting blood sugar", "value": "300000"})
y4 = post({"a": "rate", "key": "fasting blood sugar", "src": "web"})
y5 = post({"a": "rate", "key": "nope", "value": "100"})
m = m5()
fb = m["by_key"]["fasting blood sugar"]
check("P7", y1[1].get("ok") and not y2[1].get("ok") and not y3[1].get("ok") and not y4[1].get("ok") and not y5[1].get("ok")
      and fb["rate"] == 120 and "website" in fb["goes"], (y1, y2, y3, y4, y5, fb.get("goes")))

# ---- P8 a profile picked (CBC, the website 550)
y = post({"a": "rate", "key": "lm:G00S01T09", "src": "web"})
m = m5()
check("P8", y[1].get("ok") and m["by_key"]["lm:G00S01T09"]["rate"] == 550 and
      any(e["code"] == "G00S01T09" and e["rate"] == 550 for e in m["est"]), (y, m["by_key"]["lm:G00S01T09"]))

# ---- P9 bulk rule 1: Card = Labmate on the rows where they are equal; a stale count refused; one batch undone
b1 = sorted(r["key"] for r in m["b1"])
z0 = post({"a": "bulk", "rule": "b1", "n": len(b1) + 1})
z1 = post({"a": "bulk", "rule": "b1", "n": len(b1)})
m = m5()
after = [m["by_key"][k]["state"] for k in b1]
pg = get("/finance/lab/masters?tab=rates")
note = m["batches"][0]["note"] if m["batches"] else ""
z2 = post({"a": "bulk_undo", "note": note})
m = m5()
back = [m["by_key"][k]["state"] for k in b1]
check("P9", b1 == ["creatinine", "vitamin d"] and not z0[1].get("ok") and z1[1].get("ok") and
      set(after) == {"agreed"} and "Undo this" in pg[1] and z2[1].get("ok") and "agreed" not in back and not m["batches"],
      (b1, z0, z1, after, z2, back))

# ---- P10 bulk rule 2: the card on every row left (only rows with a card figure)
b2 = sorted(r["key"] for r in m["b2"])
z3 = post({"a": "bulk", "rule": "b2", "n": len(b2)})
m = m5()
check("P10", z3[1].get("ok") and "fasting blood sugar" not in b2 and all(m["by_key"][k]["rate"] == m["by_key"][k]["card"] for k in b2)
      and not m["b2"], (b2, z3))
post({"a": "bulk_undo", "note": m["batches"][0]["note"]})

# ---- P11 duplicates: the families found, busiest first; Keep one; the engineer's list says merge; a stranger refused
m = m5()
fams = dict((d["key"], [x["code"] for x in d["members"]]) for d in m["dups"])
d1 = post({"a": "dup", "key": "LFT", "code": "G00S06T10"})
d2 = post({"a": "dup", "key": "LFT", "code": "G01S01T02"})
d3 = post({"a": "dup", "key": "XYZ", "code": "G00S06T10"})
m = m5()
dp = get("/finance/lab/masters?tab=rates&show=dups")
check("P11", fams.get("LFT") == ["G00S06T10", "G00S02T10", "G00S02T14"] and fams.get("WIDAL", [None])[0] == "G08S01T21" and
      "GBP" in fams and "KFT" not in fams and d1[1].get("ok") and not d2[1].get("ok") and not d3[1].get("ok") and
      any("LFT: keep G00S06T10; merge G00S02T10, G00S02T14" in e for e in m["eng"]) and "merge into G00S06T10" in dp[1],
      (fams, d1, d2, d3))

# ---- P12 the MKA sets: A 1 shows Labmate's members (not chosen); a save with tests + rate; refusals
pk = get("/finance/lab/masters?tab=packages")
k1 = post({"a": "mka", "key": "A 1", "tests": ["HAEMOGLOBIN", "ESR (WINTROBE)"], "rate": "1700"})
k2 = post({"a": "mka", "key": "A 1", "tests": [], "rate": "1700"})
k3 = post({"a": "mka", "key": "RAM", "tests": ["X"], "rate": "0"})
k4 = post({"a": "mka", "key": "NOPE", "tests": ["X"], "rate": "10"})
m = m5()
a1 = [e for e in m["est"] if e["code"] == "MKA:A 1"]
check("P12", pk[0] == 200 and "Labmate carries it as G00S06T02" in pk[1] and "value='HAEMOGLOBIN'>" in pk[1] and
      k1[1].get("ok") and not k2[1].get("ok") and not k3[1].get("ok") and not k4[1].get("ok") and a1 and a1[0]["rate"] == 1700
      and a1[0]["tests"] == ["HAEMOGLOBIN", "ESR (WINTROBE)"], (pk[0], k1, k2, k3, k4, a1))

# ---- P13 the outputs: Estimate table = decided + every-source-agrees + MKA + packages; nothing undecided in it
est = dict((e["code"], e) for e in m["est"])
op = get("/finance/lab/masters?tab=outputs")
pe = get("/finance/lab/masters?print=estimate")
pv = get("/finance/lab/masters?print=vendor")
pn = get("/finance/lab/masters?print=engineer")
check("P13", est.get("G01S01T02", {}).get("how") == "all sources agree" and est.get("G01S01T03", {}).get("rate") == 100 and
      "G06S01T35" not in est and est.get("PKG:Screen 4", {}).get("rate") == 2950 and op[0] == 200 and
      "Estimate rate table" in op[1] and pe[0] == 200 and "rate table" in pe[1] and "₹550" in pe[1] and
      "Fasting Blood Sugar: the website shows ₹1, the rate is ₹120" in pv[1] and "G05S01T09" in pn[1] and
      "in use" in pn[1], (sorted(est), op[0], pe[0]))

# ---- P14 the old actions still go through the old door: a report time, a package, the vendor sent, an undo of a Keep
t1 = post({"a": "tat", "key": "esr", "src": "list"})
t2 = post({"a": "pkg", "key": "Screen 4", "tests": ["VITAMIN D"], "offer": "2950", "mrp": "7800"})
t3 = post({"a": "sent"})
c = P.con_ro()
kid = c.execute("SELECT id FROM lab_answer WHERE kind='m_dup' AND status IS NULL").fetchone()[0]
c.close()
t4 = post({"a": "undo", "id": kid})
m = m5()
check("P14", t1[1].get("ok") and t2[1].get("ok") and t3[1].get("ok") and t4[1].get("ok") and
      [d["state"] for d in m["dups"] if d["key"] == "LFT"] == ["waiting"], (t1, t2, t3, t4))

# ---- P15 estimate_rates() for kit 6 opens lab.db itself; the decided rows in it
er = P.estimate_rates()
check("P15", isinstance(er, list) and any(e["code"] == "G00S01T09" and e["rate"] == 550 for e in er) and
      any(e["kind"] == "mka" for e in er), len(er))

# ---- P16 Labmate's tables untouched; only lab_answer written, every row with who and when
c = sqlite3.connect(os.environ["LAB_DB"])
kinds = set(r[0] for r in c.execute("SELECT DISTINCT kind FROM lab_answer"))
nowho = c.execute("SELECT COUNT(*) FROM lab_answer WHERE who IS NULL OR who='' OR at IS NULL").fetchone()[0]
c.close()
check("P16", lm_md5() == M0 and kinds <= {"m_rate", "m_tat", "m_pkg", "m_vendor", "m_dup", "m_mka"} and nowho == 0, (kinds, nowho))

print("WALK %d/%d" % (sum(RES), len(RES)))
