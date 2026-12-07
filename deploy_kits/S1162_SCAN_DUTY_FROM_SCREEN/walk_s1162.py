#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1162.py -- kit S1162_SCAN_DUTY_FROM_SCREEN on a COPY of finance.db (never the live one). PYTHONHASHSEED=0.
usage: python3 walk_s1162.py NEW_DIR OLD_DIR COPY.db MAP_v31.json MAP_v30.json AAJ_SEED.py [--control]
  The claim: reception's duty 'Bill scan karna hai' = the lines her screen shows. Her screen is read on its own connection.
  Prints 'S1162 walk n/m' or 'CONTROL: k/m went red as they must'."""
import datetime as dt, hashlib, json, os, shutil, sqlite3, subprocess, sys, tempfile

CONTROL = "--control" in sys.argv
argv = [x for x in sys.argv[1:] if x != "--control"]
NEW, OLD, DB, M31, M30, SEED = argv[:6]
CODE = OLD if CONTROL else NEW
sys.path.insert(0, CODE)
NOW = dt.datetime.now().replace(microsecond=0)
TMP = tempfile.mkdtemp(prefix="w1162_")
res = []


def ok(name, cond, info=""):
    res.append((name, bool(cond)))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(info)[:300]))


def sql_of(path):
    return [x for x in json.load(open(path, encoding="utf-8"))["duties"] if x["id"] == "reception.bill_scan"][0]["due_sql"]


def copy():
    p = os.path.join(TMP, "c%d.db" % len(os.listdir(TMP)))
    shutil.copy(DB, p)
    c = sqlite3.connect(p)
    pg = str((c.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone() or [""])[0] or "")
    if "flow" not in [x.strip() for x in pg.split(",")]:
        c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (pg + ",flow",))
    c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)", ((NOW - dt.timedelta(minutes=10)).isoformat(),))
    c.execute("CREATE TABLE IF NOT EXISTS order_flow_due (duty TEXT PRIMARY KEY, n INTEGER NOT NULL, since TEXT, at TEXT NOT NULL, ids TEXT, kit TEXT)")
    c.execute("DELETE FROM order_flow_due WHERE duty IN ('reception.bill_scan_bills','reception.bill_scan_orders')")
    c.commit()
    return p, c


def screen(p):
    import porders_s454 as S                                      # noqa: PLC0415
    c = sqlite3.connect(p); c.row_factory = sqlite3.Row
    L = S.scan_lines(c)
    c.close()
    return L


import order_flow_due as OFD                                      # noqa: E402
S31, S30 = sql_of(M31), sql_of(M30)
p1, c1 = copy()
OFD.write(p1, NOW)
L1 = screen(p1)
marg = sorted(int(x["bill_id"]) for x in L1 if x.get("kind") == "marg")
row = c1.execute("SELECT n, since, ids FROM order_flow_due WHERE duty='reception.bill_scan_bills'").fetchone()
rid = sorted(int(x) for x in str((row or [0, 0, ""])[2] or "").split(",") if x)
ok("Y1 the row = her screen's Marg-bill lines", row is not None and rid == marg, (rid, marg))
n31, s31 = c1.execute(S31).fetchone()
ok("Y2 the duty (map v31) = every line her screen shows", n31 == len(L1), (n31, len(L1)))
md = min([str(x.get("date") or "")[:10] for x in L1 if x.get("kind") == "marg"] or [None])
ok("Y3 since = her screen's oldest bill", row is not None and s31 == md, (s31, md))
p4, c4 = copy()
ok("Y4 no row -> v31 counts as v30 (n and since)", c4.execute(S31).fetchone() == c4.execute(S30).fetchone(), (c4.execute(S31).fetchone(), c4.execute(S30).fetchone()))
p5, c5 = copy()
c5.execute("INSERT INTO order_flow_due (duty, n, since, at, ids, kit) VALUES ('reception.bill_scan_bills', 9, '2026-12-01', 'earlier', '1', 'walk')"); c5.commit()
pr = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", "import sys; sys.path.insert(0, %r); sys.modules['porders_s454'] = None; import order_flow_due as Q; print(Q.write(%r))" % (CODE, p5)],
                    capture_output=True, text=True, timeout=300)
ok("Y5 her list not readable -> the row taken out (the old SQL counts)", c5.execute("SELECT 1 FROM order_flow_due WHERE duty='reception.bill_scan_bills'").fetchone() is None,
   (pr.stdout[-120:], pr.stderr[-160:]))
p6, c6 = copy()
pr = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(CODE, "order_flow_due.py"), "write"], capture_output=True, text=True,
                    env=dict(os.environ, FINANCE_DB=p6), timeout=300)
ok("Y6 the cron's own call (the file as a script) writes the row", "reception.bill_scan_bills" in pr.stdout and
   c6.execute("SELECT 1 FROM order_flow_due WHERE duty='reception.bill_scan_bills'").fetchone() is not None, (pr.stdout[-160:], pr.stderr[-160:]))
seed = open(SEED, encoding="utf-8").read()
j = seed.index('    "reception.bill_scan": ("') + len('    "reception.bill_scan": ("'); piece = seed[j:seed.index('",\n', j)]
ok("Y7 aaj_seed's REWRITE piece fits the v31 map exactly once", S31.count(piece) == 1)
if hasattr(OFD, "s1162_bills"):
    p8, _c8 = copy(); _c8.close()
    h0 = hashlib.md5(open(p8, "rb").read()).hexdigest()
    OFD.s1162_bills(p8)
    ok("Y8 reading her list writes nothing (read-only connection)", hashlib.md5(open(p8, "rb").read()).hexdigest() == h0)
else:
    ok("Y8 reading her list writes nothing (read-only connection)", False, "no s1162_bills")
c0 = sqlite3.connect(DB)
DAY07 = bool(c0.execute("SELECT 1 FROM order_book_run WHERE at='2026-12-07T00:12:02'").fetchone()) and \
    not c0.execute("SELECT 1 FROM order_book_run WHERE at>'2026-12-07T00:12:02'").fetchone()
if DAY07:
    ok("Y9 (07-Dec copy) RAVI's bill of 05-10 (559) not counted; the row [711,722,723,724]", rid == [711, 722, 723, 724] and 559 not in rid, rid)
shutil.rmtree(TMP, ignore_errors=True)
n = sum(1 for _, x in res if x)
print(("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res))) if CONTROL else ("S1162 walk %d/%d" % (n, len(res))))
