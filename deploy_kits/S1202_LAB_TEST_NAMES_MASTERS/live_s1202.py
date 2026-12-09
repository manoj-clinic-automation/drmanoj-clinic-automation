#!/usr/bin/env python3
"""live_s1202.py -- [5/6] of kit S1202_LAB_TEST_NAMES_MASTERS (S1197's live read, carried, + the naming gates): the
INSTALLED lab_discharge.py and lab_masters_page.py draw from the LIVE lab.db (read-only) in a process of their own;
every figure is compared with the database's own count. Prints counts, sheet names, column headings and Labmate's
test names only -- never a patient name, never a bill number.
  python3 live_s1202.py <finance dir> <lab.db>          exit 0 = every check equal
"""
import io
import json
import os
import re
import sqlite3
import sys
import types
import zipfile
import xml.etree.ElementTree as ET

FIN, DB = sys.argv[1], sys.argv[2]
os.environ["LAB_DB"] = DB
sys.path.insert(0, FIN)
fa = types.ModuleType("finance_app")
fa.current_user = lambda: {"user": "manoj", "role": "checker"}
sys.modules["finance_app"] = fa
from flask import Blueprint, Flask                                     # noqa: E402
import lab_discharge as LD                                             # noqa: E402
import lab_masters_page as MP                                          # noqa: E402

app = Flask("live1202")
bp = Blueprint("live1202", __name__)
LD.attach(bp, lambda: None)
MP.attach(bp, lambda: None)
app.register_blueprint(bp)
cl = app.test_client()
o = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
bad = []


def eq(what, got, want):
    print("   %-58s %s%s" % (what, got, "" if got == want else "   << the database says %s" % (want,)))
    if got != want:
        bad.append(what)


fys = [r[0] for r in o.execute("SELECT DISTINCT fy FROM admissions WHERE source='excel' ORDER BY fy")]
for fy in fys:
    r = cl.get("/finance/lab/discharge?fy=%s" % fy)
    h = r.get_data(as_text=True)
    n = o.execute("SELECT COUNT(*) FROM admissions WHERE source='excel' AND fy=?", (fy,)).fetchone()[0]
    eq("%s register: status . admissions" % fy, (r.status_code, h.count("class='tg'")), (200, n))
    un = o.execute("SELECT COUNT(*) FROM admissions WHERE source='excel' AND fy=? AND COALESCE(TRIM(paid_month),'')=''", (fy,)).fetchone()[0]
    p = cl.get("/finance/lab/discharge?fy=%s&tab=pend" % fy).get_data(as_text=True)
    eq("%s not yet paid" % fy, p.count("<tr><td class='nm'>"), un)
r = cl.get("/finance/lab/discharge?fy=all&tab=join")
J = r.get_data(as_text=True)
jv = re.findall(r"<div class='v'>([^<]+)</div><div class='k'>", J.split("<div class='jn'>", 1)[-1])
both = o.execute("SELECT COUNT(DISTINCT admission_id) FROM admission_bill WHERE match='ipd'").fetchone()[0]
nm = o.execute("SELECT COUNT(DISTINCT a.admission_id) FROM admission_bill a WHERE a.match='name' AND NOT EXISTS"
               " (SELECT 1 FROM admission_bill x WHERE x.admission_id=a.admission_id AND x.match='ipd')").fetchone()[0]
none_ = o.execute("SELECT COUNT(*) FROM admissions a WHERE a.source='excel' AND NOT EXISTS"
                  " (SELECT 1 FROM admission_bill b WHERE b.admission_id=a.id)").fetchone()[0]
lmo = o.execute("SELECT COUNT(*) FROM admissions_labmate l WHERE l.class IN ('ayushman','tpa') AND NOT EXISTS"
                " (SELECT 1 FROM admissions a WHERE a.source='excel' AND a.ipd=l.ipd_no AND a.fy=l.fy)").fetchone()[0]
eq("all years, matching report: both . name only . no visit . Labmate only",
   (r.status_code, [x.replace(",", "") for x in jv]), (200, [str(both), str(nm), str(none_), str(lmo)]))
X = cl.get("/finance/lab/discharge.xlsx?fy=all")
z = zipfile.ZipFile(io.BytesIO(X.data))
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
names = [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", NS)]
outl = 0
for i in range(len(names)):
    rows = ET.fromstring(z.read("xl/worksheets/sheet%d.xml" % (i + 1))).find("m:sheetData", NS).findall("m:row", NS)
    outl += sum(1 for x in rows if x.get("outlineLevel") == "1")
vis = o.execute("SELECT COUNT(*) FROM admission_bill b JOIN admissions a ON a.id=b.admission_id WHERE a.source='excel'").fetchone()[0]
print("   Excel, all years: %d bytes; sheets: %s" % (len(X.data), " . ".join(names)))
eq("Excel, all years: status . visit lines grouped under admissions", (X.status_code, outl), (200, vis))
eq("no 'labpc:' bill key in the page or the Excel", ("labpc:" in J) or any(b"labpc:" in z.read(m) for m in z.namelist()), False)
refs = [r[0] for r in o.execute("SELECT ref FROM admission_bill WHERE kind='labmate'")]
m = LD.masters(o)
eq("Labmate's lists are on lab.db (lm_master: tests, sub-tests, groups, packages)", m is not None and len(m["members"]) >= 30, True)
items = LD.billed_items(o, refs, m) if m else {}
read = [r for r in refs if items.get(r)]
words = [w for r in read for w in items[r]]
CODE = re.compile(r"^G\d\d(S\d\d(T\d\d)?)?$")
raw = [w for w in words if CODE.match(w)]
pk = [w for w in words if "(" in w and m and any(w.startswith(m["name"].get(k, "#") + " (") for k in m["members"])]
lines = o.execute("SELECT COUNT(*), SUM(CASE WHEN booked IS NOT NULL THEN 1 ELSE 0 END),"
                  " SUM(CASE WHEN COALESCE(booked,'')<>'' THEN 1 ELSE 0 END) FROM bill_tests").fetchone()
print("   result lines read for their package: %d of %d (inside a package: %d)" % (lines[1] or 0, lines[0], lines[2] or 0))
print("   Labmate visits on the register: %d; named from Labmate's lists: %d (the rest keep the earlier reading)" % (len(refs), len(read)))
print("   items on those visits: %d; packages %d; a bare code %d" % (len(words), len(pk), len(raw)))
names = sorted(set(w.split(" (")[0] for w in words if not CODE.match(w)))
print("   e.g. %s" % " | ".join(names[:6]))
fonts = sorted(set(w for w in words if w.split(" (")[0].strip().lower() in LD.FONTS))
eq("no test name is a font name", fonts, [])
eq("at least half the Labmate visits named from Labmate's lists (the fill worked)", len(read) * 2 >= len(refs) and len(refs) > 0, True)
eq("at least 19 in 20 items named (a bare code at most 1 in 20)", len(raw) * 20 <= len(words) and len(words) > 0, True)
eq("packages are shown as packages (at least one visit)", len(pk) > 0, True)
# ---- the masters page: a Labmate Charge of 0 is no rate
lm, _u, _meta = MP.labmate(o)
zero = [x for x in lm if x.get("rate") == 0]
M = MP.model(o)
z_rows = [t for t in M["tests"] if t.get("lm") == 0]
n0 = sum(1 for x in lm if x["kind"] in ("test", "package") and x.get("rate") is None)
print("   masters: Labmate items %d; Labmate tests/packages with no rate (Charge 0) %d -- now no rate (a dash); waiting %d"
      % (len(lm), n0, sum(t["state"] == "waiting" for t in M["tests"])))
eq("masters: no Labmate rate of 0 left on the page's model", (len(zero), len(z_rows)), (0, 0))
mp = cl.get("/finance/lab/masters")
eq("masters page answers 200", mp.status_code, 200)
print("LIVE %s" % ("ALL EQUAL" if not bad else "DIFFERS: " + "; ".join(bad)))
sys.exit(0 if not bad else 1)
