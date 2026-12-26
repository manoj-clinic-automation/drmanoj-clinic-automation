#!/usr/bin/env python3
"""walk_s1673.py -- S1673_LAB_K2_PARSE_FIRST (D9 fix 5) on MADE-UP data only.
    walk_s1673.py <dir with the lab_k2.py to test> <dir with the live lab_k2.py (the reference)>
A made-up statements zip (STATEMENTS.txt + two workbooks with CREDIT / OTHERS / PAID sheets, written as plain xlsx XML), a
made-up lab.db. (1) the rows written equal the reference's, row for row; (2) while the workbooks are being parsed, another
connection can take lab.db's write lock (the parse is slowed to 1.5 s); (3) run_pass end to end. Last line: RESULT S1673 n/m."""
import importlib.util, io, os, shutil, sqlite3, sys, tempfile, threading, time, zipfile
NEW, REF = (os.path.abspath(x) for x in sys.argv[1:3])
W = tempfile.mkdtemp(prefix="w1673_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1673 %d/%d" % (sum(res), len(res))); sys.exit(0 if res and all(res) else 1)
def load(d, tag, home):
    os.environ["LAB_HOME"] = home; os.environ["LAB_DB"] = os.path.join(home, "lab.db")
    s = importlib.util.spec_from_file_location("k2_" + tag, os.path.join(d, "lab_k2.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def sheet_xml(rows):
    out = []
    for r, row in enumerate(rows, 1):
        cells = "".join('<c r="%s%d" t="inlineStr"><is><t>%s</t></is></c>' % (chr(65 + i), r, v) for i, v in enumerate(row))
        out.append('<row r="%d">%s</row>' % (r, cells))
    return '<worksheet><sheetData>%s</sheetData></worksheet>' % "".join(out)
def xlsx(sheets):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("xl/workbook.xml", "<workbook><sheets>%s</sheets></workbook>" % "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (n, i, i) for i, n in enumerate(sheets, 1)))
        z.writestr("xl/_rels/workbook.xml.rels", "<Relationships>%s</Relationships>" % "".join('<Relationship Id="rId%d" Target="worksheets/sheet%d.xml"/>' % (i, i) for i in range(1, len(sheets) + 1)))
        for i, (n, rows) in enumerate(sheets.items(), 1):
            z.writestr("xl/worksheets/sheet%d.xml" % i, sheet_xml(rows))
    return b.getvalue()
def mkzip(home, name):
    os.makedirs(os.path.join(home, "incoming"), exist_ok=True)
    p = os.path.join(home, "incoming", name)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("STATEMENTS.txt", "x")
        z.writestr("DTH_NOV.xlsx", xlsx({"CREDIT": [["Date", "Name", "Scheme", "Amount"], ["05-11-2025", "MADEUP ONE", "Ayushman card", "1200"],
                                                     ["06-11-2025", "MADEUP TWO", "TPA x", "800"], ["", "no date", "", "1"]],
                                          "OTHERS": [["Date", "Name", "Amt", "IPD", "UHID", "Desc"], ["07-11-2025", "MADEUP THREE", "450", "6185", "900", "urine"]],
                                          "PAID": [["Date", "Amt", "Rec"], ["30-11-2025", "2000", "R-1"]], "Notes": [["x"]]}))
        z.writestr("DTH_DEC.xlsx", xlsx({"credit ": [["Date", "Name", "Scheme", "Amount"], ["02-12-2025", "MADEUP FOUR", "ayushman", "300"]]}))
    return p, ["DTH_NOV.xlsx", "DTH_DEC.xlsx"]
def rows(home):
    c = sqlite3.connect(os.path.join(home, "lab.db"))
    return c.execute("SELECT zip, file, sheet, rown, date, name, name_key, scheme, amount, receipt, ipd, uhid, description FROM stmt_lines ORDER BY file, sheet, rown").fetchall()
HN, HR = os.path.join(W, "new"), os.path.join(W, "ref"); os.makedirs(HN); os.makedirs(HR)
N = load(NEW, "new", HN); pn, mem = mkzip(HN, "dthpc_20261226_1200.zip")
if not hasattr(N, "parse_statements"):
    ok("the file parses the statements before the lock (parse_statements)", False, "not in this file")
cn = N.connect(); a = N.load_statements(cn, "dthpc_20261226_1200.zip", pn, mem); cn.close()
R = load(REF, "ref", HR); pr, _m = mkzip(HR, "dthpc_20261226_1200.zip")
cr = R.connect(); b = R.load_statements(cr, "dthpc_20261226_1200.zip", pr, mem); cr.close()
ok("E01 the same answer as the live file", a == b and a[0] == 5, (a, b))
ok("E02 the same rows written, row for row (5 lines; the dateless and the Notes sheet left out)", rows(HN) == rows(HR) and len(rows(HN)) == 5, (rows(HN), rows(HR)))
cn = N.connect(); again = N.load_statements(cn, "dthpc_20261226_1200.zip", pn, mem); cn.close()
ok("E03 a second load of the same zip adds nothing (INSERT OR IGNORE kept)", again[0] == 0, again)
def probe(M, home):
    """Slow the parse to 1.5 s; meanwhile another connection asks for lab.db's write lock (0.2 s patience)."""
    db = os.path.join(home, "lab.db"); os.remove(db) if os.path.exists(db) else None
    c = M.connect(); real = M.xlsx_sheets
    def slow(x):
        time.sleep(1.5); return real(x)
    M.xlsx_sheets = slow
    got = {}
    def other():
        time.sleep(0.4); o = sqlite3.connect(db, timeout=0.2, isolation_level=None)
        try:
            o.execute("BEGIN IMMEDIATE"); o.execute("COMMIT"); got["ok"] = True
        except sqlite3.OperationalError:
            got["ok"] = False
        o.close()
    th = threading.Thread(target=other); th.start()
    M.load_statements(c, "dthpc_20261226_1200.zip", os.path.join(home, "incoming", "dthpc_20261226_1200.zip"), mem)
    th.join(); M.xlsx_sheets = real; c.close(); return got.get("ok")
ok("L01 while the workbooks are parsed, another writer gets lab.db's lock (the staff pages are never kept waiting)", probe(N, HN) is True)
ok("L02 (the reference holds the lock through the parse -- the fault D9 named)", probe(R, HR) is False)
H3 = os.path.join(W, "pass"); os.makedirs(os.path.join(H3, "_off")); M3 = load(NEW, "pass", H3); mkzip(H3, "dthpc_20261226_1300.zip")
import contextlib
with contextlib.redirect_stdout(io.StringIO()) as out:
    M3.run_pass()
c3 = sqlite3.connect(os.path.join(H3, "lab.db"))
ok("P01 run_pass end to end: the zip recorded once, its lines in", c3.execute("SELECT kind, rows FROM k2_loads").fetchall() == [("statements", 5)] and len(rows(H3)) == 5, out.getvalue())
fin()
