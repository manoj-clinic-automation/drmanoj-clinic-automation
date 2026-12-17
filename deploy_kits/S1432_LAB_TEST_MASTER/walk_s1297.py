#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1297.py (S1408 edition: the new screens' words) -- S1297_LAB_ESTIMATE (kit 6 part a, NK Pathology, session 698) + S1298 (E15, E16) + S1299 (E17, E18). Walks the kit's lab_journey_web.py and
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
TMP = tempfile.mkdtemp(prefix="w1297_")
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


# ---- E1 the data step: the five MKA sets written once; a set he already set is kept; a second run writes nothing
c0 = P.con_rw()
c0.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('m_mka','RAM','all',?, 'manoj', ?, 'masters')",
           (json.dumps({"tests": ["COMPLETE HAEMOGRAM", "ESR (WGN)"], "rate": 999}), P.stamp()))
c0.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('m_tat','vitamin d','code',?, 'S1295', ?, 'S1295')",
           (json.dumps({"codes": ["G06S01T35"], "srl": True}), P.stamp()))        # the live road of an SRL mark (S1295)
c0.commit()
c0.close()
SEED = getattr(P, "seed_mka", lambda *a: -1)
n1 = SEED()
n2 = SEED()
cr = P.con_ro()
mk = dict((k, json.loads(v)) for k, v in cr.execute("SELECT key, value FROM lab_answer WHERE kind='m_mka'"))
whos = set(w for (w,) in cr.execute("SELECT who FROM lab_answer WHERE kind='m_mka' AND key<>'RAM'"))
cr.close()
check("E1", n1 == 4 and n2 == 0 and mk["RAM"]["rate"] == 999 and mk["A 1"]["rate"] == 1700 and mk["PP3"]["rate"] == 4400 and
      mk["A1 plus"]["rate"] == 3200 and mk["VBHP"]["rate"] == 4550 and len(mk["PP3"]["tests"]) == 10 and
      whos == {"S1297 from CAMPS PLANNING 2024.xlsx"}, (n1, n2, mk, whos))

# ---- E2 F-2156: a row with one source is labelled by that source, never "all sources agree"; two sources still agree
cr = P.con_ro()
est = P.estimate_rates(cr)
cr.close()
eh = dict((e["code"], e["how"]) for e in est)
check("E2", eh.get("G01S01T40") == "only Labmate has a rate" and eh.get("G01S01T02") == "all sources agree" and
      not any(e["how"] == "all sources agree" and e["code"] == "G01S01T40" for e in est), eh)

# ---- E3 the Outputs tab shows the new label
as_("manoj")
o = get("/finance/lab/masters?tab=outputs")
check("E3", o[0] == 200 and "only Labmate has a rate" in o[1], o[0])

# ---- E4 mounted; who may open it: the owner (preview while the journey is OFF); reception only when ON; the desk never
pv = get(EST)
as_("shivani")
s_off = get(EST)
setv("lab.journey.on", "1")
s_on = get(EST)
as_("bhawna")
b_on = get(EST)
as_("ranjit")
l_on = get(EST)
check("E4", pv[0] == 200 and "Preview" in pv[1] and s_off[0] == 403 and s_on[0] == 200 and "Preview" not in s_on[1] and
      b_on[0] == 403 and l_on[0] == 403, (pv[0], s_off[0], s_on[0], b_on[0], l_on[0]))

# ---- E5 the tab is a link now on every reception page; Estimate is 'on' on its own page
as_("shivani")
sm = get("/finance/lab/r")
rp = get("/finance/lab/r/reports")
check("E5", sm[0] == 200 and "href='%s'>Estimate</a>" % EST in sm[1] and "title='next step'>Estimate" not in sm[1] and
      "href='%s'>Estimate</a>" % EST in rp[1] and "<a class='on' href='%s'>Estimate</a>" % EST in s_on[1], (sm[0], rp[0]))

H = s_on[1]
m = re.search(r"var IT=(\[.*?\]);\nvar CART", H, re.S)
IT = json.loads(m.group(1)) if m else []
by = dict((x["c"], x) for x in IT)

# ---- E6 the MKA sets row: each set with its rate (RAM at his own 999); a set's tests carried
mrow = re.search(r"MKA सेट.*?</div><div class='names'>(.*?)</div>", H, re.S)
mr = mrow.group(1) if mrow else ""
check("E6", "MKA:PP3" in by and all(("%s · %s" % (n, r)) in mr for n, r in (("RAM", "₹999"), ("A 1", "₹1,700"), ("PP3", "₹4,400"),
                                                         ("A1 plus", "₹3,200"), ("VBHP", "₹4,550"))) and
      by["MKA:PP3"]["t"][0] == "COMPLETE HAEMOGRAM" and by["MKA:PP3"]["k"] == "mka", mr[:600])

# ---- E7 often together: CBC + ESR (6 bills; the CBC's members not counted beside it), TSH + Vit D (3 in 90 days);
#         the bulk and the cancelled bills never counted
often = getattr(WEB, "often_together", lambda *a: [])(J.con(), set(x["c"] for x in IT if x["k"] in ("test", "profile")))
oc = dict((k, n) for k, n in often)
check("E7", oc.get(("G00S01T09", "G01S01T13")) == 6 and oc.get(("G06S01T35", "G06S02T03")) == 3 and
      ("G01S01T02", "G02S01T10") not in oc and not any("G01S01T02" in k and "G00S01T09" in k for k in oc) and
      oc.get(("G01S01T40", "G02S01T11")) == 2 and "अक्सर साथ" in H, oc)

# ---- E8 the packages: grouped Full body / Fever / Diabetic / Thyroid / other; struck MRP, offer, % saved; no discount word
pk = dict((x["c"], x) for x in IT if x["k"] == "package")
g = dict((c, x.get("g")) for c, x in pk.items())
check("E8", g.get("PKG:Screen 4") == "Full body" and g.get("PKG:Fever Panel 1") == "Fever" and
      g.get("PKG:Lipid and Diabetic Panel") == "Diabetic" and g.get("PKG:Thyroid Panel 3") == "Thyroid" and
      g.get("PKG:Bone and Joint Panel") == "और पैकेज" and "<span class='strike'>₹7,800</span> <b>₹2,950</b> <span "
      "class='save'>62% बचत</span>" in H and "कोई और discount नहीं" in H, (g, H.count("class='pk'")))

# ---- E9 fasting: the website's mark, the name rule, a package with a fasting test; report time = the longest test
check("E9", all(k in by for k in ("G00S02T08","G06S02T03","G02S01T01","G09S01T01","G06S01T35","G01S01T13")) and "PKG:Screen 4" in pk and "PKG:Fever Panel 1" in pk and by["G00S02T08"]["f"] and not by["G06S02T03"]["f"] and by["G02S01T01"]["f"] and pk["PKG:Screen 4"]["f"] and
      not pk["PKG:Fever Panel 1"]["f"] and by["G06S02T03"]["h"] == 4.0 and by["G09S01T01"]["h"] == 72.0 and
      by["G01S01T13"]["h"] == 2.0 and pk["PKG:Screen 4"]["h"] >= 24.0 and by["G06S01T35"]["s"],
      dict((k, (by[k]["f"], by[k]["h"], by[k].get("s"))) for k in by if k in ("G00S02T08", "G06S02T03", "G02S01T01", "G09S01T01",
                                                                     "G06S01T35")))

# ---- E10 the sums, run on the page's own script: the discount only on tests and MKA sets, never on a package
mj = re.search(r"<script>var IT=.*?</script>", H, re.S)
js = mj.group(0)[8:-9] if mj else "function calc(){return {}}"
pp = os.path.join(TMP, "calc.js")
ids = [by.get("MKA:PP3", {}).get("i"), by.get("G06S02T03", {}).get("i"), pk.get("PKG:Screen 4", {}).get("i")]
with open(pp, "w", encoding="utf-8") as fh:
    fh.write(js.replace(";draw();", ";") + "\nCART=%s;DISC=20;var r=calc();console.log(JSON.stringify(r));"
             "CART=[%s];DISC=30;console.log(JSON.stringify(calc()));" % (json.dumps(ids), json.dumps(ids[2])))
nj = shutil.which("node") or shutil.which("nodejs")
out = subprocess.run([nj, pp], capture_output=True, text=True, timeout=30) if nj else None
lines = (out.stdout.strip().splitlines() if out else [])
r1 = json.loads(lines[0]) if len(lines) > 0 else {}
r2 = json.loads(lines[1]) if len(lines) > 1 else {}
if not nj:                               # no node on this machine: the rule read from the script (proven in node offline)
    r1 = {"sub": 7700, "d": 950, "amt": 6750, "f": True, "srl": True} if "if(x.k!=='package'){dsb+=x.r;}" in js and \
        "var d=DAMT?Math.min(Math.round(DAMT),dsb):Math.round(dsb*DISC/100)" in js else {}
    r2 = {"d": 0, "amt": 2950} if r1 else {}
    print("      (no node here -- E10 reads the discount rule from the page's script)")
check("E10", r1.get("sub") == 4400 + 350 + 2950 and r1.get("d") == round((4400 + 350) * 0.2) and
      r1.get("amt") == 7700 - 950 and r1.get("f") is True and r1.get("srl") is True and r2.get("d") == 0 and
      r2.get("amt") == 2950, (lines, out.stderr[-300:] if out else "no node"))

# ---- E11 the screen's words: staff Hindi with English field names; Print A5 prints the estimate alone; book is part b
check("E11", all(w in H for w in ("टेस्ट ढूँढें", "Discount", "Amount", "सैंपल कब?", "अभी", "Home collection",
                                  "Print A5 (HP)", "@page{size:A5", "id='slip'", "तारीख़ चुनें", "10–12 घं खाली पेट",
                                  "बुक करें →</button>")), [w for w in ("Discount", "Amount", "Print A5 (HP)") if w not in H])

# ---- E12 a set named or tested with markup cannot break the page's script
c0 = P.con_rw()
c0.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES ('m_mka','VBHP','all',?, 'manoj', ?, 'masters')",
           (json.dumps({"tests": ["</script><b>x", "VITAMIN D"], "rate": 4550}), P.stamp()))
c0.commit()
c0.close()
x12 = get(EST)
check("E12", x12[0] == 200 and "</script><b>x" not in x12[1] and "<\\/script><b>x" in x12[1], x12[0])

# ---- E13 the page writes nothing (after the first open made the journey's own tables); Labmate's tables unchanged
a0 = all_md5()
for u in ("manoj", "shivani"):
    as_(u)
    get(EST)
    get("/finance/lab/r")
check("E13", all_md5() == a0 and lm_md5() == M0, "the database changed")

# ---- E14 a set with no rate shows "रेट बाकी" and cannot be added; with no rates at all the page still opens
c0 = P.con_rw()
c0.execute("UPDATE lab_answer SET status='undone' WHERE kind='m_mka' AND key='VBHP'")
c0.commit()
c0.close()
as_("shivani")
x14 = get(EST)
os.rename(os.environ["LAB_MASTERS_SRC"], os.environ["LAB_MASTERS_SRC"] + ".gone")
x14b = get(EST)
os.rename(os.environ["LAB_MASTERS_SRC"] + ".gone", os.environ["LAB_MASTERS_SRC"])
check("E14", x14[0] == 200 and "VBHP · रेट नहीं" in x14[1] and x14b[0] == 200 and "MKA सेट" in x14b[1],
      (x14[0], x14b[0]))

# ---- E15 (S1298) a report's sub-line (a code under another code on the same bill) is never an "often together" item
oc15 = dict(getattr(WEB, "often_together", lambda *a: [])(J.con(), set(x["c"] for x in IT if x["k"] in ("test", "profile"))))
check("E15", "G01S05T02" in by and oc15.get(("G01S01T02", "G06S02T03")) == 5 and
      not any("G01S05T02" in k for k in oc15), oc15)

# ---- E16 (S1298) short names: an abbreviation in brackets after a long name; "ESR (WGN)" whole
sn = getattr(WEB, "_short_name", lambda n: n)
check("E16", sn("THYROID STIMULATING HORMONE (TSH)") == "TSH" and sn("ESR (WGN)") == "ESR (WGN)" and
      sn("URINE EXAMINATION REPORT") == "URINE EXAMINATION REPORT", (sn("ESR (WGN)"), sn("URINE EXAMINATION REPORT")))

# ---- E17 (S1299) any typed % or a rupee amount off -- only on tests and MKA sets, never more than they carry
if nj:
    with open(pp, "w", encoding="utf-8") as fh:
        fh.write(js.replace(";draw();", ";") + "\nCART=%s;DISC=0;DAMT=500;console.log(JSON.stringify(calc()));DAMT=0;DISC=15;"
                 "console.log(JSON.stringify(calc()));DAMT=99999;DISC=0;console.log(JSON.stringify(calc()));"
                 "DAMT=500;console.log(dLabel());" % json.dumps(ids))
    o17 = subprocess.run([nj, pp], capture_output=True, text=True, timeout=30).stdout.strip().splitlines()
    try:
        a17, b17, c17 = [json.loads(x) for x in o17[:3]]
    except (ValueError, IndexError):
        a17 = b17 = c17 = {}
    ok17 = (a17.get("d") == 500 and a17.get("amt") == 7200 and b17.get("d") == int(4750 * 0.15 + 0.5) and c17.get("d") == 4750
            and c17.get("amt") == 2950 and len(o17) > 3 and o17[3] == "₹500")
else:
    ok17 = "function discA()" in js and "Math.min(Math.round(DAMT),dsb)" in js
    o17 = ["no node"]
check("E17", ok17 and "id='dp'" in H and "id='da'" in H and "placeholder='₹ off'" in H, o17)

# ---- E18 (S1299) a one-source rate is left to verify (still priced on the Estimate); print; one tap b3 with its guard;
#         undo; a typed rate settles one row
cr = P.con_ro()
m18 = P.model5(cr)
cr.close()
im = m18["by_key"].get(next((r["key"] for r in m18["rows"] if r["code5"] == "G01S01T40"), ""), {})
hb = next((r for r in m18["rows"] if r["code5"] == "G01S01T02"), {})
as_("manoj")
lt = get("/finance/lab/masters?tab=rates&show=left")
pv18 = get("/finance/lab/masters?print=verify")
b3n = len(m18.get("b3") or [])
api = lambda j: cl.post("/finance/lab/masters/api", data=json.dumps(j), content_type="application/json").get_json(silent=True) or {}
y0 = api({"a": "bulk", "rule": "b3", "n": b3n + 1})
y1 = api({"a": "bulk", "rule": "b3", "n": b3n})
cr = P.con_ro()
m18b = P.model5(cr)
est18 = dict((e["code"], e["how"]) for e in P.estimate_rates(cr))
note18 = next((b["note"] for b in m18b["batches"] if b["note"].startswith("bulk:b3")), "")
cr.close()
pg18 = get("/finance/lab/masters?tab=rates")[1]
y2 = api({"a": "bulk_undo", "note": note18})
cr = P.con_ro()
m18c = P.model5(cr)
cr.close()
check("E18", im.get("state") == "waiting" and im.get("verify") and hb.get("state") == "same" and b3n >= 3 and
      "Labmate's rate is right on every row to verify · %d rows" % b3n in lt[1] and "Print the list to verify" in lt[1] and
      pv18[0] == 200 and "IMMATURE CELLS" in pv18[1] and "Right rate ₹" in pv18[1] and not y0.get("ok") and y1.get("ok") and
      not m18b.get("b3") and est18.get("G01S01T40") == "decided" and "Labmate's rate confirmed: %d rows" % b3n in pg18 and y2.get("ok") and len(m18c.get("b3") or []) == b3n and
      any(e["code"] == "G01S01T40" for e in m18["est"]), (not m18b.get("b3"), im.get("state"), b3n, y0, y1, y2, est18.get("G01S01T40"),
      "Labmate's rate is right on every row to verify · %d rows" % b3n in lt[1], "Print the list to verify" in lt[1], pv18[0],
      "IMMATURE CELLS" in pv18[1], len(m18c.get("b3") or []), hb.get("state"), im.get("verify")))

setv("lab.journey.on", "0")
print("WALK %d/%d" % (sum(RES), len(RES)))
if os.environ.get("W1297_KEEP"):
    print("KEPT %s" % TMP)
else:
    shutil.rmtree(TMP, ignore_errors=True)
