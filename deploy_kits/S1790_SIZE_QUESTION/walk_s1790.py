#!/usr/bin/env python3
"""walk_s1790.py <finance folder> <a COPY of finance.db> -- S1790 (F-2570) on made-up orders and bills put into the copy. RESULT n/n; the files before are the control (red)."""
import datetime as dt, os, shutil, sqlite3, sys, tempfile
R = os.path.abspath(sys.argv[1]); D = os.path.join(tempfile.mkdtemp(), "f.db"); shutil.copy(sys.argv[2], D)
sys.path.insert(0, R); os.chdir(R); sys.dont_write_bytecode = True
import order_d1053_msg as M, strength_check as SC
con = sqlite3.connect(D); con.row_factory = sqlite3.Row; bad = tot = 0
def ck(w, ok, x=""):
    global bad, tot
    tot += 1; bad += not ok; print("%s  %s%s" % ("ok  " if ok else "FAIL", w, "" if ok else " -- %s" % (x,)))
def copy(t, row, **new):
    r = dict(row); r.update(new)
    con.execute("INSERT INTO %s (%s) VALUES (%s)" % (t, ",".join(r), ",".join("?" * len(r))), list(r.values())); con.commit()
V, SN = con.execute("SELECT vendor, supplier_norm FROM purchase_order WHERE vendor LIKE 'YUVIKA%' AND supplier_norm IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
bsn = con.execute("SELECT sn FROM order_book_line WHERE vendor LIKE 'YUVIKA%' ORDER BY order_id DESC LIMIT 1").fetchone()[0]
con.execute("DELETE FROM purchase_order_line WHERE order_id IN (SELECT id FROM purchase_order WHERE supplier_norm=?)", (SN,)); con.execute("DELETE FROM order_book_line WHERE sn=?", (bsn,))
TIE = dict(con.execute("SELECT * FROM order_scan_tie LIMIT 1").fetchone()); PO = dict(con.execute("SELECT * FROM purchase_order WHERE order_src='s454' LIMIT 1").fetchone())
T = M._os().today(); day = lambda n: (T - dt.timedelta(days=n)).isoformat()
ML, LL = "HARD COLLAR ADJ M HOSPIK", "HARD COLLAR ADJ L HOSPIK"; READ = {}
M._reading = lambda s: READ[int(s)]; SC.SCAN_READER = lambda s: [n for n, _q in READ[int(s)]]
bk = {r[1] for r in con.execute("PRAGMA table_info(order_book_line)")}
def order(oid, ago, items):
    copy("purchase_order", PO, id=oid, vendor=V, supplier_norm=SN, created_at=day(ago) + "T15:00:00")
    for it, st, why, came, bill in items:
        con.execute("INSERT INTO purchase_order_line (order_id, item, packs, pack_size) VALUES (?,?,2,1)", (oid, it))
        r = dict(SAMPLE, line_id=con.execute("SELECT MAX(line_id) + 1 FROM (SELECT line_id FROM order_book_line UNION SELECT 9900000)").fetchone()[0], order_id=oid, item=it, vendor=V, sn=bsn, day=day(ago), state=st, reason=why, arrived_day=came, bill_no=bill, scan_id=None, drop_day=None)
        con.execute("INSERT INTO order_book_line (%s) VALUES (%s)" % (",".join(r), ",".join("?" * len(r))), list(r.values()))
    con.commit()
SAMPLE = dict(con.execute("SELECT * FROM order_book_line LIMIT 1").fetchone()); SAMPLE.pop("id", None)
def tie(oid, sid, lines):
    READ[sid] = lines; copy("order_scan_tie", TIE, order_id=oid, asset_bill_id=sid, scan_at=day(0) + "T10:00:00", tied_at=day(0) + "T10:05:00", how="scan", stamp="B-%d" % sid)
def extras(oid, sid): return [(g[0], g[2]) for g in M.judge_bill(con, oid, sid) if g[1] == "extra"]
con.execute("DELETE FROM strength_case"); con.execute("DELETE FROM order_scan_tie"); con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('strength.on','1')"); con.commit()
order(99001, 25, [(LL, "came", "came on an earlier bill", day(25), "Z1")])              # L: ordered long ago and come the same day
order(99002, 2, [(ML, "on_way", "", None, None)])
tie(99002, 99501, [(ML, 2), (LL, 2)])                                                # 18-Dec again: M as ordered, 2 L besides
A = lambda: [c for c in SC.scan(con, dry=True)["cases"] if c.startswith("A")]
ck("the ordered size in full and another besides: the other is asked by name, with its count", extras(99002, 99501) == [(LL, "2")], extras(99002, 99501))
ck("and no box check", SC.on(con) and A() == [], A())
con.execute("DELETE FROM order_scan_tie"); tie(99002, 99502, [(LL, 2)])
ck("another size in place of the ordered one: the box check, as before", len(A()) == 1 and "ordered M, scan L" in A()[0], A())
ck("and it is not asked a second time", extras(99002, 99502) == [], extras(99002, 99502))
con.execute("DELETE FROM order_scan_tie"); order(99003, 5, [(LL, "on_way", "", None, None)]); tie(99002, 99503, [(ML, 2), (LL, 2)])
ck("the other size still due from another order: nothing is asked", extras(99002, 99503) == [] and A() == [], (extras(99002, 99503), A()))
con.execute("DELETE FROM order_book_line WHERE order_id=99003"); con.commit()
ck("an order the book does not hold yet still explains it", extras(99002, 99503) == [], extras(99002, 99503))
con.execute("UPDATE order_scan_tie SET how='scan_made_order'"); con.execute("DELETE FROM purchase_order_line WHERE order_id=99003"); con.commit()
ck("an order written from the bill itself (a phone order): as before", extras(99002, 99503) == [], extras(99002, 99503))
print("RESULT %d/%d" % (tot - bad, tot)); sys.exit(1 if bad else 0)
