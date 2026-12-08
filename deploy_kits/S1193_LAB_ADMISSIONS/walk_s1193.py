#!/usr/bin/env python3
"""walk_s1193.py -- kit S1193: lab_k2.py (and lab_reader.py's 'other' pass) walked on MADE-UP workbooks, statements
and bills (no real patient, no real file). python3 walk_s1193.py <dir with the two files> [mutant]
Mutants: noskip (heading rows read as admissions), nogap (statements used outside the gap), noonce (a bill joined
twice), noipd (no IPD join), noother (the reader treats a workbook zip as Labmate's)."""
import datetime as dt, hashlib, importlib.util, io, json, os, re, shutil, sys, tempfile, zipfile
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""
ROOT = tempfile.mkdtemp(prefix="w1193_"); os.environ["LAB_HOME"] = ROOT; os.environ.pop("LAB_DB", None)
INC = os.path.join(ROOT, "incoming"); os.makedirs(INC)
def load(n):
    sp = importlib.util.spec_from_file_location(n, os.path.join(TO, n + ".py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
R = load("lab_reader"); K = load("lab_k2")
R.read_mdb = lambda path, want: (_ for _ in ()).throw(ValueError("no mdb in a made-up zip"))
if MUT == "noskip":
    _o = K.cell; K.cell = lambda row, i: ("7" if (i == 0 and row and row[0] == "") else _o(row, i))
if MUT == "nogap":
    K.GAP = ("2000-01-01", "2099-12-31")
if MUT == "noonce":
    class _S(set):
        def __contains__(self, x): return False
    _j = K.join
    def j2(c):
        import builtins
        K.set = _S
        return _j(c)
    K.join = j2
if MUT == "noipd":
    K.join.__globals__  # noqa
    _jj = K.join
    def j3(c):
        c.execute("UPDATE bills SET ipd_no=NULL")
        return _jj(c)
    K.join = j3
def xcol(i):
    s = ""
    while i:
        i, r = divmod(i - 1, 26); s = chr(65 + r) + s
    return s
def xlsx(sheets):
    """{name: [[values]]} -> xlsx bytes (inline strings, numbers as <v>)."""
    b = io.BytesIO(); z = zipfile.ZipFile(b, "w")
    wb = "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (n, i, i) for i, n in enumerate(sheets, 1))
    z.writestr("xl/workbook.xml", '<workbook xmlns:r="r"><sheets>%s</sheets></workbook>' % wb)
    z.writestr("xl/_rels/workbook.xml.rels", "<Relationships>%s</Relationships>" % "".join(
        '<Relationship Id="rId%d" Target="worksheets/sheet%d.xml"/>' % (i, i) for i in range(1, len(sheets) + 1)))
    for i, (n, rows) in enumerate(sheets.items(), 1):
        out = []
        for r, row in enumerate(rows, 1):
            cs = []
            for c, v in enumerate(row, 1):
                if v is None or v == "":
                    continue
                ref = "%s%d" % (xcol(c), r)
                cs.append('<c r="%s"><v>%s</v></c>' % (ref, v) if isinstance(v, (int, float)) else
                          '<c r="%s" t="inlineStr"><is><t>%s</t></is></c>' % (ref, str(v).replace("&", "&amp;").replace("<", "&lt;")))
            out.append('<row r="%d">%s</row>' % (r, "".join(cs)))
        z.writestr("xl/worksheets/sheet%d.xml" % i, "<worksheet><sheetData>%s</sheetData></worksheet>" % "".join(out))
    z.close(); return b.getvalue()
def serial(iso):
    return (dt.date.fromisoformat(iso) - dt.date(1899, 12, 30)).days
IDX = {}
def put(name, marker, files):
    p = os.path.join(INC, name)
    with zipfile.ZipFile(p, "w") as z:
        for fn, data in files.items():
            z.writestr(fn, data)
        z.writestr(marker, json.dumps({"files": list(files)}))
    IDX[name] = {"sha256": R.sha256(p), "bytes": os.path.getsize(p)}
    json.dump(IDX, open(os.path.join(INC, "snapshots.json"), "w"))
H = ["S.No", "Month", "Patient name", "Times", "Doctor in charge", "Admission date (DOA)", "Discharge date (DOD)", "IPD", "UHID",
     "Lab amount (Rs)", "Payment received (month)", "Lab bill dates (from statement)", "Check / remarks"]
wbk = {"Read me": [["made up"]], "Summary": [["x"]],
       "Ayushman 2024-25": [H,
            [1, "Jun-24", "MADEUP ALPHA", "", "DR X", serial("2024-06-10"), serial("2024-06-14"), "1234.0", "", 1500, "Aug-24", "", ""],
            ["", "Jul-24", "MADEUP BETA", "2 times", "", serial("2024-07-01"), serial("2024-07-20"), "", "", 2000, "", "", "group"],
            [2, "Jul-24", "MADEUP BETA", "", "DR Y", serial("2024-07-01"), serial("2024-07-04"), "", "", 1200, "", "", ""],
            [3, "Jul-24", "MADEUP BETA", "", "DR Y", "05/07/2024", "20-07-2024", "", "", 800, "", "", ""]],
       "TPA 2025-26": [H,
            [1, "Jun-25", "Mrs. Madeup Gamma", "", "DR Z", serial("2025-06-02"), serial("2025-06-05"), "", "77", 900, "", "", ""]],
       "TPA 2026-27": [H, [1, "Apr-26", "MADEUP GAMMA", "", "DR Z", serial("2026-04-02"), serial("2026-04-05"), "", "", 999, "", "", ""]],
       "Pending 2024-25": [["x"], ["x"], ["x"], ["x"], H, [1, "Jul-24", "MADEUP BETA"]]}
put("labpc_20230401_0000.zip", "WORKBOOK.txt", {"AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx": xlsx(wbk)})
st = {"Paid_Date wise summary": [["Date", "No of receipts", "Total amount"]],
      "CREDIT": [["DATE", "NAME OF PATIENT", "AYUSHMAN/TPA", "AMOUNT"], [serial("2025-06-03"), "MADEUP GAMMA", "TPA", 450],
                 [serial("2025-06-04"), "MADEUP GAMMA", "TPA", 450], [serial("2025-06-30"), "MADEUP DELTA", "Ayushman", 300]],
      "OTHERS": [["DATE", "NAME OF PATIENT", "AMOUNT", "IPD", "UHID", "DESCRIPTION"], ["05/06/2025", "MADEUP OTHER", 200, "55", "66", "x"]],
      "PAID": [["DATE", "AMOUNT", "RECEIPT NUMBER"], [serial("2025-06-03"), 350, "R-1"]]}
st2 = {"CREDIT": [["DATE", "NAME OF PATIENT", "AYUSHMAN/TPA", "AMOUNT"], [serial("2026-04-03"), "MADEUP GAMMA", "TPA", 999]]}
put("labpc_20260409_1200.zip", "STATEMENTS.txt", {"statements/JUNE 2025.xlsx": xlsx(st), "statements/APRIL 2026.xlsx": xlsx(st2)})
# made-up Labmate bills
c = R.connect()
for src, ref, d, name, comp, net, ipd, canc in (
        ("labpc", "2406100001", "2024-06-10", "MADEUP ALPHA", "DTH AYUSHMAN", 700, "1234", 0),
        ("labpc", "2406120001", "2024-06-12", "MADEUP ALPHA", "DTH AYUSHMAN", 800, "1234", 0),
        ("labpc", "2407020001", "2024-07-04", "MR MADEUP BETA", "DTH AYUSHMAN", 600, None, 0),
        ("labpc", "2407190001", "2024-07-19", "MADEUP BETA", "DTH AYUSHMAN", 400, None, 0),
        ("labpc", "2407300001", "2024-07-30", "MADEUP BETA", "DTH AYUSHMAN", 999, None, 0),
        ("labpc", "2407030001", "2024-07-03", "MADEUP BETA", "DTH AYUSHMAN", 50, None, 1),
        ("labpc", "2507010001", "2025-07-01", "MADEUP LMONLY", "DTH CASHLESS", 100, "4321", 0)):
    c.execute("INSERT INTO bills (source, refno, bill_date, fy, name, company, net, oth_refno, ipd_no, cancelled, asof) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
              (src, ref, d, R.fy_of(d), name, comp, net, ("IPD-%s" % ipd) if ipd else "", ipd, canc, "2026-01-01 00:00:00"))
c.execute("INSERT INTO bill_tests VALUES ('labpc','2406100001','CBC',NULL,'x')")
c.close()
res = []
def check(code, cond, what):
    res.append(bool(cond)); print("%s %s %s" % ("ok  " if cond else "RED ", code, what))
def q(sql, *a):
    c = K.connect(); r = c.execute(sql, a).fetchall(); c.close(); return r
def quiet(f, *a, **k):
    o, sys.stdout = sys.stdout, io.StringIO()
    try:
        f(*a, **k); return sys.stdout.getvalue()
    finally:
        sys.stdout = o
if MUT == "noother":
    R.run.__globals__["zipfile"] = type("Z", (), {"ZipFile": staticmethod(lambda p: (_ for _ in ()).throw(OSError("x"))), "BadZipFile": Exception})
quiet(R.run, now_flag=True)
st_ = dict(q("SELECT name, status FROM copies"))
check("K10", st_.get("labpc_20230401_0000.zip") == "other" and st_.get("labpc_20260409_1200.zip") == "other"
      and os.path.isfile(os.path.join(ROOT, "keep", "labpc_20230401_0000.zip")), "the reader passes both zips as 'other' and keeps them: %s" % st_)
out = quiet(K.run_pass)
check("K1", q("SELECT COUNT(*) FROM admissions") == [(5,)], "5 admissions (the group heading row and Read me/Summary/Pending skipped)")
a = {r[0]: r[1:] for r in q("SELECT name, doa, dod, ipd, uhid, fy, scheme FROM admissions WHERE sno IN (1,3)")}
check("K2", a.get("MADEUP ALPHA", (None,))[0:3] == ("2024-06-10", "2024-06-14", "1234") and a.get("MADEUP BETA", (None,))[0:2] == ("2024-07-05", "2024-07-20")
      and a.get("Mrs. Madeup Gamma", (None,) * 6)[3:6] == ("77", "2025-26", "tpa"), "dates from serials and typed text; IPD '1234.0' -> 1234; scheme/FY from the sheet")
check("K11", q("SELECT COUNT(*) FROM dth_payments") == [(1,)], "one payment month (Aug-24) kept")
def visits(name, sno):
    return sorted(q("SELECT b.ref, b.match FROM admission_bill b JOIN admissions a ON a.id=b.admission_id WHERE a.name=? AND a.sno=?", name, sno))
check("K3", visits("MADEUP ALPHA", 1) == [("labpc:2406100001", "ipd"), ("labpc:2406120001", "ipd")], "IPD + FY join: %s" % visits("MADEUP ALPHA", 1))
check("K4", sorted(visits("MADEUP BETA", 2) + visits("MADEUP BETA", 3)) == [("labpc:2407020001", "name"), ("labpc:2407190001", "name")]
      and not q("SELECT 1 FROM admission_bill WHERE ref='labpc:2407300001'"), "name inside each admission's own dates (a title dropped); a bill 10 days after is not taken")
check("K12", not q("SELECT 1 FROM admission_bill WHERE ref='labpc:2407030001'"), "a cancelled bill is never joined")
g = visits("Mrs. Madeup Gamma", 1)
check("K5", len(g) == 2 and all(m == "statement" for _, m in g) and not visits("MADEUP GAMMA", 1) and not q("SELECT 1 FROM admission_bill b JOIN stmt_lines s ON 'stmt:'||s.id=b.ref WHERE s.date >= '2026-03-26'"),
      "statement lines join inside the gap only (not the April-2026 line): %s" % g)
check("K6", q("SELECT COUNT(*), COUNT(DISTINCT ref) FROM admission_bill")[0][0] == q("SELECT COUNT(*), COUNT(DISTINCT ref) FROM admission_bill")[0][1]
      and q("SELECT COUNT(*) FROM admission_bill") == [(6,)], "each bill or line in one admission only (6 visits)")
check("K13", dict(q("SELECT sheet, COUNT(*) FROM stmt_lines GROUP BY sheet")) == {"CREDIT": 4, "OTHERS": 1, "PAID": 1}, "statement lines: CREDIT 4 . OTHERS 1 . PAID 1")
put("labpc_20230402_0000.zip", "WORKBOOK.txt", {"AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx": xlsx(wbk)})
quiet(K.run_pass)
check("K7", q("SELECT COUNT(*) FROM admissions") == [(5,)] and "already held" in q("SELECT note FROM k2_loads WHERE zip='labpc_20230402_0000.zip'")[0][0],
      "a second workbook is not loaded over the first")
n0 = q("SELECT COUNT(*) FROM admission_bill"); quiet(K.run_pass)
check("K8", q("SELECT COUNT(*) FROM admission_bill") == n0 and q("SELECT COUNT(*) FROM k2_loads") == [(3,)], "a further pass changes nothing")
rep = quiet(K.report)
check("K9", "MADEUP" not in rep.upper() and "Labmate IPDs (Ayushman/TPA) with no workbook admission: 1" in rep, "the report: counts only; 1 Labmate-only IPD")
shutil.rmtree(ROOT, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
