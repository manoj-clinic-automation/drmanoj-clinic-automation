#!/usr/bin/env python3
"""otl_tables_s1582.py save|back|made <finance.db> <keep file> [<finance dir>] -- S1582_OT_BRANDS (the parent, S765, 24-Dec-2026).
  save : the OT library's tables (otl_*, schema and rows) copied out of finance.db into <keep file>, read back; prints 'SAVED <tables> <rows>'.
  back : the otl_* tables of finance.db put back exactly as <keep file> holds them, in one step (the undo; his library edits since are lost, said);
         prints 'BACK <tables> <rows>'.
  made : the change of S1582 made once through <finance dir>/ot_library.py (as the first opening would); prints 'MADE v<version> merged <n>'.
Nothing outside otl_* is read for writing or touched."""
import os, sqlite3, sys
mode, db, keep = sys.argv[1], sys.argv[2], sys.argv[3]
def otl(c, kind):
    return [(n, s) for n, s in c.execute("SELECT name, sql FROM sqlite_master WHERE type=? AND name LIKE 'otl\\_%' ESCAPE '\\' AND sql IS NOT NULL ORDER BY name", (kind,))]
def count(c):
    return sum(c.execute('SELECT count(*) FROM "%s"' % n).fetchone()[0] for n, _ in otl(c, "table"))
def copy(a, b):
    for n, s in otl(a, "table"):
        b.execute(s); cur = a.execute('SELECT * FROM "%s"' % n); k = len(cur.description)
        b.executemany('INSERT INTO "%s" VALUES (%s)' % (n, ",".join("?" * k)), cur.fetchall())
    for n, s in otl(a, "index"):
        b.execute(s)
if mode == "save":
    if os.path.exists(keep):
        os.rename(keep, keep + ".older")
    a = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30); b = sqlite3.connect(keep)
    copy(a, b); b.commit(); os.chmod(keep, 0o600)
    t = len(otl(a, "table")); r = count(a)
    if t == 0 or (len(otl(b, "table")), count(b)) != (t, r):
        print("NOT SAVED"); sys.exit(1)
    print("SAVED %d %d" % (t, r))
elif mode == "back":
    k = sqlite3.connect("file:%s?mode=ro" % keep, uri=True); t, r = len(otl(k, "table")), count(k)
    if t == 0:
        print("THE KEEP FILE HOLDS NOTHING"); sys.exit(1)
    a = sqlite3.connect(db, timeout=60); a.isolation_level = None
    a.execute("BEGIN IMMEDIATE")
    try:
        for n, _ in otl(a, "index"):
            a.execute('DROP INDEX IF EXISTS "%s"' % n)
        for n, _ in otl(a, "table"):
            a.execute('DROP TABLE "%s"' % n)
        copy(k, a)
        if (len(otl(a, "table")), count(a)) != (t, r):
            raise RuntimeError("read back differs")
        a.execute("COMMIT")
    except Exception as ex:
        a.execute("ROLLBACK"); print("NOT BACK %r" % ex); sys.exit(1)
    print("BACK %d %d" % (t, r))
elif mode == "made":
    sys.path.insert(0, sys.argv[4]); import ot_library as L
    c = sqlite3.connect(db, timeout=60); L.ensure(c)
    v2 = L.one(c, "SELECT value FROM otl_meta WHERE key='v2'")
    if not v2:
        print("NOT MADE"); sys.exit(1)
    print("MADE v%d merged %d" % (L.version(c), c.execute("SELECT count(*) FROM otl_merge").fetchone()[0]))
