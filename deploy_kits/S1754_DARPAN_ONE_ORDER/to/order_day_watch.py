#!/usr/bin/env python3
# =============================================================================================================================
#  order_day_watch.py · kit S1102_ORDER_DAY_WATCH (06-Dec-2026, Sanjeevni session 618) · S617_BUILD_SEQUENCE item SJ-0 · F-1991
#
#  On Fri 04-Dec and Sat 05-Dec Darpan ordered by phone only: no Marg sheet, no order on the page, and nothing in the system said a
#  day had passed without an order (the system order is held since 03-Dec, D1240). This file is ONE reader of one question --
#  "is today an order day with nothing recorded?" -- and two uses of its answer:
#
#    state(con, day)  an order day = K-C's run of that day (order_kc_line, due = 1) holds lines, not a Sunday, not an order_holiday;
#                     recorded = a Marg order sheet taken that day (order_sheet.taken_at) OR an order made that day on the purchase
#                     order page (purchase_order, not cancelled, not made by a bill scan). Read only.
#    tick(con)        from orderwatch.at (17:00) on Mon-Sat, once a day (its own row in order_day_watch): an order day with nothing
#                     recorded -> one push to orderwatch.to (manoj in English, darpan in Hinglish); any other day -> a silent row.
#    box(con)         while the system order is held (sysorder.on = 0) and today is such a day: K-C's due list for Darpan's order
#                     tab, READ ONLY (no button, no door) -- a reminder, never an order.
#
#  The one road that WRITES an order is unchanged: Darpan's Marg sheet -> his OK -> reception's card "Order ho gaya" (order_via
#  'call'). This file writes nothing but its own table and its own settings. Switches: orderwatch.on (1) / orderwatch.box (1).
#  Run:  python3 order_day_watch.py tick | state [YYYY-MM-DD]      (FINANCE_DB, ORDER_PUSH_STUB, ORDER_DAY_WATCH_NOW for a walk)
# =============================================================================================================================
import datetime as dt
import json
import os
import sqlite3
import sys

KIT_S1102 = "S1102_ORDER_DAY_WATCH"
HERE = os.path.dirname(os.path.abspath(__file__))
PORTAL_DIR = os.environ.get("RING_PORTAL_DIR", "/root/portal")

SETTINGS = {
    "orderwatch.on": ("1", "S1102: the 17:00 'no order recorded today' push on an order day (1) / nothing (0)"),
    "orderwatch.to": ("manoj,darpan", "S1102: who gets the 'no order recorded' push (logins, comma separated)"),
    "orderwatch.at": ("17:00", "S1102: the push goes at the first tick at or after this time (HH:MM, IST)"),
    "orderwatch.box": ("1", "S1102: K-C's due list shown read-only on Darpan's order tab while the system order is held (1) / not (0)"),
}
DDL = (
    "CREATE TABLE IF NOT EXISTS order_day_watch (day TEXT PRIMARY KEY, at TEXT NOT NULL, state TEXT NOT NULL, kc_due INTEGER,"
    " n_dealers INTEGER, sheets INTEGER, orders INTEGER, text TEXT, sent TEXT)",
)
WEEKDAY = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def now():
    v = os.environ.get("ORDER_DAY_WATCH_NOW", "")           # a walk's clock: YYYY-MM-DDTHH:MM
    if v:
        return dt.datetime.strptime(v[:16], "%Y-%m-%dT%H:%M")
    return dt.datetime.now()


def now_iso():
    return now().strftime("%Y-%m-%dT%H:%M:%S")


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone() is not None


def setting(con, key):
    d = SETTINGS[key][0] if key in SETTINGS else ""
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return d
    return d if (r is None or r[0] in (None, "")) else str(r[0])


def ensure(con):
    for s in DDL:
        con.execute(s)
    if _has(con, "setting"):
        for k, (v, note) in SETTINGS.items():
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))


def _ddmm(day):
    d = dt.date.fromisoformat(day)
    return "%s %s" % (WEEKDAY[d.weekday()], d.strftime("%d-%b"))


def kc_lines(con, day):
    """K-C's due lines of the day, grouped by dealer (read only)."""
    if not _has(con, "order_kc_line"):
        return []
    by = {}
    for v, item, qty, unit in con.execute(
            "SELECT COALESCE(NULLIF(vendor,''), supplier_norm), item, qty, unit FROM order_kc_line WHERE day=? AND due=1 "
            "ORDER BY 1, item", (day,)):
        q = ("%g" % qty) if qty is not None else ""
        by.setdefault(v, []).append(dict(item=item, qty=q, unit=unit or ""))
    return [dict(vendor=v, lines=ls) for v, ls in by.items()]


def state(con, day=None):
    """The one answer: is `day` an order day, and is anything recorded for it? Read only."""
    day = day or now().date().isoformat()
    d = dt.date.fromisoformat(day)
    out = dict(day=day, order_day=False, recorded=False, why="", kc_due=0, n_dealers=0, sheets=0, orders=0)
    out["sheets"] = (con.execute("SELECT COUNT(*) FROM order_sheet WHERE substr(taken_at,1,10)=?", (day,)).fetchone()[0]
                     if _has(con, "order_sheet") else 0)
    out["orders"] = (con.execute("SELECT COUNT(*) FROM purchase_order WHERE substr(created_at,1,10)=? AND status<>'cancelled' "
                                 "AND COALESCE(order_via,'')<>'scan'", (day,)).fetchone()[0]
                     if _has(con, "purchase_order") else 0)
    out["recorded"] = bool(out["sheets"] or out["orders"])
    if d.weekday() == 6:
        out["why"] = "Sunday"
        return out
    if _has(con, "order_holiday") and con.execute("SELECT 1 FROM order_holiday WHERE day=?", (day,)).fetchone():
        out["why"] = "order holiday"
        return out
    if _has(con, "order_one_skip") and con.execute("SELECT 1 FROM order_one_skip WHERE day=? AND undone_at IS NULL", (day,)).fetchone():
        out["why"] = "no order today -- said by Darpan or the owner (S1754)"
        return out
    if not (_has(con, "order_kc_run") and con.execute("SELECT 1 FROM order_kc_run WHERE day=?", (day,)).fetchone()):
        out["why"] = "no K-C run that day"
        return out
    ks = kc_lines(con, day)
    out["kc_due"] = sum(len(k["lines"]) for k in ks)
    out["n_dealers"] = len(ks)
    if not out["kc_due"]:
        out["why"] = "nothing due on K-C's list"
        return out
    out["order_day"] = True
    out["why"] = "recorded" if out["recorded"] else "nothing recorded"
    return out


def texts(st):
    n, k, when = st["kc_due"], st["n_dealers"], _ddmm(st["day"])
    en = ("No medicine order recorded today (%s). The system's list had %d medicine%s due from %d dealer%s. If Darpan ordered by "
          "phone, his Marg sheet and reception's 'Order ho gaya' put it on the record." % (when, n, "" if n == 1 else "s", k, "" if k == 1 else "s"))
    hi = ("Aaj ka order record nahi hua (%s) — system ke hisaab se %d dawa (%d dealer) due hain. Phone se order kiya ho to Marg sheet "
          "banaiye; reception card par 'Order ho gaya' dabaye." % (when, n, k))
    return en, hi


def _push(user, payload):
    stub = os.environ.get("ORDER_PUSH_STUB", "")
    if stub:
        with open(stub, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(user=user, payload=payload), ensure_ascii=False) + "\n")
        return 1, 0
    if PORTAL_DIR not in sys.path:
        sys.path.insert(0, PORTAL_DIR)
    import ring_common as rc                                  # noqa: PLC0415
    return rc.push_user(user, payload)


def tick(con, force=False):
    """Once a day from orderwatch.at, Mon-Sat: tell him and Darpan when an order day has nothing recorded; else a silent row."""
    ensure(con)
    con.commit()
    t = now()
    day = t.date().isoformat()
    if setting(con, "orderwatch.on") != "1":
        return dict(ok=True, off=True)
    hm = setting(con, "orderwatch.at")
    try:
        h, m = (int(x) for x in hm.split(":"))
    except ValueError:
        h, m = 17, 0
    if not force and (t.hour, t.minute) < (h, m):
        return dict(ok=True, silent=True, why="not yet")
    if con.execute("SELECT 1 FROM order_day_watch WHERE day=?", (day,)).fetchone():
        return dict(ok=True, already=True, day=day)
    st = state(con, day)
    if not st["order_day"] or st["recorded"]:
        con.execute("INSERT OR IGNORE INTO order_day_watch (day, at, state, kc_due, n_dealers, sheets, orders, text, sent) "
                    "VALUES (?,?,?,?,?,?,?,?,?)", (day, now_iso(), "silent: " + st["why"], st["kc_due"], st["n_dealers"],
                                                   st["sheets"], st["orders"], "", "{}"))
        con.commit()
        return dict(ok=True, silent=True, why=st["why"], day=day)
    en, hi = texts(st)
    to = [x.strip().lower() for x in setting(con, "orderwatch.to").split(",") if x.strip()]
    sent = {}
    for u in to:
        body, url = (hi, "/finance/darpan/kal#order") if u == "darpan" else (en, "/finance/porders")
        payload = dict(kind="order", title="Purchase orders" if u != "darpan" else "Aaj ka order", body=body, url=url, tag="s1102",
                       ttl=4 * 3600, renotify=True, ts=int(dt.datetime.now().timestamp() * 1000))
        try:
            s, f = _push(u, payload)
            sent[u] = dict(sent=s, failed=f)
        except Exception as e:                                # noqa: BLE001
            sent[u] = dict(sent=0, failed=1, error=type(e).__name__)
    con.execute("INSERT OR IGNORE INTO order_day_watch (day, at, state, kc_due, n_dealers, sheets, orders, text, sent) "
                "VALUES (?,?,?,?,?,?,?,?,?)", (day, now_iso(), "told", st["kc_due"], st["n_dealers"], st["sheets"], st["orders"],
                                               en, json.dumps(sent)))
    con.commit()
    return dict(ok=True, told=True, day=day, kc_due=st["kc_due"], n_dealers=st["n_dealers"], sent=sent)


def box(con):
    """Darpan's order tab: K-C's due list, read only, while the system order is held and today has nothing recorded. None = no box."""
    if setting(con, "orderwatch.box") != "1":
        return None
    try:
        if str(con.execute("SELECT value FROM setting WHERE key='sysorder.on'").fetchone()[0]) != "0":
            return None
    except (sqlite3.Error, TypeError):
        return None
    st = state(con)
    if not st["order_day"] or st["recorded"]:
        return None
    return dict(day=st["day"], when=_ddmm(st["day"]), n=st["kc_due"], n_dealers=st["n_dealers"], dealers=kc_lines(con, st["day"]))


def main(argv):
    dbp = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
    con = sqlite3.connect(dbp, timeout=60)
    try:
        cmd = argv[1] if len(argv) > 1 else "tick"
        if cmd == "tick":
            r = tick(con)
            print("%s S1102 tick: %s" % (now_iso(), json.dumps(r, ensure_ascii=False)))
        elif cmd == "state":
            st = state(con, argv[2] if len(argv) > 2 else None)
            print(json.dumps(st, ensure_ascii=False))
        else:
            print("usage: order_day_watch.py tick | state [YYYY-MM-DD]")
            return 2
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
