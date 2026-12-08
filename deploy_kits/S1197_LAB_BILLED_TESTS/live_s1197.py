#!/usr/bin/env python3
"""live_s1197.py -- [5/6] of kit S1197_LAB_BILLED_TESTS (S1194's live read + the billed-tests gate): the INSTALLED lab_discharge.py draws the page and the Excel
file from the LIVE lab.db (read-only), as the owner would see them, in a process of its own; every figure is compared
with the database's own count. Prints counts, sheet names and column headings only -- never a patient name.
  python3 live_s1194.py <finance dir> <lab.db>          exit 0 = every check equal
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

app = Flask("live1194")
bp = Blueprint("live1194", __name__)
LD.attach(bp, lambda: None)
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
billed = LD.billed_tests(o, refs)
named = LD.test_names(o)
withb = [r for r in refs if billed.get(r)]
codes = set(x for r in withb for x in billed[r])
got = [x for x in codes if LD._cv(x) in named]
lines = o.execute("SELECT COUNT(*), SUM(CASE WHEN COALESCE(booked,'')<>'' THEN 1 ELSE 0 END) FROM bill_tests").fetchone()
print("   result lines with their billed test: %d of %d" % (lines[1] or 0, lines[0]))
print("   Labmate visits on the register: %d; with their billed tests: %d" % (len(refs), len(withb)))
print("   billed test codes on those visits: %d, named %d; e.g. %s" % (len(codes), len(got), " | ".join(
    "%s = %s" % (k, named[LD._cv(k)]) for k in sorted(got)[:4])))
fonts = sorted(set(v for v in named.values() if v.lower() in LD.FONTS))
eq("no test name is a font name", fonts, [])
eq("at least 4 in 5 Labmate visits list their billed tests", len(withb) * 5 >= len(refs) * 4 and len(refs) > 0, True)
eq("at least 9 in 10 billed test codes have a name", len(got) * 10 >= len(codes) * 9 and len(codes) > 0, True)
print("LIVE %s" % ("ALL EQUAL" if not bad else "DIFFERS: " + "; ".join(bad)))
sys.exit(0 if not bad else 1)
