#!/usr/bin/env python3
"""live_s1196.py -- [5/6] of kit S1196_LAB_TEST_DESC (S1194's live read + the test-name gate + the test tables' shape): the INSTALLED lab_discharge.py draws the page and the Excel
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
cols = set()
for (row,) in o.execute("SELECT row FROM test_master LIMIT 5"):
    try:
        cols |= set(json.loads(row).keys())
    except ValueError:
        pass
codes = set()
for (t,) in o.execute("SELECT tests FROM admission_bill WHERE kind='labmate' AND tests IS NOT NULL"):
    codes |= set(x.strip() for x in t.split(",") if x.strip())
named = LD.test_names(o)
rows = []
for (row,) in o.execute("SELECT row FROM test_master"):
    try:
        rows.append({str(k).lower(): LD._cv(v) for k, v in json.loads(row).items() if LD._cv(v)})
    except (ValueError, AttributeError):
        pass
allc = set(LD._cv(r[0]) for r in o.execute("SELECT DISTINCT code FROM bill_tests") if LD._cv(r[0]))
col, hit = LD.code_column(rows, allc)
got = len([c for c in codes if c in named])
print("   test_master: %d rows; the code column found: %s (meets %d of %d codes on bills)" % (len(rows), col, hit, len(allc)))
print("   tests on the visits: %d codes, %d of them named; e.g. %s" % (
    len(codes), got, " | ".join("%s = %s" % (k, named[k]) for k in sorted(c for c in codes if c in named)[:3])))
fonts = sorted(set(v for v in named.values() if v.lower() in LD.FONTS))
eq("no test name is a font name", fonts, [])
eq("at least a quarter of the visits' test codes have a name", got * 4 >= len(codes) and got > 0, True)
# ---- the test tables' shape, for the next step (test master and headings only -- no patient data)
print("   -- the shape of Labmate's test tables (for naming the rest) --")
if LD._has(o, "lm_schema"):
    seen = set()
    for tbl, n, cs in o.execute("SELECT tbl, MAX(nrows), columns FROM lm_schema GROUP BY LOWER(tbl) ORDER BY MAX(nrows) DESC"):
        try:
            cl = json.loads(cs) if cs and cs.strip().startswith("[") else [x.strip() for x in str(cs or "").split(",")]
        except ValueError:
            cl = []
        hit = [x for x in cl if any(w in str(x).lower() for w in ("code", "test", "param", "desc", "group", "sub"))]
        if hit:
            print("   table %-18s rows %-7s %s" % (tbl, n, ", ".join(str(x) for x in hit)[:230]))
unmet = sorted(allc - set(r.get(col) for r in rows if col and r.get(col)))
score = []
for c_ in sorted(set().union(*[set(r) for r in rows]) if rows else ()):
    vals = set(r.get(c_) for r in rows if r.get(c_) and 2 <= len(r.get(c_)) <= 12)
    if not vals:
        continue
    pre = sum(1 for u in unmet if any(u.startswith(v) for v in vals))
    suf = sum(1 for u in unmet if any(u.endswith(v) for v in vals))
    if pre or suf:
        score.append((max(pre, suf), c_, pre, suf))
print("   bill codes not met by %s: %d; columns whose values start / end them: %s" % (col, len(unmet), " | ".join(
    "%s start %d end %d" % (c_, p_, s_) for _, c_, p_, s_ in sorted(score, reverse=True)[:6])))
print("   unmet code samples: %s" % ", ".join(unmet[:12]))
for u in unmet[:3]:
    near = [r for r in rows if col and r.get(col, "")[:6] == u[:6]][:2]
    for r in near:
        print("   near %s: %s" % (u, "; ".join("%s=%s" % (k, v) for k, v in sorted(r.items())
                                                if len(v) <= 24 and k not in ("name", "color", "bold", "allign"))[:300]))
print("LIVE %s" % ("ALL EQUAL" if not bad else "DIFFERS: " + "; ".join(bad)))
sys.exit(0 if not bad else 1)
