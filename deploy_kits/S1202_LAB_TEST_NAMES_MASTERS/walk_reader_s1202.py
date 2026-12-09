#!/usr/bin/env python3
"""walk_reader_s1202.py -- kit S1202_LAB_TEST_NAMES_MASTERS: lab_reader.py walked on MADE-UP Labmate copies (no real
patient, no real file). python3 walk_reader_s1202.py <dir with lab_reader.py> [mutant] -> ok/RED lines, 'WALK p/t'.
BookingTestCode = the billed PACKAGE; blank = a single test, kept as '' (read); NULL = never read (no such column).
Mutants (the control): nocapture (not kept on a read), norebook (no one-time fill), noonce (the fill runs every
pass), noblank (a blank kept as NULL -- the page could not tell a single test from a line never read)."""
import hashlib
import importlib.util
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import zipfile

TO = sys.argv[1]
MUT = sys.argv[2] if len(sys.argv) > 2 else ""
RES = []
READS = []


def ok(name, cond, why=""):
    RES.append(bool(cond))
    print("%s %s%s" % ("ok " if cond else "RED", name, "" if cond else " -- " + str(why)[:220]))


def load_reader(root):
    os.environ["LAB_HOME"] = root
    os.environ.pop("LAB_DB", None)
    src = open(os.path.join(TO, "lab_reader.py"), encoding="utf-8").read()
    if MUT == "nocapture":
        a = 'bk = col(rv, "bookingtestcode")                               # S1202'
        assert src.count(a) == 1
        src = src.replace(a, "bk = None                               # S1202")
    if MUT == "noonce":
        a = "    if held == BOOKED_RULE:\n        return None\n    todo = []"
        assert src.count(a) == 1
        src = src.replace(a, "    todo = []")
    if MUT == "noblank":
        a = '''            if bk is not None:                                        # a copy with no such column leaves NULL
                b = ("%s" % bk[i]).strip() if i < len(bk) and bk[i] is not None else ""'''
        assert src.count(a) == 1
        src = src.replace(a, a + "\n                b = b or None")
        a = '                        if ref and code:\n'
        assert src.count(a) == 1
        src = src.replace(a, '                        if ref and code and b:\n')
    path = os.path.join(root, "_lab_reader_walk.py")
    open(path, "w", encoding="utf-8").write(src)
    spec = importlib.util.spec_from_file_location("lab_reader_%d" % len(READS), path)
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)

    def fake_read(p, want):
        READS.append(tuple(want))
        d = json.load(open(p))
        out = {k.lower(): {c.lower(): v for c, v in t.items()} for k, t in d.items() if k.lower() in {w.lower() for w in want}}
        out["__schema__"] = {k: (max((len(v) for v in t.values()), default=0), list(t)) for k, t in d.items()}
        return out
    R.read_mdb = fake_read
    if MUT == "norebook":
        R.rebook = lambda c: None
    return R


def mdb(bills, results, booking=True):
    pt = {k: [] for k in ("refno", "date", "srlno", "name", "age", "sex", "company", "refby", "p_charge", "disc", "net",
                          "receipt", "bal", "Oth_refno", "Cancel_patient", "type")}
    for ref, date in bills:
        for k, v in (("refno", ref), ("date", date), ("srlno", "1"), ("name", "MADE UP %s" % ref), ("age", "40 Y"),
                     ("sex", "M"), ("company", "DTH AYUSHMAN"), ("refby", "DR MADEUP"), ("p_charge", "500"), ("disc", "0"),
                     ("net", "500"), ("receipt", "0"), ("bal", "500"), ("Oth_refno", "IPD NO 77"), ("Cancel_patient", "0"),
                     ("type", "IPD")):
            pt[k].append(v)
    rv = {"refno": [r[0] for r in results], "code": [r[1] for r in results], "value1": ["x"] * len(results),
          "REP_DATE_TIME": [None] * len(results)}
    if booking:
        rv["BookingTestCode"] = [r[2] for r in results]
    return {"patient": pt, "resultvalue1": rv,
            "TEST": {"booked_code": ["B10", "B14"], "desc": ["HB,TLC,DLC", "LFT"], "name": ["Arial", "Arial"]}}


def put(root, name, data):
    inc = os.path.join(root, "incoming")
    os.makedirs(inc, exist_ok=True)
    p = os.path.join(inc, name)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("lab.mdb", json.dumps(data))
    idx_p = os.path.join(inc, "snapshots.json")
    idx = json.load(open(idx_p)) if os.path.exists(idx_p) else {}
    idx[name] = {"bytes": os.path.getsize(p), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}
    json.dump(idx, open(idx_p, "w"))


LIVE = mdb([("R1", "01/11/2026"), ("R2", "02/11/2026")],
           [("R1", "P08", "G00S01T09"), ("R1", "P09", "G00S01T09"), ("R1", "T13", ""), ("R2", "P08", "G00S01T09"), ("R2", "T13", None)])
ARCH = mdb([("R0", "04/03/2024")], [("R0", "P08", "G00S01T09"), ("R0", "T13", "")])
WANT = {("R0", "P08"): "G00S01T09", ("R0", "T13"): "", ("R1", "P08"): "G00S01T09", ("R1", "P09"): "G00S01T09", ("R1", "T13"): "",
        ("R2", "P08"): "G00S01T09", ("R2", "T13"): ""}


def booked(db):
    c = sqlite3.connect(db)
    got = {(r, k): b for r, k, b in c.execute("SELECT refno, code, booked FROM bill_tests")}
    c.close()
    return got


def bills_md5(db):
    c = sqlite3.connect(db)
    s = json.dumps(c.execute("SELECT source, refno, bill_date, name, net, ipd_no, asof, copy FROM bills ORDER BY refno").fetchall())
    n = c.execute("SELECT COUNT(*) FROM bill_changes").fetchone()[0]
    c.close()
    return hashlib.md5(s.encode()).hexdigest(), n


def quiet(f, *a, **k):
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = f(*a, **k)
    return rc, buf.getvalue()


# ---- 1. a fresh read keeps the billed test on every result line
A = tempfile.mkdtemp(prefix="w1202a_")
put(A, "labpc_20261207_1000.zip", LIVE)
put(A, "labpc_20240304_2026.zip", ARCH)
R = load_reader(A)
quiet(R.run, now_flag=True)
DB = os.path.join(A, "lab.db")
ok("R1 a fresh read: each result line keeps its billed package (BookingTestCode); a blank = a single test, kept as '' (read)",
   booked(DB) == WANT, booked(DB))

# ---- 2. an OLD database (pre-S1202, or after S1197's undo): the column is added and filled ONCE from the copies held; no bill touched
B = tempfile.mkdtemp(prefix="w1202b_")
put(B, "labpc_20261207_1000.zip", LIVE)
put(B, "labpc_20240304_2026.zip", ARCH)
R = load_reader(B)
quiet(R.run, now_flag=True)
DBB = os.path.join(B, "lab.db")
c = sqlite3.connect(DBB)
c.execute("UPDATE bill_tests SET booked=NULL")
c.execute("DELETE FROM settings WHERE k='booked_rule'")
c.commit()
c.close()
before = bills_md5(DBB)
R = load_reader(B)
n0 = len(READS)
rc, out = quiet(R.run, now_flag=True)
ok("R2 an old database: the one-time fill reads every result line for its package (blank kept as ''), from both copies held (live + keep/)",
   booked(DBB) == WANT and "7 result line(s) read for their package from 2 copy(ies)" in out, (booked(DBB), out[-200:]))
ok("R3 the fill reads resultvalue1 only and changes no bill", all(w == ("resultvalue1",) for w in READS[n0:]) and
   bills_md5(DBB) == before, (READS[n0:], bills_md5(DBB), before))
n1 = len(READS)
rc, out = quiet(R.run, now_flag=True)
ok("R4 the fill runs once (the next pass reads nothing again)", len(READS) == n1 and "billed packages" not in out, (len(READS) - n1, out[-120:]))
c = sqlite3.connect(DBB)
rule = (c.execute("SELECT v FROM settings WHERE k='booked_rule'").fetchone() or [None])[0]
c.execute("UPDATE bill_tests SET booked=NULL")
c.execute("DELETE FROM settings WHERE k='booked_rule'")
c.commit()
c.close()
os.remove(os.path.join(B, "keep", "labpc_20240304_2026.zip"))
rc, out = quiet(R.run, now_flag=True)
got = booked(DBB)
ok("R5 a copy gone from disk: named, its lines left NULL (never read), the others filled", rule == "S1202"
   and "not found: labpc_20240304_2026.zip" in out and got[("R0", "P08")] is None and got[("R1", "P09")] == "G00S01T09"
   and got[("R1", "T13")] == "", (rule, out[-200:], got))

# ---- 3. an old Labmate copy with no BookingTestCode column: read as before, nothing kept, no error
Cc = tempfile.mkdtemp(prefix="w1202c_")
put(Cc, "labpc_20261207_1000.zip", mdb([("R1", "01/11/2026")], [("R1", "P08", "G00S01T09")], booking=False))
R = load_reader(Cc)
rc, out = quiet(R.run, now_flag=True)
DBC = os.path.join(Cc, "lab.db")
cc = sqlite3.connect(DBC)
st = cc.execute("SELECT status FROM copies").fetchall()
cc.close()
ok("R6 a copy with no BookingTestCode column: read as before, the line kept, NULL (never read), no error",
   st == [("read",)] and booked(DBC) == {("R1", "P08"): None}, (st, booked(DBC)))
rc, out = quiet(R.report, DB)
ok("R7 the report counts the lines read for their package and those inside one",
   "result lines read for their package (S1202): 7 of 7; inside a package: 4" in out, out[-300:])

# ---- 4. the undo: the database step, then the S1193 reader (kept in the kit as was/) reads a new copy cleanly
import subprocess                                                      # noqa: E402
u = subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "undo_db_s1202.py"),
                    DB, os.path.join(A, ".reader.lock")], capture_output=True, text=True)
c = sqlite3.connect(DB)
cols = [r[1] for r in c.execute("PRAGMA table_info(bill_tests)")]
rows_after = c.execute("SELECT COUNT(*) FROM bill_tests").fetchone()[0]
rule = c.execute("SELECT COUNT(*) FROM settings WHERE k='booked_rule'").fetchone()[0]
c.close()
WAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "was")
r2 = None
if os.path.isfile(os.path.join(WAS, "lab_reader.py")):
    put(A, "labpc_20261208_0900.zip", mdb([("R1", "01/11/2026"), ("R2", "02/11/2026"), ("R3", "03/11/2026")],
                                           [("R1", "P08", "G00S01T09"), ("R3", "P08", "G00S01T09")]))
    spec = importlib.util.spec_from_file_location("lab_reader_was", os.path.join(WAS, "lab_reader.py"))
    OLD = importlib.util.module_from_spec(spec)
    os.environ["LAB_HOME"] = A
    spec.loader.exec_module(OLD)
    OLD.read_mdb = R.read_mdb
    quiet(OLD.run, now_flag=True)
    c = sqlite3.connect(DB)
    r2 = (c.execute("SELECT status FROM copies WHERE name='labpc_20261208_0900.zip'").fetchone() or [None])[0], \
        c.execute("SELECT COUNT(*) FROM bill_tests WHERE refno='R3'").fetchone()[0]
    c.close()
ok("R8 the undo: bill_tests back to five columns, every row kept, the rule removed; the S1193 reader then reads a new copy",
   u.returncode == 0 and "booked" not in cols and rows_after == 7 and rule == 0 and r2 == ("read", 1),
   (u.returncode, u.stdout[-120:], u.stderr[-200:], cols, rows_after, rule, r2))
for d in (A, B, Cc):
    shutil.rmtree(d, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
