#!/usr/bin/env python3
"""walk_export_s1199.py -- [3/6] of kit S1199_LAB_STATE_NIGHTLY, the export half, on a MADE-UP lab.db only.
  python3 walk_export_s1199.py <kit to/ dir> [mutant]      last line: WALK <green>/<total>
1 the server-record tables are kept with every row; Labmate's are dropped; the copy is sound and smaller
2 the copy carries its own row record; 'check' agrees; a tampered copy is caught
3 a lab.db missing the admissions table is never swapped in (the last good copy stays)
4 the copy is taken while a writer holds rows in the -wal file (WAL, as lab_reader runs it)
5 mode 600 on the file, 700 on the folder; no .tmp left behind"""
import importlib.util
import os
import shutil
import sqlite3
import stat
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
MUT = sys.argv[2] if len(sys.argv) > 2 else ""
MUTANTS = {
    "keep": ('KEEP = ("lab_answer", "lab_discharge", "admissions",', 'KEEP = ("lab_answer", "lab_discharge", "bills", "admissions",'),
    "must": ('    if ic != "ok" or missing:', '    if ic != "ok":'),
    "check": ('    return 0 if ic == "ok" and same else 1', '    return 0 if ic == "ok" else 1'),
}
W = tempfile.mkdtemp(prefix="we1199_")
src = open(os.path.join(TO, "lab_state_export.py"), encoding="utf-8").read()
if MUT:
    a, b = MUTANTS[MUT]
    assert src.count(a) == 1, MUT
    src = src.replace(a, b)
P = os.path.join(W, "lab_state_export.py")
open(P, "w", encoding="utf-8").write(src)
res = []


def ck(name, ok):
    res.append(bool(ok))
    print(("ok  " if ok else "RED ") + name)


def load(home):
    os.environ["LAB_HOME"] = home
    os.environ["LAB_DB"] = os.path.join(home, "lab.db")
    s = importlib.util.spec_from_file_location("lse%d" % len(res), P)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def made_up(home, with_adm=True):
    os.makedirs(home, exist_ok=True)
    c = sqlite3.connect(os.path.join(home, "lab.db"))
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA wal_autocheckpoint=0")
    c.execute("CREATE TABLE bills (source TEXT, refno TEXT, raw TEXT, PRIMARY KEY (source, refno))")
    c.executemany("INSERT INTO bills VALUES ('labpc', ?, ?)", [("R%d" % i, "x" * 400) for i in range(3000)])
    c.execute("CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT)")
    c.executemany("INSERT INTO bill_tests VALUES ('labpc', ?, 'CBC')", [("R%d" % i,) for i in range(3000)])
    c.execute("CREATE TABLE lab_answer (id INTEGER PRIMARY KEY, kind TEXT, key TEXT, value TEXT)")
    c.executemany("INSERT INTO lab_answer (kind, key, value) VALUES ('bill', ?, '5521')", [("k%d" % i,) for i in range(25)])
    c.execute("CREATE TABLE lab_discharge (id INTEGER PRIMARY KEY, ipd TEXT, stamp_no INTEGER)")
    c.executemany("INSERT INTO lab_discharge (ipd, stamp_no) VALUES (?, ?)", [(str(1200 + i), 147 + i) for i in range(7)])
    if with_adm:
        c.execute("CREATE TABLE admissions (id INTEGER PRIMARY KEY, fy TEXT, name TEXT)")
        c.executemany("INSERT INTO admissions (fy, name) VALUES ('2026-27', ?)", [("Made Up %d" % i,) for i in range(40)])
    c.execute("CREATE TABLE dth_payments (admission_id INTEGER, month TEXT)")
    c.execute("INSERT INTO dth_payments VALUES (1, 'Nov 2026')")
    c.commit()
    return c                                  # left open: the newest rows sit in the -wal file


H = os.path.join(W, "lab")
w = made_up(H)
ck("4a the made-up lab.db is in WAL with rows still in the -wal file", os.path.getsize(os.path.join(H, "lab.db-wal")) > 0)
m = load(H)
rc = m.run()
out = os.path.join(H, "state", "lab_state.db")
ck("1a run exits 0 and the copy is there", rc == 0 and os.path.isfile(out))
o = sqlite3.connect("file:%s?mode=ro" % out, uri=True)
tabs = set(r[0] for r in o.execute("SELECT name FROM sqlite_master WHERE type='table'"))
ck("1b the server-record tables kept, every row", o.execute("SELECT COUNT(*) FROM lab_answer").fetchone()[0] == 25 and
   o.execute("SELECT COUNT(*) FROM lab_discharge").fetchone()[0] == 7 and
   o.execute("SELECT COUNT(*) FROM admissions").fetchone()[0] == 40 and "dth_payments" in tabs)
ck("1c Labmate's tables dropped", "bills" not in tabs and "bill_tests" not in tabs)
ck("1d the copy is sound and far smaller", o.execute("PRAGMA integrity_check").fetchone()[0] == "ok" and
   os.path.getsize(out) < (os.path.getsize(os.path.join(H, "lab.db")) + os.path.getsize(os.path.join(H, "lab.db-wal"))) / 4)
ex = dict(o.execute("SELECT k, v FROM _export"))
o.close()
ck("2a the copy carries its own row record", ex.get("rows.admissions") == "40" and ex.get("rows.lab_answer") == "25"
   and ex.get("kit") == "S1199_LAB_STATE_NIGHTLY")
ck("2b 'check' agrees on the good copy", m.check(out) == 0)
bad = os.path.join(W, "tampered.db")
shutil.copy(out, bad)
t = sqlite3.connect(bad)
t.execute("DELETE FROM lab_answer WHERE id IN (SELECT id FROM lab_answer LIMIT 3)")
t.commit()
t.close()
ck("2c 'check' catches a copy that lost rows", m.check(bad) == 1)
ck("5a mode 600 on the file, 700 on the folder; no .tmp left", stat.S_IMODE(os.stat(out).st_mode) == 0o600 and
   stat.S_IMODE(os.stat(os.path.dirname(out)).st_mode) == 0o700 and not os.path.exists(out + ".tmp"))
w.close()
before = open(out, "rb").read()
H2 = os.path.join(W, "lab2")
w2 = made_up(H2, with_adm=False)
os.makedirs(os.path.join(H2, "state"), mode=0o700)
shutil.copy(out, os.path.join(H2, "state", "lab_state.db"))
m2 = load(H2)
rc2 = m2.run()
ck("3a a lab.db without admissions: not swapped in, exit 1, the last good copy stays", rc2 == 1 and
   open(os.path.join(H2, "state", "lab_state.db"), "rb").read() == before and
   not os.path.exists(os.path.join(H2, "state", "lab_state.db.tmp")))
w2.close()
w3 = sqlite3.connect(os.path.join(H, "lab.db"))
w3.execute("INSERT INTO lab_answer (kind, key, value) VALUES ('bill', 'k99', '1')")
w3.commit()
m3 = load(H)
m3.run()
o = sqlite3.connect("file:%s?mode=ro" % out, uri=True)
ck("4b the next night's copy carries the new answer", o.execute("SELECT COUNT(*) FROM lab_answer").fetchone()[0] == 26)
o.close()
w3.close()
shutil.rmtree(W, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
