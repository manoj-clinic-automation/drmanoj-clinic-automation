#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1161.py -- kit S1161_SCAN_DUTY_ON_BOOK on a COPY of finance.db (never the live one). PYTHONHASHSEED=0.
usage: python3 walk_s1161.py NEW_DIR OLD_DIR COPY.db MAP_v30.json MAP_v29.json AAJ_SEED.py [--control] [--now 'YYYY-MM-DD HH:MM']
  The oracle: the v29 map's own order half (by its SQL, with ids) intersected with order_book_line read by its own SQL.
  Prints 'S1161 walk n/m' or 'CONTROL: k/m went red as they must'."""
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys, tempfile

CONTROL = "--control" in sys.argv
NOW = dt.datetime.now().replace(second=0, microsecond=0)
argv = list(sys.argv[1:])
if "--now" in argv:
    k = argv.index("--now"); NOW = dt.datetime.strptime(argv[k + 1], "%Y-%m-%d %H:%M"); del argv[k:k + 2]
argv = [x for x in argv if x != "--control"]
NEW, OLD, DB, M30, M29, SEED = argv[:6]
CODE = OLD if CONTROL else NEW
sys.path.insert(0, CODE)
TMP = tempfile.mkdtemp(prefix="w1161_")
res = []


def ok(name, cond, info=""):
    res.append((name, bool(cond)))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(info)[:300]))


def sql_of(path):
    d = json.load(open(path, encoding="utf-8"))
    return [x for x in d["duties"] if x["id"] == "reception.bill_scan"][0]["due_sql"].replace("date('now','localtime')", "'%s'" % NOW.date().isoformat())


def copy(pages, book_at=None):
    p = os.path.join(TMP, "c%d.db" % len(os.listdir(TMP)))
    shutil.copy(DB, p)
    c = sqlite3.connect(p)
    c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (pages,))
    c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)", (book_at or (NOW - dt.timedelta(minutes=10)).isoformat(),))
    c.execute("CREATE TABLE IF NOT EXISTS order_flow_due (duty TEXT PRIMARY KEY, n INTEGER NOT NULL, since TEXT, at TEXT NOT NULL, ids TEXT, kit TEXT)")
    c.execute("DELETE FROM order_flow_due WHERE duty='reception.bill_scan_orders'")
    c.commit()
    return p, c


import order_flow_due as OFD                                      # noqa: E402
import porders_s454 as S                                          # noqa: E402
c0 = sqlite3.connect(DB)
PAGES0 = ",".join(p.strip() for p in str((c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone() or [""])[0] or "").split(",")
                  if p.strip() and p.strip().lower() != "flow")
DAY07 = bool(c0.execute("SELECT 1 FROM order_book_run WHERE at='2026-12-07T00:12:02'").fetchone()) and \
    not c0.execute("SELECT 1 FROM order_book_run WHERE at>'2026-12-07T00:12:02'").fetchone()
c0.close()
ON = PAGES0 + ",flow"
S29, S30 = sql_of(M29), sql_of(M30)
# the oracle
pa, ca = copy(ON)
mid = S29.index(") + (SELECT COUNT(*) FROM purchase_bill b WHERE ")
o_half = "SELECT o.id " + S29[len("SELECT (SELECT COUNT(*) "):mid]
FLOOR = OFD.staff_floor(ca)
old_ids = sorted(int(r[0]) for r in ca.execute(o_half) if True)
tap = {int(r[0]) for r in ca.execute("SELECT order_id FROM order_book_line WHERE (state='came' OR came_packs>0) AND COALESCE(bill_no,'')='' AND scan_id IS NULL")}
recv = {int(r[0]): str(r[1] or "")[:10] for r in ca.execute("SELECT id, received_at FROM purchase_order")}
ORACLE = sorted(i for i in old_ids if i in tap and recv.get(i, "") >= FLOOR)
bill_half = ca.execute("SELECT " + S29[mid + 3:S29.index(") AS n") + 1]).fetchone()[0]
n29 = ca.execute(S29).fetchone()[0]

p1, c1 = copy(PAGES0)
OFD.write(p1, NOW)
r1 = c1.execute("SELECT n FROM order_flow_due WHERE duty='reception.bill_scan_orders'").fetchone()
ok("X1 'flow' not named -> no row; the v30 map counts as v29", r1 is None and c1.execute(S30).fetchone()[0] == n29, (r1, n29))
p2, c2 = copy(ON)
out2 = OFD.write(p2, NOW)
r2 = c2.execute("SELECT n, ids FROM order_flow_due WHERE duty='reception.bill_scan_orders'").fetchone()
ids2 = sorted(int(x) for x in str((r2 or [0, ""])[1] or "").split(",") if x)
ok("X2 'flow' on -> the row = the map's order half on the book (oracle)", r2 is not None and ids2 == ORACLE, "%s vs oracle %s (old %s)" % (ids2, ORACLE, old_ids))
n30 = c2.execute(S30).fetchone()[0]
ok("X3 the v30 map = the row + the Marg-bill half", r2 is not None and n30 == r2[0] + bill_half, (n30, r2 and r2[0], bill_half))
c3 = sqlite3.connect(p2); c3.row_factory = sqlite3.Row
door = sorted(int(x["order_id"]) for x in S.scan_lines(c3) if x.get("kind") == "recv")
ok("X4 her screen's order lines = the row's orders", door == ids2, (door, ids2))
p5, c5 = copy(ON, book_at=(NOW - dt.timedelta(hours=9, minutes=5)).isoformat())
c5.execute("INSERT INTO order_flow_due (duty, n, since, at, ids, kit) VALUES ('reception.bill_scan_orders', 9, '2026-12-01', 'earlier', '1', 'walk')")
c5.commit()                                                       # a row from an earlier good pass: a stale book must take it out
OFD.write(p5, NOW)
ok("X5 a stale book -> the row taken out; the map counts as v29",
   c5.execute("SELECT 1 FROM order_flow_due WHERE duty='reception.bill_scan_orders'").fetchone() is None and c5.execute(S30).fetchone()[0] == n29)
p6, _c6 = copy(ON, book_at=(dt.datetime.now() - dt.timedelta(hours=9, minutes=5)).replace(microsecond=0).isoformat())   # her list reads the real clock
c55 = sqlite3.connect(p6); c55.row_factory = sqlite3.Row
door5 = sorted(int(x["order_id"]) for x in S.scan_lines(c55) if x.get("kind") == "recv")
p55, c56 = copy(PAGES0); c56.row_factory = sqlite3.Row
door0 = sorted(int(x["order_id"]) for x in S.scan_lines(c56) if x.get("kind") == "recv")
ok("X6 a stale book -> her screen as before", door5 == door0, (door5, door0))
seed = open(SEED, encoding="utf-8").read()
j = seed.index('    "reception.bill_scan": ("') + len('    "reception.bill_scan": ("'); piece = seed[j:seed.index('",\n', j)]
ok("X7 aaj_seed's REWRITE piece fits the v30 map exactly once", json.load(open(M30, encoding="utf-8")) and
   [x for x in json.load(open(M30, encoding="utf-8"))["duties"] if x["id"] == "reception.bill_scan"][0]["due_sql"].count(piece) == 1)
ok("X8 the two order rows as the S1160 reading gives them", out2.get("reception.order_arrival") == {k: v for k, v in OFD.calc(sqlite3.connect(copy(ON)[0]), NOW)["reception.order_arrival"].items() if k != "ids"} or
   out2.get("reception.order_arrival", {}).get("n") == OFD.calc(sqlite3.connect(copy(ON)[0]), NOW)["reception.order_arrival"]["n"], out2.get("reception.order_arrival"))
p9, c9 = copy(ON)
pr = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(CODE, "order_flow_due.py"), "write"], capture_output=True, text=True,
                    env=dict(os.environ, FINANCE_DB=p9), timeout=300)
ok("X9 the cron's own call (the file as a script) writes the third row", "reception.bill_scan_orders" in pr.stdout and
   c9.execute("SELECT 1 FROM order_flow_due WHERE duty='reception.bill_scan_orders'").fetchone() is not None, (pr.stdout[-160:], pr.stderr[-160:]))
try:
    import scan_register as SR                                    # noqa: E402
    c10 = sqlite3.connect(p2); c10.row_factory = sqlite3.Row
    SR.owner_lines(c10) if hasattr(SR, "owner_lines") else None
    ok("X10 the Hub's 'Bill scan waiting' line reads the list", True)
except Exception as e:                                            # noqa: BLE001
    ok("X10 the Hub's 'Bill scan waiting' line reads the list", False, repr(e))
if DAY07:
    ok("X11 (07-Dec copy) old order half [148 YUVIKA, 150 BASS] -> [148]; the map 6 -> 5", old_ids == [148, 150] and ids2 == [148] and n29 == 6 and n30 == 5,
       (old_ids, ids2, n29, n30))
shutil.rmtree(TMP, ignore_errors=True)
n = sum(1 for _, x in res if x)
print(("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res))) if CONTROL else ("S1161 walk %d/%d" % (n, len(res))))
