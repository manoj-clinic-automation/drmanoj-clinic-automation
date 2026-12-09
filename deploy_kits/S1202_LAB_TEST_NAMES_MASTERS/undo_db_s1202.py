#!/usr/bin/env python3
"""undo_db_s1202.py <lab.db> <reader lock file> [<reader backup> <reader file>] -- S1202's database undo (and, given the
two paths, the reader file put back from its backup inside the SAME lock, so no pass runs between the two): bill_tests rebuilt WITHOUT the booked column
(the S1193 reader inserts five values and would fail on a sixth column) and the setting booked_rule removed -- under
the reader's own lock, so no pass runs meanwhile. Every other column and row is kept as it is. Prints one line."""
import fcntl
import shutil
import sqlite3
import sys

DB, LOCK = sys.argv[1], sys.argv[2]
lk = open(LOCK, "a")
fcntl.flock(lk, fcntl.LOCK_EX)                          # waits for a running reader pass
if len(sys.argv) > 4:
    shutil.copy2(sys.argv[3], sys.argv[4])
    print("lab_reader.py put back from %s" % sys.argv[3])
c = sqlite3.connect(DB, timeout=120, isolation_level=None)
cols = [r[1] for r in c.execute("PRAGMA table_info(bill_tests)")]
if "booked" not in cols:
    print("bill_tests has no booked column -- nothing to undo in lab.db")
    sys.exit(0)
n0 = c.execute("SELECT COUNT(*) FROM bill_tests").fetchone()[0]
c.execute("BEGIN IMMEDIATE")
c.execute("DROP TABLE IF EXISTS bill_tests_s1202u")
c.execute("CREATE TABLE bill_tests_s1202u (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT,"
          " PRIMARY KEY (source, refno, code))")
c.execute("INSERT INTO bill_tests_s1202u (source, refno, code, reported, asof) SELECT source, refno, code, reported, asof FROM bill_tests")
c.execute("DROP TABLE bill_tests")
c.execute("ALTER TABLE bill_tests_s1202u RENAME TO bill_tests")
c.execute("DELETE FROM settings WHERE k='booked_rule'")
n1 = c.execute("SELECT COUNT(*) FROM bill_tests").fetchone()[0]
if n1 != n0:
    c.execute("ROLLBACK")
    print("!! bill_tests rows %d -> %d -- rolled back, nothing changed" % (n0, n1))
    sys.exit(1)
c.execute("COMMIT")
print("lab.db: bill_tests back to five columns (%d rows kept); booked_rule removed" % n1)
