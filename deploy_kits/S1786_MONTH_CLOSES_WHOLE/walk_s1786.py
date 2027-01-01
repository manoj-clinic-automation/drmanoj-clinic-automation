#!/usr/bin/env python3
"""walk <folder with sanjeevni_revenue.py> <finance.db, its table shapes only, read-only> -- made-up sales: 0 = all green. The file before is the control (red)."""
import datetime as D, os, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
R, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, R)
import sanjeevni_revenue as V
bad = 0
def ck(w, ok):
    global bad
    bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", w))
src = sqlite3.connect("file:%s?mode=ro" % LIVE, uri=True)
def db():
    c = sqlite3.connect(os.path.join(tempfile.mkdtemp(), "w.db"), isolation_level=None)
    for n, q in src.execute("SELECT name, sql FROM sqlite_master WHERE type IN ('table','view') AND sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type"):
        try:
            c.execute(q)
        except sqlite3.Error:
            pass
    V.ensure(c); c.execute("PRAGMA ignore_check_constraints=ON"); c.execute("PRAGMA foreign_keys=OFF")
    return c
N = [0]
def put(c, table, v):
    for _i, n, t, nn, dv, pk in src.execute("PRAGMA table_info(%s)" % table):
        if nn and dv is None and not pk and n not in v:
            v[n] = N[0] if "INT" in (t or "").upper() else "x%d" % N[0]
    return c.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, ",".join(v), ",".join("?" * len(v))), list(v.values())).lastrowid
def sale(c, day, rs):
    N[0] += 1
    bill = "A%06d" % N[0]
    e = put(c, "day_entry", dict(business_date=day, unit="medical"))
    put(c, "sale_item", dict(day_entry_id=e, unit="medical", source_ref=bill, amount_p=rs * 100))
    put(c, "sale_line_item", dict(business_date=day, bill_no=bill, is_return=0, item_name="SAMPLE 10", pack="1*10", qty_raw="1:0", amount_p=rs * 100))
T = [D.datetime(2027, 1, 1, 2, 50)]
V.now_ist = lambda: T[0]
def night(c, *t):
    T[0] = D.datetime(*t); V.run(c, out=lambda s: None)
    return c.execute("SELECT state, upto FROM sanj_rev_month WHERE ym='2026-12'").fetchone(), c.execute("SELECT COUNT(*) FROM sanj_rev_line WHERE ym='2026-12'").fetchone()[0]
c = db()
sale(c, "2026-11-28", 100); sale(c, "2026-12-29", 100); sale(c, "2026-12-30", 200)
a = night(c, 2027, 1, 1, 2, 50)
ck("the night before the last day's report: December stays open", a[0][0] == "live" and a[0][1] == "2026-12-30")
ck("... and November, with a later sale known, is closed", c.execute("SELECT state FROM sanj_rev_month WHERE ym='2026-11'").fetchone()[0] == "frozen")
sale(c, "2026-12-31", 400)
a = night(c, 2027, 1, 2, 2, 50)
ck("the report of 31-Dec is in: December counts it", a == (("live", "2026-12-31"), 3))
sale(c, "2027-01-01", 50)
a = night(c, 2027, 1, 3, 2, 50)
ck("a sale of January is in: December is closed, whole, its lines kept once", a == (("frozen", "2026-12-31"), 3))
sale(c, "2026-12-15", 999)
ck("a closed month never moves", night(c, 2027, 1, 4, 2, 50) == (("frozen", "2026-12-31"), 3))
# a month closed too early, as December was
c = db(); sale(c, "2026-12-30", 200); night(c, 2027, 1, 1, 2, 50)
c.execute("UPDATE sanj_rev_month SET state='frozen', frozen_at='2027-01-01 02:50:03' WHERE ym='2026-12'"); c.execute("UPDATE sanj_rev_line SET state='frozen' WHERE ym='2026-12'")
ro = getattr(V, "reopen", lambda c, m: None)
ck("nothing new known: it stays closed", ro(c, "2026-12") is False)
sale(c, "2026-12-31", 400)
ck("31-Dec known: it is opened again and counts the day, no line twice", ro(c, "2026-12") is True and night(c, 2027, 1, 1, 13, 50) == (("live", "2026-12-31"), 2))
print("RESULT %d/7" % (7 - bad)); sys.exit(1 if bad else 0)
