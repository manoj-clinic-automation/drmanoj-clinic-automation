#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1201.py -- S1201_LAB_MASTERS. Walks the kit's files on a MADE-UP lab.db and finance db through the real Flask
mount (lab_door.init on a Flask app, as finance_app does). No server file, no real data.

  python3 walk_s1201.py <the kit's to/ folder> [mutant]

Prints one line per check (GREEN / RED) and last 'WALK n/m'. The control (control_s1201.py) runs this same walk on
copies of the kit with one rule broken in each; every one must end with fewer greens than checks."""
import importlib
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import zipfile

TO = os.path.abspath(sys.argv[1])
TMP = tempfile.mkdtemp(prefix="w1201_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TO, "masters_sources.json")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s%s" % ("GREEN" if ok else "RED  ", name, why if not ok else "", ""))


# ------------------------------------------------------------------ made-up finance db + the current user
FDB = os.path.join(TMP, "finance.db")
f = sqlite3.connect(FDB, check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.execute("INSERT INTO setting VALUES ('darpan.owners','manoj',NULL)")
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa

# ------------------------------------------------------------------ made-up Labmate copies + the loader
import lab_masters as LM                                                  # noqa: E402

INC = os.path.join(TMP, "incoming")
os.makedirs(INC)
for n in ("labpc_20261207_0910.zip", "labpc_20261208_1810.zip", "labpc_20261208_0910.zip"):
    with zipfile.ZipFile(os.path.join(INC, n), "w") as z:
        z.writestr("lab.mdb", n.encode())
        z.writestr("Captdata.mdb", b"x")
LM.INCOMING = INC
LM.WORK = os.path.join(TMP, "_work")
TEST_ROWS = {"group": ["G02", "G27", "G02", "G08", "G01", "G00", "G02", "G09"],
             "subgroup": ["S01", "S01", "S01", "S01", "S03", "S02", "S01", "S01"],
             "Tgrpcod": ["T08", "T01", "T02", "T05", "T10", "T08", "T40", "T01"],
             "Desc": ["CALCIUM", "SEMEN PHYSICAL", "BLOOD SUGAR FASTING", "<script>x</script>", "DIRECT COOMBS TEST",
                      "LIPID PROFILE", "DORMANT TEST", "OLD CULTURE"],
             "Charge": ["320", "0", "100", "10", "600", "400", "90", "300"], "Reptday": ["1", "1", "0", "2", "1", "1", "1", "3"],
             "booked_code": ["50", "", "27", "", "15", "90", "", ""], "TestNotInUse": ["False"] * 7 + ["True"],
             "Sex": ["", "M", "", "", "", "", "", ""]}
CALLS = []


def fake_reader(path, want):
    CALLS.append((open(path, "rb").read().decode(errors="replace"), tuple(want)))
    names = ["TEST", "PanelRates", "patient", "resultvalue1", "TestRegister", "BigRate", "subgroup", "Group", "profile"]
    out = {"__schema__": {t: (-2, []) for t in names}}
    if "TEST" in want:
        out["TEST"] = {k: list(v) for k, v in TEST_ROWS.items()}
    if "subgroup" in want:
        out["subgroup"] = {"group": ["G01"], "Tgrpcod": ["S06"], "Desc": ["CROSS MATCHING REPORT"], "Charge": ["200"],
                           "Reptday": ["0"], "booked_code": [""], "SubGrpNotInUse": ["False"]}
    if "Group" in want:
        out["Group"] = {"gcode": ["G27"], "desc": ["SEMEN ANALYSIS REPORT"], "charge": ["500"], "reportday": ["0"],
                        "booked_code": ["G27"], "GroupNotInUse": ["False"]}
    if "profile" in want:
        out["profile"] = {"sub_code": ["G00S02T08"], "Test1": ["G02S01T02"], "Test2": ["G02S01T08"], "printed_as": ["P"]}
    if "PanelRates" in want:
        out["PanelRates"] = {"Panel": ["DTH", "NKP"], "TS_CODE": ["50", "50"], "Rate": ["300", "320"]}
    if "TestRegister" in want:
        out["TestRegister"] = {"Code": ["1"], "Mobile": ["9"], "x": ["1"]}
    if "BigRate" in want:
        out["BigRate"] = {"a": [str(i) for i in range(20001)]}
    return out


r = LM.load(db=os.environ["LAB_DB"], reader=fake_reader)
check("L1", r["ok"] and r["copy"] == "labpc_20261208_1810.zip" and CALLS and CALLS[0][0] == "labpc_20261208_1810.zip",
      "newest copy not taken: %s" % r)
check("L2", set(r["tables"]) == {"TEST", "PanelRates", "subgroup", "Group", "profile"}, "tables read: %s" % sorted(r["tables"]))
check("L3", "TestRegister" in r["refused"] and "BigRate" in r["refused"] and "patient" not in [w for c in CALLS for w in c[1]],
      "refused %s; asked %s" % (r["refused"], CALLS[-1][1]))
c = sqlite3.connect(os.environ["LAB_DB"])
n = c.execute("SELECT COUNT(*) FROM lm_master WHERE tbl='TEST'").fetchone()[0]
check("L4", n == 8 and c.execute("SELECT v FROM lm_master_meta WHERE k='copy'").fetchone()[0] == "labpc_20261208_1810.zip",
      "TEST rows %d" % n)
c.execute("CREATE TABLE IF NOT EXISTS lab_answer (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, key TEXT NOT NULL,"
          " field TEXT NOT NULL, value TEXT, old TEXT, who TEXT, at TEXT, via TEXT, status TEXT, note TEXT)")
c.execute("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, cancelled INTEGER)")
c.execute("CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT)")
c.execute("INSERT INTO bills VALUES ('labpc','1','2026-11-01',0), ('labpc','2','2023-01-01',0)")
c.executemany("INSERT INTO bill_tests VALUES (?,?,?)", [("labpc", "1", "G02S01T08"), ("labpc", "1", "G01S03T10"),
                                                        ("labpc", "1", "G08S01T05"), ("labpc", "2", "G02S01T40"),
                                                        ("labpc", "1", "G02S01T02")])
c.execute("INSERT INTO lab_answer (kind,key,field,value,who,at,via,status) VALUES ('bill','labpc|1','receipt','77','ranjeet',"
          "'2026-12-08 10:00:00','staff',NULL)")
c.commit()
c.close()

# ------------------------------------------------------------------ the real mount
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

P = sys.modules.get("lab_masters_page")
if P is None:
    check("W0", False, "the masters page did not mount on lab_door")
    print("WALK %d/%d" % (sum(RES), len(RES) + 22))
    sys.exit(0)
app = Flask("w1201")
lab_door.init(app, lambda: f)
cl = app.test_client()


def as_(u):
    WHO["user"] = u


def get(path="/finance/lab/masters", u="manoj"):
    as_(u)
    return cl.get(path)


def post(body, u="manoj"):
    as_(u)
    return cl.post("/finance/lab/masters/api", json=body)


g = get()
html = g.get_data(as_text=True)
check("W1", g.status_code == 200 and "Lab masters" in html, "owner %s" % g.status_code)
check("W2", "₹320" in html and "Labmate read" in html, "Labmate's Calcium ₹320 not drawn")
check("W3", get(u="bhawna").status_code == 200, "Dr Bhawna refused")
check("W4", get(u="ranjeet").status_code == 403 and get(u="").status_code == 403, "staff / anonymous let in")
check("W5", "<script>x</script>" not in html, "raw markup from Labmate drawn")
check("W6", "Fasting Blood Sugar shows ₹1" in html and "Code NK053 is used by" in html and "Code NK0115" in html,
      "vendor list misses the ₹1 typo or a shared code")
r1 = post({"a": "rate", "key": "calcium", "value": "350"})
g = get(path="/finance/lab/masters?show=agreed")
html = g.get_data(as_text=True)
check("W7", r1.status_code == 200 and r1.get_json()["ok"] and "<b>₹350</b>" in html and "Calcium — Labmate ₹320 → ₹350" in html,
      "typed rate %s / not drawn / not on the Labmate list" % r1.get_data(as_text=True)[:80])
r2 = post({"a": "rate", "key": "semen examination", "src": "card"})
c = sqlite3.connect(os.environ["LAB_DB"])
v = c.execute("SELECT value, note FROM lab_answer WHERE kind='m_rate' AND key='semen examination'").fetchone()
check("W8", r2.get_json()["ok"] and v == ("500", "from card"), "card pick stored %s" % (v,))
r3 = post({"a": "rate", "key": "fasting blood sugar", "src": "web"})
check("W9", r3.status_code == 400, "the website's ₹1 accepted (%s)" % r3.status_code)
check("W10", post({"a": "rate", "key": "calcium", "value": "0"}).status_code == 400 and
      post({"a": "rate", "key": "calcium", "value": "abc"}).status_code == 400 and
      post({"a": "rate", "key": "no such", "value": "5"}).status_code == 400, "a bad rate accepted")
rid = c.execute("SELECT id FROM lab_answer WHERE kind='m_rate' AND key='calcium' ORDER BY id DESC").fetchone()[0]
c.close()
post({"a": "undo", "id": rid})
html = get(path="/finance/lab/masters?show=agreed").get_data(as_text=True)
check("W11", "<b>₹350</b>" not in html and "Calcium — Labmate" not in html, "undo did not take the rate back")
c = sqlite3.connect(os.environ["LAB_DB"])
bid = c.execute("SELECT id FROM lab_answer WHERE kind='bill'").fetchone()[0]
c.close()
check("W12", post({"a": "undo", "id": bid}).status_code == 400, "undo reached a staff answer")
r4 = post({"a": "pkg", "key": "Screen 3", "tests": ["Complete Blood Count (CBC)", "TSH", "Uric Acid"], "offer": "2450",
           "mrp": "5950"})
html = get().get_data(as_text=True)
check("W13", r4.get_json()["ok"] and "Screen 3 — tests: Complete Blood Count (CBC), TSH, Uric Acid; MRP ₹5,950" in html,
      "package save / vendor line: %s" % r4.get_data(as_text=True)[:80])
check("W14", post({"a": "pkg", "key": "Screen 3", "tests": ["TSH"], "offer": "900", "mrp": "500"}).status_code == 400 and
      post({"a": "pkg", "key": "Screen 3", "tests": [], "offer": "900"}).status_code == 400, "a bad package accepted")
r5 = post({"a": "tat", "key": "vit d", "value": "<b>4 h</b>"})
html = get(path="/finance/lab/masters?show=all").get_data(as_text=True)
check("W15", r5.get_json()["ok"] and "&lt;b&gt;4 h&lt;/b&gt;" in html and "<b>4 h</b>" not in html, "typed time not escaped")
r6 = post({"a": "sent"})
check("W16", r6.get_json()["ok"] and "Last sent" in get().get_data(as_text=True), "sent not shown")
as_("manoj")
check("W17", cl.post("/finance/lab/masters/api", data="a=rate").status_code == 415 and
      post({"a": "rate", "key": "calcium", "value": "350"}, u="ranjeet").status_code == 403, "non-JSON / staff write let in")
c = sqlite3.connect(os.environ["LAB_DB"])
kinds = set(r[0] for r in c.execute("SELECT DISTINCT kind FROM lab_answer"))
staff = c.execute("SELECT value, status FROM lab_answer WHERE kind='bill'").fetchone()
c.close()
check("W18", kinds <= {"bill", "m_rate", "m_tat", "m_pkg", "m_vendor"} and staff == ("77", None), "kinds %s staff %s" % (kinds, staff))
# the Labmate list empties when Labmate carries the agreed rate
post({"a": "rate", "key": "calcium", "value": "350"})
TEST_ROWS["Charge"][0] = "350"
LM.load(db=os.environ["LAB_DB"], reader=fake_reader)
html = get(path="/finance/lab/masters?show=agreed").get_data(as_text=True)
check("W19", "Calcium — Labmate" not in html and "<b>₹350</b>" in html, "a matched rate still on the Labmate list")
m = P.model(P.con_ro())
pk = {d["key"]: d for d in m["pkgs"]}
check("W20", len(m["pkgs"]) == 40 and pk["Screen 3"]["only_web"] == ["T3T4TSH"] and "Uric Acid" in pk["Screen 3"]["only_master"]
      and "on the website only" in pk["Fever Panel 3"]["why"], "packages %d; Screen 3 %s" % (
          len(m["pkgs"]), (pk.get("Screen 3") or {}).get("only_master")))
t = {x["key"]: x for x in m["tests"]}
check("W23", t["calcium"].get("lm_code") == "G02S01T08" and t["fasting blood sugar"].get("lm_code") == "G02S01T02" and
      t["semen examination"].get("lm_code") is None and "lm:G27" not in t, "card meets Labmate by the booking code: %s" % {
          k: t[k].get("lm_code") for k in ("calcium", "fasting blood sugar", "semen examination")})
check("W24", "lm:G08S01T05" in t and "lm:G02S01T40" not in t and "lm:G09S01T01" not in t,
      "Labmate-only rows: billed in 24 months kept, dormant / not-in-use left out: %s" % sorted(k for k in t if k.startswith("lm:")))
lp = pk.get("Lipid Profile", {}).get("lm") or {}
check("W25", lp.get("code") == "G00S02T08" and lp.get("members") == ["BLOOD SUGAR FASTING", "CALCIUM"],
      "Lipid Profile not met to Labmate's package: %s" % lp)
# no Labmate read at all: the page still draws
c = sqlite3.connect(os.environ["LAB_DB"])
c.execute("DROP TABLE lm_master")
c.execute("DROP TABLE lm_master_meta")
c.commit()
c.close()
g = get()
check("W21", g.status_code == 200 and "Labmate: not read yet" in g.get_data(as_text=True), "no Labmate read: %s" % g.status_code)
# the mount fails safe: without the page file the other lab doors stand and the masters page is absent
sys.modules.pop("lab_masters_page", None)
sys.modules.pop("lab_door", None)
hid = os.path.join(TMP, "hidden")
os.makedirs(hid)
shutil.move(os.path.join(TO, "lab_masters_page.py"), hid)
try:
    ld = importlib.import_module("lab_door")
    a2 = Flask("w1201b")
    ld.init(a2, lambda: f)
    rules = set(r.rule for r in a2.url_map.iter_rules())
    check("W22", ld.S1201_FAILED and "/finance/lab/masters" not in rules and "/finance/lab/discharge" in rules and
          "/finance/lab/subah" in rules, "mount-fail rules %s" % sorted(x for x in rules if "/lab/" in x)[:6])
finally:
    shutil.move(os.path.join(hid, "lab_masters_page.py"), TO)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
