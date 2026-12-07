# -*- coding: utf-8 -*-
"""order_flow_due.py -- kit S1080_DUTY_FROM_FLOW (02-Dec-2026, Sanjeevni session 602) · F-1931 · his 'YES' 12:57 IST.

The two staff duties that follow purchase orders -- reception.order_arrival ("Order ka maal nahi aaya -- supplier ko call kijiye")
and shavez.order_followup ("Purchase orders ka haal") -- are counted from order_flow.groups(), THE one reading of the purchase flow
(the same reading his Purchase orders page, reception's strip and the console use), never from a second SQL of their own.

The duty map's due_sql is read on read-only connections and on copies (aaj_kaam, owner_console), so the count is written here into
ONE small table that the map's SQL reads:
    order_flow_due(duty TEXT PRIMARY KEY, n INTEGER, since TEXT, at TEXT, ids TEXT, kit TEXT)
  reception.order_arrival : the LATE orders (nothing came by the due day) -- the strip's only call row; since = the oldest order day.
  shavez.order_followup   : the late orders + the orders whose medicines came short / came less (a line short or part), once their
                            due day has passed -- arrived (not yet in Marg) or in Marg; out of stock / substitute wait for the
                            doctor's word and are not Shavez's to chase. since = the oldest such order day.
  Orders dated before the staff's floor (setting aaj.from, else 2026-10-01 -- aaj_kaam.staff_floor's rule) are never counted.

  python3 order_flow_due.py write   -> recompute both rows from groups() and write them (cron, every 5 minutes, 07-22 IST)
  python3 order_flow_due.py show    -> print the two rows as stored (read only)
  python3 order_flow_due.py calc    -> print what write would store, writing nothing but the table's creation (walks)
Fail-soft: any fault in groups() leaves the stored rows as they were and prints the fault (the cron log); nothing else is written.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1080_DUTY_FROM_FLOW"
VERSION = "1.0"
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
DUTIES = ("reception.order_arrival", "shavez.order_followup")
FLOOR_DEFAULT = "2026-10-01"
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DDL = ("CREATE TABLE IF NOT EXISTS order_flow_due (duty TEXT PRIMARY KEY, n INTEGER NOT NULL, since TEXT, at TEXT NOT NULL, "
       "ids TEXT, kit TEXT)")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def ensure(con):
    con.execute(DDL)


def staff_floor(con):
    """aaj_kaam.staff_floor's rule: the setting aaj.from when it is a date, else 01-Oct-2026."""
    try:
        r = con.execute("SELECT value FROM setting WHERE key='aaj.from'").fetchone()
    except sqlite3.Error:
        r = None
    v = str((r[0] if r else "") or "").strip()[:10]
    return v if DAY_RE.match(v) else FLOOR_DEFAULT


def _due_passed(r, now):
    d = r.get("due_at")
    return isinstance(d, dt.datetime) and now > d


def calc(con, now=None):
    """-> {duty: dict(n, since, ids)} from groups(). Raises on a fault (write() keeps the old rows then)."""
    import order_flow as OF                                   # noqa: PLC0415 -- beside this file
    now = now or dt.datetime.now()
    rf = con.row_factory
    try:
        G = OF.groups(con, now, with_bills=False)
    finally:
        con.row_factory = rf
    floor = staff_floor(con)
    keep = lambda r: str(r.get("day") or "") >= floor and r.get("id")      # noqa: E731
    late = [r for r in G["late"] if keep(r)]
    short = []
    for g in ("arr", "gap"):
        for r in G[g]:
            if keep(r) and _due_passed(r, now) and [l for l in (r.get("missing") or []) if l.get("state") in ("short", "part")]:
                short.append(r)
    def pack(rows):
        rows = sorted({int(r["id"]): r for r in rows}.values(), key=lambda r: (str(r["day"]), int(r["id"])))
        return dict(n=len(rows), since=(min(str(r["day"]) for r in rows) if rows else None), ids=[int(r["id"]) for r in rows])
    return {"reception.order_arrival": pack(late), "shavez.order_followup": pack(late + short)}


def write(db=DB, now=None):
    con = sqlite3.connect(db, timeout=30)
    try:
        ensure(con)
        con.commit()
        res = calc(con, now)
        at = (now or dt.datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
        with con:
            for duty in DUTIES:
                x = res[duty]
                con.execute("INSERT INTO order_flow_due (duty, n, since, at, ids, kit) VALUES (?,?,?,?,?,?) "
                            "ON CONFLICT(duty) DO UPDATE SET n=excluded.n, since=excluded.since, at=excluded.at, ids=excluded.ids, kit=excluded.kit",
                            (duty, int(x["n"]), x["since"], at, ",".join(str(i) for i in x["ids"]), KIT))
        return dict(at=at, **{d: dict(n=res[d]["n"], since=res[d]["since"]) for d in DUTIES})
    finally:
        con.close()


def show(db=DB):
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30)
    try:
        return [dict(duty=r[0], n=r[1], since=r[2], at=r[3]) for r in
                con.execute("SELECT duty, n, since, at FROM order_flow_due ORDER BY duty")]
    finally:
        con.close()


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "show"
    if cmd == "write":
        try:
            print(json.dumps(write()))
            return 0
        except Exception as e:                                # noqa: BLE001 -- the stored rows stay as they were
            print("%s write failed at %s: %r" % (KIT, dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), e))
            return 1
    if cmd == "calc":
        con = sqlite3.connect(DB, timeout=30)
        try:
            ensure(con)
            r = calc(con)
            print(json.dumps({d: dict(n=r[d]["n"], since=r[d]["since"]) for d in DUTIES}))
        finally:
            con.close()
        return 0
    if cmd == "show":
        print(json.dumps(show()))
        return 0
    print("usage: order_flow_due.py write|calc|show")
    return 2



# ---- S1161_SCAN_DUTY_ON_BOOK (07-Dec-2026, Sanjeevni session 644; SJ-6; his 'go' 09:34 IST) ----------------------------------------------
#  A third row, 'reception.bill_scan_orders': the ORDER half of reception.bill_scan from the order book (order_due_book.scan_due -- an order
#  asks for its paper only when its goods came on her tap alone). Written only while setting book.pages names 'flow'; otherwise, or on any
#  fault (a stale book), the row is DELETED -- the duty map's SQL then falls back to its own order half (DUTY_MAP v30: COALESCE(row, old)).
S1161_DUTY = "reception.bill_scan_orders"
S1161_KIT = "S1161_SCAN_DUTY_ON_BOOK"
_write_before_s1161 = write


def s1161_row(con, now):
    """-> dict(n, since, ids) written, or None (the row taken out). Raises only if the table cannot be written."""
    try:
        import order_due_book as _B                           # noqa: PLC0415 -- beside this file
        x = _B.scan_due(con, now) if _B.on(con) else None
    except Exception as e:                                    # noqa: BLE001 -- the map's own SQL counts then
        print("%s book scan count failed, the row taken out: %r" % (S1161_KIT, e), file=sys.stderr)
        x = None
    at = now.strftime("%Y-%m-%d %H:%M:%S")
    with con:
        if x is None:
            con.execute("DELETE FROM order_flow_due WHERE duty=?", (S1161_DUTY,))
        else:
            con.execute("INSERT INTO order_flow_due (duty, n, since, at, ids, kit) VALUES (?,?,?,?,?,?) "
                        "ON CONFLICT(duty) DO UPDATE SET n=excluded.n, since=excluded.since, at=excluded.at, ids=excluded.ids, kit=excluded.kit",
                        (S1161_DUTY, int(x["n"]), x["since"], at, ",".join(str(i) for i in x["ids"]), S1161_KIT))
    return x


def write(db=DB, now=None):                                   # noqa: F811 -- S1161: the two order rows as before, then the third
    out = _write_before_s1161(db, now)
    con = sqlite3.connect(db, timeout=30)
    try:
        ensure(con)
        x = s1161_row(con, now or dt.datetime.now())
        out[S1161_DUTY] = dict(n=x["n"], since=x["since"]) if x else None
    finally:
        con.close()
    return out
# ---- S1161 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1162_SCAN_DUTY_FROM_SCREEN (07-Dec-2026, Sanjeevni session 644; his 09:54 'do it now if possible') --------------------------------
#  reception.bill_scan's MARG-BILL half counted from her screen's own list: porders_s454.scan_lines (the counted months, kind 'marg') -- read
#  only -- so the bills of the owner-confirmed suppliers (S749: purchase.owner_confirm_suppliers, unless he asked for the
#  scan) and every other rule of her screen count exactly as she sees them. Read on a copy of the database in memory (her list's code
#  writes its setting defaults when it opens): the database file is never written by this read. Written as the row 'reception.bill_scan_bills'; the duty map
#  v31 reads it (COALESCE(the row, its old SQL) -- n and since). Any fault: the row DELETED, the map's own SQL counts as before.
S1162_DUTY = "reception.bill_scan_bills"
S1162_KIT = "S1162_SCAN_DUTY_FROM_SCREEN"
_write_before_s1162 = write


def s1162_bills(db):
    """-> dict(n, since, ids): her screen's Marg-bill lines, read on a copy in memory. Raises on any fault."""
    import porders_s454 as _S                                 # noqa: PLC0415 -- beside this file
    src = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30)
    mem = sqlite3.connect(":memory:")
    try:
        src.backup(mem)                                       # her list's code writes its defaults on open: it reads a copy in memory
    finally:
        src.close()
    mem.row_factory = sqlite3.Row
    try:
        L = [x for x in _S.scan_lines(mem) if x.get("kind") == "marg"]
    finally:
        mem.close()
    ids = sorted({int(x["bill_id"]) for x in L})
    ds = [str(x.get("date") or "")[:10] for x in L if x.get("date")]
    return dict(n=len(ids), since=(min(ds) if ds else None), ids=ids)


def write(db=DB, now=None):                                   # noqa: F811 -- S1162: the rows as before, then her screen's bill count
    out = _write_before_s1162(db, now)
    try:
        x = s1162_bills(db)
    except Exception as e:                                    # noqa: BLE001 -- the map's own SQL counts then
        print("%s her screen's bill list not read, the row taken out: %r" % (S1162_KIT, e), file=sys.stderr)
        x = None
    con = sqlite3.connect(db, timeout=30)
    try:
        ensure(con)
        at = (now or dt.datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
        with con:
            if x is None:
                con.execute("DELETE FROM order_flow_due WHERE duty=?", (S1162_DUTY,))
            else:
                con.execute("INSERT INTO order_flow_due (duty, n, since, at, ids, kit) VALUES (?,?,?,?,?,?) "
                            "ON CONFLICT(duty) DO UPDATE SET n=excluded.n, since=excluded.since, at=excluded.at, ids=excluded.ids, kit=excluded.kit",
                            (S1162_DUTY, int(x["n"]), x["since"], at, ",".join(str(i) for i in x["ids"]), S1162_KIT))
    finally:
        con.close()
    out[S1162_DUTY] = dict(n=x["n"], since=x["since"]) if x else None
    return out
# ---- S1162 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1179_SHORT_REORDER (07-Dec-2026, Sanjeevni session 652; S651_SHORT_SUPPLY_PLAN kit B, his "Mockup okay to build" 17:09 IST) -------
#  After the rows, every 5 minutes: order_short.run -- a medicine that came short on a Marg bill, its window over and not "not needed now",
#  ordered again by the system through order_s778_again (once per line, audited). Only when book.pages names 'short'; any fault: nothing.
S1179_KIT = "S1179_SHORT_REORDER"
_write_before_s1179 = write


def write(db=DB, now=None):                                   # noqa: F811 -- S1179: the rows as before, then the short re-orders
    out = _write_before_s1179(db, now)
    try:
        import order_short                                    # noqa: PLC0415 -- beside this file
        con = sqlite3.connect(db, timeout=30)
        try:
            out["short"] = len(order_short.run(con, now))
        finally:
            con.close()
    except Exception as e:                                    # noqa: BLE001
        print("%s the short re-order pass failed, nothing written: %r" % (S1179_KIT, e), file=sys.stderr)
    return out
# ---- S1179 end --------------------------------------------------------------------------------------------------------------------------

if __name__ == "__main__":                                   # S1161/S1162: last in the file, so the block above is bound when the cron runs it
    sys.exit(main(sys.argv))
