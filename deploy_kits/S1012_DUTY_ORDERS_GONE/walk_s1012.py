#!/usr/bin/env python3
"""walk_s1012.py -- S1012 (F-1686). On a COPY of finance.db (read into memory, never written): the duty map's two late-order
duties against order_track's own truth (late_orders + open_carries, S958's one not-needed rule), at many clock times.
usage: python walk_s1012.py <finance dir> <finance.db copy> <DUTY_MAP.json to test> [<aaj_seed.py dir>]   counts only."""
import datetime as dt, json, os, sqlite3, sys
FIN, DB, MAP = sys.argv[1:4]
sys.path.insert(0, FIN); os.environ["FINANCE_DB"] = DB
import order_track as OT                                            # noqa: E402
src = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
def mem():
    c = sqlite3.connect(":memory:"); src.backup(c); return c
m = json.load(open(MAP, encoding="utf-8"))
D = {d["id"]: d["due_sql"] for d in m["duties"] if d["id"] in ("reception.order_arrival", "shavez.order_followup")}
NOW = "datetime('now','localtime')"
res = []
def ok(name, cond, why=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -- " + str(why)[:300]))
def sql_at(con, did, now):
    s = D[did]; assert s.count(NOW) == 1
    r = con.execute(s.replace(NOW, "'%s'" % now.strftime("%Y-%m-%d %H:%M:%S"))).fetchone()
    return int(r[0] or 0), r[1]
def truth(con, now, carry):
    rf = con.row_factory
    try:
        late = OT.late_orders(con, now)
        car = OT.open_carries(con) if carry else []
    finally:
        con.row_factory = rf
    ds = [x["day"] for x in late] + [str(c.get("at") or "")[:10] for c in car]
    return len(late) + len(car), (min(ds) if ds else None)
con = mem()
times = []
d = dt.date(2026, 10, 13)
while d <= dt.date(2026, 11, 30):
    times += [dt.datetime.combine(d, dt.time(10, 0)), dt.datetime.combine(d, dt.time(19, 30))]
    d += dt.timedelta(days=1)
bad = {k: [] for k in D}
for t in times:
    for did, carry in (("reception.order_arrival", False), ("shavez.order_followup", True)):
        if carry and t.date() != dt.date(2026, 11, 30):
            continue                                                   # the carries are today's state only: their clock is now
        a, b = sql_at(con, did, t), truth(con, t, carry)
        if a != b:
            bad[did].append("%s sql %s py %s" % (t.strftime("%d-%m %H:%M"), a, b))
ok("W1 reception.order_arrival = order_track's late orders at %d clock times (count and since)" % len(times), not bad["reception.order_arrival"], bad["reception.order_arrival"][:4])
ok("W2 shavez.order_followup = late orders + open carries, now", not bad["shavez.order_followup"], bad["shavez.order_followup"][:4])
# W3 a line marked not needed takes its order off at once; his 'keep' (cleared) brings it back
c3 = mem(); t = dt.datetime(2026, 11, 30, 19, 30)
late = OT.late_orders(c3, t); c3.row_factory = None
if late:
    o = late[0]; lids = [r[0] for r in c3.execute("SELECT id FROM purchase_order_line WHERE order_id=?", (o["id"],))]
    n0 = sql_at(c3, "reception.order_arrival", t)[0]
    for lid in lids:
        cols = [r[1] for r in c3.execute("PRAGMA table_info(order_d1053_later)") if r[3] and r[4] is None and r[1] not in ("id", "kind", "ref")]
        c3.execute("INSERT INTO order_d1053_later(kind, ref%s) VALUES ('oline', ?%s)" % ("".join(", " + c for c in cols), ", 'walk'" * len(cols)), ("%d:%d" % (o["id"], lid),))
    n1 = sql_at(c3, "reception.order_arrival", t)[0]; p1 = truth(c3, t, False)[0]
    ok("W3 every line of a late order 'Abhi nahi chahiye' -> the order leaves the line (sql %d -> %d, order_track %d)" % (n0, n1, p1), n1 == n0 - 1 and n1 == p1)
else:
    ok("W3 (no late order on this copy to mark)", True)
# W4 the floor's own piece still fits (aaj_seed.REWRITE), and the floored SQL runs
if len(sys.argv) > 4:
    sys.path.insert(0, sys.argv[4]); import aaj_seed as SEED            # noqa: E402
    fits = all(D[k].count(SEED.REWRITE[k][0]) == 1 for k in D)
    ok("W4 aaj_seed.REWRITE's piece fits both duties exactly once", fits)
    c4 = mem()
    try:
        for k in D:
            c4.execute(D[k].replace(SEED.REWRITE[k][0], SEED.REWRITE[k][1].replace("{floor}", "2026-10-01"))).fetchone()
        ok("W4b the floored SQL runs", True)
    except sqlite3.Error as e:
        ok("W4b the floored SQL runs", False, e)
# W5 a missing not-needed table is an error (UNREAD), never a silent count
c5 = mem(); c5.execute("DROP TABLE order_d1053_later")
try:
    c5.execute(D["reception.order_arrival"]).fetchone(); ok("W5 no not-needed table -> the duty errors (UNREAD), never counts", False, "it counted")
except sqlite3.Error:
    ok("W5 no not-needed table -> the duty errors (UNREAD), never counts", True)
print("WALK S1012 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
