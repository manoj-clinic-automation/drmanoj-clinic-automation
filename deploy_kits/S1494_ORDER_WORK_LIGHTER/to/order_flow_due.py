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


_S1494 = {"dues": [], "fault": False}                         # S1494: the order lines' due times of this run . a part failed (not "done")


def calc(con, now=None):
    """-> {duty: dict(n, since, ids)} from groups(). Raises on a fault (write() keeps the old rows then)."""
    import order_flow as OF                                   # noqa: PLC0415 -- beside this file
    now = now or dt.datetime.now()
    rf = con.row_factory
    try:
        G = OF.groups(con, now, with_bills=False)
    finally:
        con.row_factory = rf
    _S1494["dues"] = [r["due_at"] for rows in G.values() if isinstance(rows, list) for r in rows
                      if isinstance(r, dict) and isinstance(r.get("due_at"), dt.datetime)]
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
        _S1494["fault"] = True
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
        _S1494["fault"] = True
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
        _S1494["fault"] = True
    return out
# ---- S1179 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1494_ORDER_WORK_LIGHTER (19-Dec-2026, Sanjeevni session 718; his 17:37) ------------------------------------------------------------
#  Every five minutes all four counts were made again, and the order engine run for every dealer with a short line, though nothing had
#  changed. Now the run first asks work_seen whether anything it reads has changed since its last finished run; if not, it stops there (the
#  rows stand, only their time is set). It always works when: anything changed . an order line's due time has passed . half an hour has gone
#  . the day turned . the last run was not finished . the question itself cannot be answered.
S1494_NAME = "order_flow_due"
S1494_MAX_MIN = 30
S1494_FIN = ("marg_hand_change", "marg_item_rename", "marg_item_rename_event", "med_name", "order_book_event", "order_book_line", "order_carry",
             "order_d1053_later", "order_flow_mark", "order_flow_rec", "order_flow_word", "order_holiday", "order_item_rule", "order_proposal",
             "order_s778_again", "order_s778_na", "order_scan_tie", "order_supplier_rule", "preturn", "preturn_line", "purchase_audit",
             "purchase_bill", "purchase_export", "purchase_line", "purchase_order", "purchase_order_line", "purchase_scan_alias",
             "purchase_scan_link", "purchase_scan_state", "purchase_vendor_alias", "purchase_vendor_contact", "s454_paper_missing",
             "s454_scan_answer", "s736_decision", "s749_confirm", "s849_answer", "s923_scan_word", "scan_rescan_ask", "setting", "stock_count",
             "stock_count_item", "stock_count_part", "stock_item_section", "stock_of_record", "stock_point", "stock_shelf_fix", "stock_snapshot",
             "stock_start_capture", "stock_voucher_entered", "stock_voucher_line", "stock_voucher_void", "supplier_msg")
S1494_SCANS = ("bills", "claude_reading", "scan_lie", "settings")
_write_before_s1494 = write


def s1494_scans_db():
    """The asset app's database, as purchase_app is given it: ASSETS_DB, else assetapp/assets.db beside finance."""
    return os.environ.get("ASSETS_DB") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assetapp", "assets.db")


def s1494_mark(db, now, memo=None):
    """Everything the run reads, as one mark; whether the order book is too old to be used is part of it. Raises when it cannot be read."""
    import work_seen as W                                     # noqa: PLC0415 -- beside this file
    memo = {} if memo is None else memo
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30)
    try:
        fin = W.finance(con, S1494_FIN, memo)
        r = con.execute("SELECT at FROM order_book_run ORDER BY id DESC LIMIT 1").fetchone()
        old = not r or (now - dt.datetime.fromisoformat(str(r[0])[:19])).total_seconds() > 9 * 3600
    finally:
        con.close()
    ac = sqlite3.connect("file:%s?mode=ro" % s1494_scans_db(), uri=True, timeout=10)
    try:
        scans = W.tables(ac, S1494_SCANS, memo, "assets")
    finally:
        ac.close()
    sp = W.spine(os.environ.get("SPINE_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "spine", "spine.db"), memo)
    return "%s|%s|%s|%s|%d" % (now.date().isoformat(), fin, scans, sp, int(old))


def write(db=DB, now=None):                                   # noqa: F811 -- S1494: nothing changed -> stop at once
    real, now = now, (now or dt.datetime.now())
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    W, mark = None, None
    try:
        import work_seen as W                                 # noqa: PLC0415 -- beside this file
        mark = s1494_mark(db, now)
        con = sqlite3.connect(db, timeout=30)
        try:
            was, until = W.load(con, S1494_NAME)
            if was == mark and until and stamp < until:
                with con:
                    con.execute("UPDATE order_flow_due SET at=?", (stamp,))
                return dict(at=stamp, same=True, **{r[0]: dict(n=r[1], since=r[2]) for r in con.execute("SELECT duty, n, since FROM order_flow_due ORDER BY duty")})
            W.forget(con, S1494_NAME)                         # until this run is finished, the next one works too
        finally:
            con.close()
    except Exception as e:                                    # noqa: BLE001 -- the question not answered: the whole run, as before
        print("S1494 not asked, the whole run: %r" % (e,), file=sys.stderr)
        mark = None
    _S1494.update(dues=[], fault=False)
    out = _write_before_s1494(db, real)
    if mark and not _S1494["fault"]:
        try:
            end = min([now + dt.timedelta(minutes=S1494_MAX_MIN)] + [d for d in _S1494["dues"] if d >= now])
            con = sqlite3.connect(db, timeout=30)
            try:
                W.save(con, S1494_NAME, mark, end.strftime("%Y-%m-%d %H:%M:%S"), stamp)
            finally:
                con.close()
        except Exception as e:                                # noqa: BLE001 -- not kept: the next run works in full
            print("S1494 not kept: %r" % (e,), file=sys.stderr)
    return out
# ---- S1494 end --------------------------------------------------------------------------------------------------------------------------

if __name__ == "__main__":                                   # S1161/S1162: last in the file, so the block above is bound when the cron runs it
    sys.exit(main(sys.argv))
