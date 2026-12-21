#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""crit_look.py -- S1529: the critical-value list on a COPY of the live lab.db, old file beside new. Reads the live database
only through SQLite's backup (never writes it). Counts only are printed -- no name, no number of a patient.
  python3 -B crit_look.py <old folder> <new folder> <lab dir> <finance dir> <scratch>   -> 'LOOK ok; ...' or 'LOOK BAD ...' last."""
import collections
import json
import os
import sqlite3
import subprocess
import sys

if len(sys.argv) > 1 and sys.argv[1] == "--child":
    code, db, fin = sys.argv[2], sys.argv[3], sys.argv[4]
    os.environ.update(LAB_HOME=os.path.dirname(db), LAB_DB=db, FIN_DB=os.path.join(fin, "finance.db"), LAB_CRIT_EVERY="0")
    sys.path.insert(0, code)
    import lab_critical as CR                                              # noqa: E402
    assert os.path.dirname(os.path.abspath(CR.__file__)) == os.path.abspath(code)
    c = sqlite3.connect(db)
    print("OPEN " + json.dumps([[x["bkey"], x["rid"], x["test"], x["value"]] for x in CR.open_list(c, force=True)]))
    sys.exit(0)
OLD, NEW, LAB, FIN, SCR = [os.path.abspath(x) for x in sys.argv[1:6]]


def copy(to):
    os.makedirs(to, exist_ok=True)
    src = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, "lab.db"), uri=True, timeout=30)
    dst = sqlite3.connect(os.path.join(to, "lab.db"))
    src.backup(dst)
    dst.close(); src.close()
    return os.path.join(to, "lab.db")


def run(code, db):
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.abspath(__file__), "--child", code, db, FIN],
                       capture_output=True, text=True, timeout=300)
    line = [x for x in p.stdout.splitlines() if x.startswith("OPEN ")]
    if p.returncode or not line:
        print("LOOK BAD the %s file did not run: %s" % (os.path.basename(code), (p.stderr or p.stdout)[-300:].replace("\n", " ")))
        sys.exit(1)
    return json.loads(line[-1][5:])


try:
    a, b = copy(os.path.join(SCR, "a")), copy(os.path.join(SCR, "b"))
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD the copy: %s" % ex); sys.exit(1)
o, n = run(OLD, a), run(NEW, b)
go = collections.Counter((x[0], x[2]) for x in o)
gn = collections.Counter((x[0], x[2]) for x in n)
vo = set((x[0], x[2], x[3]) for x in o)
bad = []
if set(go) != set(gn):
    bad.append("tests open on one file only: %d" % len(set(go) ^ set(gn)))
if any(gn[k] > go[k] for k in gn):
    bad.append("more open on the new file for %d tests" % sum(1 for k in gn if gn[k] > go[k]))
if any((x[0], x[2], x[3]) not in vo for x in n):
    bad.append("a value open on the new file that the old does not show")
doubles_old = sum(1 for k in go if go[k] > 1)
doubles_new = sum(1 for k in gn if gn[k] > 1)
if bad:
    print("LOOK BAD " + "; ".join(bad)); sys.exit(1)
print("LOOK ok; open on the old file %d (tests shown twice: %d), on the new %d (twice: %d)" % (len(o), doubles_old, len(n), doubles_new))
