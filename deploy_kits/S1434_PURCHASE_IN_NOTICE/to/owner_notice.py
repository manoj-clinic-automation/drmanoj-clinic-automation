#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
owner_notice.py -- S702_OWNER_REPORT_NOTICES (03-Nov-2026, Sanjeevni session 380): the owner is told when the Marg work is DONE.

THE OWNER, 03-Nov-2026 09:43-10:10 IST: "how do I get notified for the reports when they are generated or they are missing ... and a
confirmation from the server that the reports have been correctly arrived there"; 10:04: "the Shavez exports are the ones which I need to
manually confirm from him daily. So I want them to appear as soon as his work is done. Amir comes and does his work, so I get that when he
does it. Same flow for Darpan's purchase orders ... Saturday work is exported on Sunday, and Amir also works on Sunday ... Don't make them
silent on Sundays."  10:10: "build it now".

WHAT IT SAYS, each message ONCE (table owner_notice, one row per key), every day of the week:
  pair:<day>             Morning reports ✓ -- the sale report and the closing stock of the due day both certified (the page's own judgement,
                         reports_tile.status -- read, never copied).
  valuation:<yyyy-mm>    Stock Valuation ✓ (1st-7th) -- and valuation_due:<day> each evening from owner_notice.valuation_hhmm until it comes.
  amir:<day>             Amir's work ✓ -- on an Amir day (his punch or his page): purchase item-wise, bill-wise and the Batch Stock (whole
                         store, the run has read it), with the batch fixes done / left; amir_missing:<day> at owner_notice.amir_missing_hhmm
                         when something of the three is not in.
  purchase_in:<period>:<day>    S1434: Purchase reports received ✓ -- the bill-wise and the item-wise purchase report of one period reached the
                         server, whoever exported them and on whatever day: the period, the bills, the total.  Once per period and day.
                         purchase_half:...  one of the pair came and the other did not within 45 minutes;  purchase_refused:<at>  the
                         medical PC refused a purchase report and no readable one came with it.
  sheet:<id>             Darpan's order sheet ✓ -- every sheet the server took (order_sheet), with its suppliers and medicines;
  sheet_refused:<at>     ... or refused, with the reason.
  list_soon / list_due   his own three lists (salt, category, item): at owner_notice.lists_hhmm, owner_notice.lists_days_before days before
                         the due day and on the due day (the due day = the last list + its limit, reports_tile.owner_lists);
  list_overdue:<day>     ... overdue: on the install's day and then once a week until it comes;
  list_in:<md5>          ... and a confirmation when one arrives: checked by the spine's certified reader (or failed / refused).
  phone:<last ask>       F-1089: the reception phone has not asked the server for owner_notice.phone_quiet_min minutes inside the working
                         window (09:00-20:00; Sunday 09:00-14:00) -- once per silence; phone_refused:<day> when it asks and is refused.
  After 21:00 the pair of TODAY is looked for too, so an evening export is said that evening, not at midnight.
  hand:<found at>        S706 (D828): Marg's stock changed with no sale, bill or voucher (marg_hand_change.py) -- the item, the days and the
                         quantities shifted; one message per finding run, between owner_notice.hand_from and hand_to; the link opens his
                         Expiry watch, whose top section holds the list.
  medical_off:<last>     S722 (F-1134): nothing from the medical PC for owner_notice.medical_quiet_min minutes inside its working window
                         (09:00-20:00; Sunday 09:00-14:00) after it was heard that day -- its pusher's beat every 5 minutes, as the
                         Marg door records it in /root/marg_ingest/medical_seen.json; a PC not heard at all today is said at
                         owner_notice.medical_first_by (11:00: it is usually switched on 09:15-10:50).  Once per silence.  Nothing is
                         said before its first beat (the door writes the note for a beat only).
  medical_back:<last>    ... and when it is heard again: once nothing is waiting on it, or owner_notice.medical_back_wait_min after its
                         first beat back, with the reports it pushed since the silence began.
Nothing that happened before the install (owner_notice.since) is announced.

WHERE IT GOES: the clinic app (Web Push) on every device the owner's login allowed (owner_notice.to, default "manoj"; tapping opens his
command console); when none of them has a device, the same private ntfy topic the morning-report alarms use.  A message that could not go is
tried at the next tick, at most MAX_TRIES times, and never after a day.

NO WALK CAN REACH A PHONE: a message leaves only when the connection's main database IS the live one and no stub is set
(OWNER_NOTICE_STUB=<file> appends the message there; ORDER_PUSH_STUB / ORDER_PUSH_NONE send nothing).

    /root/wa/venv/bin/python3 -B owner_notice.py tick              (cron, every 5 minutes)
    /root/wa/venv/bin/python3 -B owner_notice.py test              (one test message -- the install's proof of the road)
    /root/wa/venv/bin/python3 -B owner_notice.py show              (the last 15 rows)
    /root/wa/venv/bin/python3 -B owner_notice.py collect [--now 2026-11-03T10:30]   (what it WOULD say now; writes nothing)

OFF: /root/finance/_off/ALL_OFF or /root/finance/_off/OWNER_NOTICE_OFF (a file), or the setting owner_notice.on = off.
WRITES ONLY owner_notice and its setting rows -- and (S756, through scan_register.s756_queue) the dealer summary reminders in
supplier_msg (kind 'summary') and s756_day.  Reads finance.db, the page's judgement and the order sheets.
"""
import datetime as dt
import json
import os
import sqlite3
import sys

KIT = "S702_OWNER_REPORT_NOTICES"           # S722_ALARMS_REACH_OWNER adds the medical PC's silence and return (F-1134)
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
LIVE_DB = "/root/finance/finance.db"
OFF_DIR = os.environ.get("FINANCE_OFF_DIR", "/root/finance/_off")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CONSOLE_URL = "/finance/console"
HAND_URL = "/finance/sanjeevni/expiry"                           # S706: a hand-change message opens the Expiry watch (its top section)
WATCH_URL = "/finance/sanjeevni/marg-watch"                      # S1434: a purchase-report message opens the Marg watch ('Purchase list')
SEEN_FILE = os.environ.get("S722_SEEN_FILE", "/root/marg_ingest/medical_seen.json")   # S722: written by the Marg door only
REPORT_NAMES = {"SALE_BILLWISE": "Sale report", "STOCK_CLOSING": "Closing stock", "PURCHASE_ITEMWISE": "Purchase item-wise",
                "PURCHASE_BILLWISE": "Purchase bill-wise", "STOCK_VALUATION": "Stock Valuation", "STOCK_EXPIRY": "Batch Stock",
                "ORDER_PENDING": "Order sheet", "SALE_RETURN": "Sale return", "SALT_WISE_ITEM_LIST": "Salt list",
                "CATEGORY_WISE_ITEM_LIST": "Category list", "ITEM_MASTER": "Item list", "DOCUMENT_PDF": "a PDF"}
MAX_TRIES = 12
LIST_NAMES = {"SALT_WISE_ITEM_LIST": "Salt list", "CATEGORY_WISE_ITEM_LIST": "Category list", "ITEM_MASTER": "Item list"}

SETTINGS = (
    ("owner_notice.on", "on", "S702: the owner's work-done messages (on / off)"),
    ("owner_notice.to", "manoj", "S702: the logins whose clinic-app devices get the messages (comma-separated); ntfy when none has a device"),
    ("owner_notice.since", "", "S702: set by the install -- nothing that happened before it is announced"),
    ("owner_notice.amir_missing_hhmm", "23:40", "S702: on an Amir day, what is still missing of his three exports is said at this time"),
    ("owner_notice.batch_hold_min", "180", "S828: Amir's message waits up to this many minutes after his reports for the batch check "
                                           "against the day's sales"),
    ("owner_notice.valuation_hhmm", "20:00", "S702: from the 1st to the 7th, the Stock Valuation not yet in is said each evening at this time"),
    ("owner_notice.lists_hhmm", "09:00", "S702: the owner's three lists -- the reminder goes at this time"),
    ("owner_notice.lists_days_before", "2", "S702: the owner's three lists -- the first reminder this many days before the due day"),
    ("owner_notice.phone_quiet_min", "60", "S702 (F-1089): the reception phone silent this long inside the working window -- the owner is told once"),
    ("owner_notice.phone_from", "09:00", "S702 (F-1089): the working window opens"),
    ("owner_notice.phone_to", "20:00", "S702 (F-1089): the working window closes, Monday to Saturday"),
    ("owner_notice.phone_to_sunday", "14:00", "S702 (F-1089): the working window closes on a Sunday (the half day)"),
    ("owner_notice.hand_from", "08:00", "S706 (D828): a stock change with no bill, sale or voucher is told from this time ..."),
    ("owner_notice.hand_to", "21:00", "S706 (D828): ... until this time; one found later waits for the next morning"),
    ("owner_notice.medical_quiet_min", "20", "S722 (F-1134): nothing from the medical PC this long inside its window -- the owner is told once"),
    ("owner_notice.medical_from", "09:00", "S722 (F-1134): the medical PC's working window opens (for a PC already heard that day)"),
    ("owner_notice.medical_first_by", "11:00", "S722 (F-1134): a medical PC not heard at all today is said at this time"),
    ("owner_notice.medical_to", "20:00", "S722 (F-1134): ... and closes, Monday to Saturday"),
    ("owner_notice.medical_to_sunday", "14:00", "S722 (F-1134): ... and closes on a Sunday (the half day)"),
    ("owner_notice.medical_back_wait_min", "15", "S722 (F-1134): 'Medical PC back' waits until nothing is waiting on it, or this long after "
     "its first beat back"),
    ("owner_notice.summaries_hhmm", "10:30", "S755 (D870): the awaited dealer summaries of an ended month are said once a day at this time"),
    ("owner_notice.summaries_to", "manoj,shavez", "S755 (D870): the logins whose clinic-app devices get the summaries line (the owner and Shavez)"),
)

SCHEMA = ("CREATE TABLE IF NOT EXISTS owner_notice (id INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, "
          "title TEXT NOT NULL, body TEXT NOT NULL, made_at TEXT NOT NULL, sent_at TEXT, how TEXT, tries INTEGER NOT NULL DEFAULT 0)")


# ------------------------------------------------------------------ small helpers
def now_ist():
    return dt.datetime.now(IST).replace(microsecond=0)


def stamp(t):
    return t.strftime("%Y-%m-%d %H:%M:%S")


def norm_ts(s):
    """Any stamp the estate writes ('2026-11-03T09:12:33+05:30', '2026-11-03 09:12', '20261103-091233') -> 'YYYY-MM-DD HH:MM:SS' or ''."""
    s = str(s or "").strip()
    if len(s) >= 15 and s[8] == "-" and s[:8].isdigit():
        s = "%s-%s-%s %s:%s:%s" % (s[:4], s[4:6], s[6:8], s[9:11], s[11:13], s[13:15])
    s = s.replace("T", " ")[:19]
    if len(s) == 16:
        s += ":00"
    return s if len(s) == 19 and s[4] == "-" else ""


def ddmm(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%m")
    except ValueError:
        return str(iso or "")


def hhmm_of(ts):
    t = norm_ts(ts)
    return t[11:16] if t else ""


def mins(hm, default):
    try:
        h, m = str(hm).split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return default


def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def setting(con, key):
    default = next((d for k, d, _n in SETTINGS if k == key), "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return default
    return default if r is None or r[0] is None else str(r[0])


def ensure(con):
    con.execute(SCHEMA)
    for k, v, note in SETTINGS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))
    con.commit()


def _off():
    for name in ("ALL_OFF", "OWNER_NOTICE_OFF"):
        p = os.path.join(OFF_DIR, name)
        if os.path.exists(p):
            return p
    return ""


def _is_live(con):
    try:
        for r in con.execute("PRAGMA database_list").fetchall():
            if str(r[1]) == "main":
                return bool(r[2]) and os.path.realpath(str(r[2])) == os.path.realpath(LIVE_DB)
    except sqlite3.Error:
        pass
    return False


def _table(con, name):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None
    except sqlite3.Error:
        return False


def _status(con, now, day=None):
    """The page's own judgement (reports_tile.status) for `day` (default: today); the page's chain reader adds to sys.path -- put it back."""
    path = list(sys.path)
    try:
        import reports_tile                                       # noqa: PLC0415
        return reports_tile.status(con, day or now.date(), now)
    finally:
        sys.path[:] = path


# ------------------------------------------------------------------ what to say (reads only)
def _part_pair(s, since, now):
    pair = [r for r in s.get("rows") or [] if r.get("pair")]
    if len(pair) != 2 or any(r.get("state") != "ok" for r in pair):
        return []
    last = max(norm_ts(r.get("when")) for r in pair)
    if not last or last < since or last > stamp(now):
        return []
    due = s.get("due_day") or ""
    return [dict(key="pair:%s" % due, kind="pair", title="Morning reports ✓",
                 body="Sale %s ✓ · Closing %s ✓ — in by %s" % (ddmm(due), ddmm(due), last[11:16]))]


def _part_valuation(con, s, now, since):
    rows = [r for r in s.get("rows") or [] if r.get("key") == "STOCK_VALUATION"]
    if not rows:
        return []
    r = rows[0]
    last = (now.date().replace(day=1) - dt.timedelta(days=1)).isoformat()
    if r.get("state") == "ok":
        when = norm_ts(r.get("when"))
        if when and when >= since:
            return [dict(key="valuation:%s" % now.strftime("%Y-%m"), kind="valuation", title="Stock Valuation ✓",
                         body="As on %s — in at %s" % (ddmm(last), when[11:16]))]
        return []
    if now.hour * 60 + now.minute < mins(setting(con, "owner_notice.valuation_hhmm"), 1200) or stamp(now)[:10] < since[:10]:
        return []
    why = ""
    if r.get("state") == "refused":
        why = " A file came at %s but was refused%s." % (r.get("at") or "?", (": " + str(r.get("reason"))[:120]) if r.get("reason") else "")
    return [dict(key="valuation_due:%s" % now.date().isoformat(), kind="valuation_due", title="Stock Valuation not in yet",
                 body="As on %s — Shavez to save it from his reports login (until the 7th).%s" % (ddmm(last), why))]


def _part_amir(con, s, now, since):
    if not s.get("amir_day"):
        return []
    rows = {r.get("key"): r for r in s.get("rows") or []}
    it, bw = rows.get("PURCHASE_ITEMWISE") or {}, rows.get("PURCHASE_BILLWISE") or {}
    try:
        import expiry_watch                                       # noqa: PLC0415
        bs = expiry_watch.batch_stock_state(con, now.date()) or {}
    except Exception:                                             # noqa: BLE001
        bs = {"state": "unknown"}
    day = now.date().isoformat()
    ok_it, ok_bw, ok_bs = it.get("state") == "ok", bw.get("state") == "ok", bs.get("state") == "ok"
    if ok_it and ok_bw and ok_bs:
        last = max(norm_ts(it.get("when")), norm_ts(bw.get("when")), "%s %s:00" % (day, bs.get("at") or "00:00"))
        if last < since:
            return []
        body = "Item-wise ✓ · Bill-wise ✓ · Batch Stock ✓ — in by %s" % last[11:16]
        if _table(con, "stock_batch_fix"):
            try:                                              # S828: Amir's card's own counts (expiry_watch.fixes_rows), not a raw tally
                since24 = (now.replace(tzinfo=None) - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S")
                done = con.execute("SELECT COUNT(*) FROM stock_batch_fix WHERE status='done' AND substr(COALESCE(done_at,''),1,19)>=?",
                                   (since24,)).fetchone()[0]
                pend = con.execute("SELECT COUNT(*) FROM stock_batch_fix WHERE status IN ('open','receive_only','issue_only') "
                                   "AND substr(COALESCE(judged_at,''),1,19)>=?", (since24,)).fetchone()[0]
                waiting = con.execute("SELECT COUNT(*) FROM stock_batch_fix WHERE status IN ('open','receive_only','issue_only') "
                                      "AND COALESCE(note,'') LIKE 'issue pending%'").fetchone()[0]
                if waiting:                                   # the Issues wait for the day's sales: the message waits with them
                    try:
                        hold = int(str(setting(con, "owner_notice.batch_hold_min")).strip() or 180)
                    except ValueError:
                        hold = 180
                    if now.replace(tzinfo=None) < dt.datetime.strptime(last[:16], "%Y-%m-%d %H:%M") + dt.timedelta(minutes=hold):
                        return []
                    body += "\nBatch fixes: still being checked — the day's sales are not in yet (Amir's card will show it)"
                elif done or pend:
                    body += "\nBatch fixes: %d fixed, %d still to do (as on Amir's card)" % (done, pend)
            except (sqlite3.Error, ValueError):
                pass
        return [dict(key="amir:%s" % day, kind="amir", title="Amir's work ✓", body=body)]
    if now.hour * 60 + now.minute < mins(setting(con, "owner_notice.amir_missing_hhmm"), 23 * 60 + 40) or day < since[:10]:
        return []
    miss = []
    for name, ok, r in (("purchase item-wise", ok_it, it), ("purchase bill-wise", ok_bw, bw)):
        if not ok:
            miss.append(name + (" (refused)" if r.get("state") == "refused" else ""))
    if not ok_bs:
        miss.append({"wait": "Batch Stock (still being read)", "bad": "Batch Stock (not the whole store — to be saved again)"}
                    .get(bs.get("state"), "Batch Stock"))
    return [dict(key="amir_missing:%s" % day, kind="amir_missing", title="Amir's work — not complete",
                 body="Amir came today; not in: %s." % ", ".join(miss))]


PUR_STATEMENT = ("BILLWISE", "SUPPLIERWISE")                        # S1434: one statement and one item report make the pair
PUR_ITEMS = ("ITEMWISE", "BILLITEMWISE")
PUR_WAIT_MIN = 45                                                 # the second of the pair (and a readable copy of a refused one) may take this long


def _inr(paise):
    """20594100 -> '₹2,05,941' (Indian grouping, whole rupees)."""
    n = str(abs(int(round(float(paise or 0) / 100.0))))
    head, tail = n[:-3], n[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ("-" if float(paise or 0) < 0 else "") + "₹" + ",".join(parts + [tail])


def _pur_period(a, b):
    """('2026-12-01', '2026-12-16') -> '1 to 16 Dec'."""
    try:
        x, y = dt.date.fromisoformat(str(a)[:10]), dt.date.fromisoformat(str(b)[:10])
    except ValueError:
        return "%s to %s" % (a, b)
    if (x.year, x.month) == (y.year, y.month):
        return "%d to %d %s" % (x.day, y.day, y.strftime("%b"))
    return "%d %s to %d %s" % (x.day, x.strftime("%b"), y.day, y.strftime("%b"))


def _part_purchase_in(con, now, since):
    """S1434 -- the owner, 17-Dec-2026 09:20: he exported the purchase reports himself the morning after Amir's visit and 'did not get any
    confirmation'.  Amir's own message speaks on Amir's day only; this one speaks when the reports REACH THE SERVER, any day, any hand."""
    if not _table(con, "purchase_export"):
        return []
    at = stamp(now)
    floor = max(since, stamp(now - dt.timedelta(days=1)))
    rows = []
    for typ, pf, pt, es, ra, n, g in con.execute("SELECT type, period_from, period_to, export_stamp, received_at, n_rows, grand_amount_p "
                                                 "FROM purchase_export WHERE substr(replace(received_at,'T',' '),1,10) >= ?",
                                                 (stamp(now - dt.timedelta(days=2))[:10],)).fetchall():
        rows.append(dict(type=typ, pf=str(pf or "")[:10], pt=str(pt or "")[:10], taken=norm_ts(es), got=norm_ts(ra), n=n, g=g))
    rows = [r for r in rows if r["got"] and r["got"] <= at]
    out, groups = [], {}
    for r in rows:
        groups.setdefault((r["pf"], r["pt"], r["got"][:10]), []).append(r)

    def old(ts, m):
        return ts <= stamp(now - dt.timedelta(minutes=m))
    for (pf, pt, day), g in sorted(groups.items()):
        if max(r["got"] for r in g) < floor:
            continue
        st = sorted([r for r in g if r["type"] in PUR_STATEMENT], key=lambda r: r["got"])
        it = sorted([r for r in g if r["type"] in PUR_ITEMS], key=lambda r: r["got"])
        ref = "%s:%s:%s" % (pf, pt, day)
        if st and it:
            b = st[-1]
            body = "%s · %s · %s — in at %s" % (_pur_period(pf, pt), plural(int(b["n"] or 0), "bill"), _inr(b["g"]),
                                                max(st[0]["got"], it[0]["got"])[11:16])
            if _table(con, "amir_day"):                           # a period that stops before his last visit leaves that visit's bills out
                v = con.execute("SELECT MAX(day) FROM amir_day WHERE day <= ?", (day,)).fetchone()[0]
                if v and str(v)[:7] == pt[:7] and str(v)[:10] > pt:
                    body += "\nThey stop at %s; Amir's last visit was %s." % (ddmm(pt), ddmm(v))
            out.append(dict(key="purchase_in:" + ref, kind="purchase_in", title="Purchase reports received ✓", body=body))
        elif any(r["type"] in (PUR_ITEMS if st else PUR_STATEMENT) for r in rows if (r["pf"], r["pt"]) == (pf, pt)):
            continue                                              # the other one of this period came the day before: nothing is missing
        elif pt[:7] == day[:7] and any(r["type"] in ("BILLWISE", "ITEMWISE") for r in g) and old(g[0]["got"], PUR_WAIT_MIN):
            have, miss = ("bill-wise", "item-wise") if st else ("item-wise", "bill-wise")
            out.append(dict(key="purchase_half:" + ref, kind="purchase_half", title="Purchase reports: one missing",
                            body="%s: %s came at %s, %s has not come. Please export the %s report." % (
                                _pur_period(pf, pt), have, g[0]["got"][11:16], miss, miss)))
    if _table(con, "mi_file"):
        for ra, reason in con.execute("SELECT received_at, reason FROM mi_file WHERE verdict='REFUSED' AND reason LIKE "
                                      "'the medical PC refused it: PURCHASE%' ORDER BY received_at DESC LIMIT 20").fetchall():
            t = norm_ts(ra)
            if not t or t < floor or not old(t, PUR_WAIT_MIN):
                continue
            x = dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
            lo, hi = stamp(x - dt.timedelta(minutes=30)), stamp(x + dt.timedelta(minutes=PUR_WAIT_MIN))
            if any(lo <= z <= hi for r in rows for z in (r["taken"], r["got"]) if z):
                continue                                          # a readable copy came with it: nothing to redo, nothing to say
            out.append(dict(key="purchase_refused:%s" % t[:13], kind="purchase_refused", title="Purchase report not accepted",
                            body="A purchase report came at %s and could not be read. Please export it again." % t[11:16]))
    return out


def _part_sheets(con, now, since):
    if not _table(con, "order_sheet"):
        return []
    out = []
    try:
        import order_sheet                                        # noqa: PLC0415
    except Exception:                                             # noqa: BLE001
        return []
    floor = max(since, stamp(now - dt.timedelta(days=2)))
    for sid, taken in con.execute("SELECT id, taken_at FROM order_sheet ORDER BY id DESC LIMIT 20").fetchall():
        t = norm_ts(taken)
        if not t or t < floor or t > stamp(now):
            continue
        try:
            nmed, nsup = order_sheet.day_order(con, sid)
        except Exception:                                         # noqa: BLE001
            nmed, nsup = 0, 0
        out.append(dict(key="sheet:%s" % sid, kind="sheet", title="Darpan's order sheet ✓",
                        body="%s, %s — in at %s" % (plural(nsup, "supplier"), plural(nmed, "medicine"), t[11:16])))
    try:
        rs = order_sheet.refused_sheet(con, staff=False)
    except Exception:                                             # noqa: BLE001
        rs = None
    if rs and floor <= norm_ts(rs.get("at")) <= stamp(now):
        out.append(dict(key="sheet_refused:%s" % norm_ts(rs.get("at")), kind="sheet_refused", title="Darpan's order sheet refused",
                        body="It came at %s and was refused: %s" % (hhmm_of(rs.get("at")), (rs.get("reason") or "no reason given")[:160])))
    return out


def _part_lists(con, now, since):
    try:
        import reports_tile                                       # noqa: PLC0415
    except Exception:                                             # noqa: BLE001
        return []
    out = []
    today = now.date()
    at_min = now.hour * 60 + now.minute
    before = int(setting(con, "owner_notice.lists_days_before") or 2)
    for l in reports_tile.owner_lists(con, today):
        name = LIST_NAMES.get(l["key"], l.get("label") or l["key"])
        if l.get("last") and at_min >= mins(setting(con, "owner_notice.lists_hhmm"), 540) and today.isoformat() >= since[:10]:
            try:
                due = dt.date.fromisoformat(l["last"][:10]) + dt.timedelta(days=int(l["limit"]))
            except (ValueError, TypeError):
                due = None
            if due and today == due - dt.timedelta(days=before):
                out.append(dict(key="list_soon:%s:%s" % (l["key"], due.isoformat()), kind="list_soon", title="Your %s is due soon" % name.lower(),
                                body="%s due %s %s (last as on %s)" % (name, due.strftime("%a"), ddmm(due.isoformat()), ddmm(l["last"]))))
            elif due and today == due:
                out.append(dict(key="list_due:%s:%s" % (l["key"], due.isoformat()), kind="list_due", title="Your %s is due today" % name.lower(),
                                body="%s due today (last as on %s)" % (name, ddmm(l["last"]))))
            elif due and today > due and ((today - due).days % 7 == 0 or today.isoformat() == since[:10]):
                # overdue: said on the install's day and then once a week until it comes (the cold review: an overdue list was never said)
                out.append(dict(key="list_overdue:%s:%s" % (l["key"], today.isoformat()), kind="list_overdue",
                                title="Your %s is overdue" % name.lower(),
                                body="%s was due %s — %d days overdue (last as on %s)" % (name, ddmm(due.isoformat()), (today - due).days,
                                                                                             ddmm(l["last"]))))
        if not _table(con, "mi_file"):
            continue
        rows = con.execute("SELECT md5, verdict, reason, received_at, server_name FROM mi_file WHERE type=? ORDER BY received_at DESC LIMIT 10",
                           (l["key"],)).fetchall()
        for md5, verdict, reason, received, server_name in rows:
            t = norm_ts(received)
            if not t or t < since or t < stamp(now - dt.timedelta(days=2)) or t > stamp(now):
                continue
            if verdict != "VERIFIED":
                out.append(dict(key="list_in:%s" % md5, kind="list_refused", title="%s refused" % name,
                                body="It came at %s and was refused: %s" % (t[11:16], (reason or "no reason given")[:160])))
                continue
            c = reports_tile.certify(md5, server_name, l["key"])
            if c is None:
                if t > stamp(now - dt.timedelta(minutes=30)):
                    continue                                      # being read: the next tick says it
                out.append(dict(key="list_in:%s" % md5, kind="list_in", title="%s received" % name,
                                body="Arrived at %s; the server's check had not run after 30 minutes." % t[11:16]))
            elif c.get("ok"):
                out.append(dict(key="list_in:%s" % md5, kind="list_in", title="%s received ✓" % name,
                                body="Checked by the server%s — in at %s" % ((" — " + c["count"]) if c.get("count") else "", t[11:16])))
            else:
                out.append(dict(key="list_in:%s" % md5, kind="list_bad", title="%s received but failed the check" % name,
                                body="Arrived at %s: %s" % (t[11:16], ", ".join(c.get("failed") or [])[:160] or "see the reports line")))
    return out


def _part_phone(con, now):
    """F-1089: the reception phone silent inside the working window, told once per silence."""
    try:
        import order_sheet                                        # noqa: PLC0415
    except Exception:                                             # noqa: BLE001
        return []
    if not order_sheet.setting(con, "supplier_msg.phone_token", ""):
        return []
    raw = str(order_sheet.setting(con, "supplier_msg.phone_last", "") or "")
    at, _sp, code = raw.partition(" ")
    last = order_sheet._dtm(at)
    if last is None:
        return []
    n = now.replace(tzinfo=None)
    start = mins(setting(con, "owner_notice.phone_from"), 540)
    end = mins(setting(con, "owner_notice.phone_to_sunday" if n.weekday() == 6 else "owner_notice.phone_to"), 1200)
    m = n.hour * 60 + n.minute
    if m < start or m >= end:
        return []
    if code and code != "200" and (n - last) < dt.timedelta(minutes=30):
        # the cold review: a phone that keeps asking and is refused refreshes phone_last every minute -- never "silent"; said once a day
        return [dict(key="phone_refused:%s" % n.date().isoformat(), kind="phone_refused", title="Reception phone refused",
                     body="It is asking the server but is refused (%s) — its setup needs you; WhatsApp orders and payment messages wait." % code)]
    opened = n.replace(hour=start // 60, minute=start % 60, second=0)
    quiet_from = max(last, opened)
    if (n - quiet_from) < dt.timedelta(minutes=int(setting(con, "owner_notice.phone_quiet_min") or 60)):
        return []
    wait = ""
    try:
        import supplier_msg                                       # noqa: PLC0415
        f = supplier_msg.s454_card_facts(con)
        nw = int(f.get("orders_wait") or 0) + int(f.get("pay_wait") or 0)
        if nw:
            wait = " %s wait for it." % plural(nw, "message")
    except Exception:                                             # noqa: BLE001
        pass
    when = "%s %s" % (last.strftime("%d-%m"), last.strftime("%H:%M"))
    if code and code != "200":
        body = "It last asked at %s and was refused (%s) — its setup needs you.%s" % (when, code, wait)
    else:
        body = "Silent since %s — ask reception: phone unlocked, screen on, on the clinic Wi-Fi or mobile data.%s" % (when, wait)
    return [dict(key="phone:%s" % raw.strip(), kind="phone", title="Reception phone silent", body=body)]


def _part_hand(con, now, since):
    """S706 (D828): Marg's stock changed with no sale, bill or voucher -- one message per finding run (reads only)."""
    import marg_hand_change                                       # noqa: PLC0415
    n = now.replace(tzinfo=None)
    m = n.hour * 60 + n.minute
    if m < mins(setting(con, "owner_notice.hand_from"), 480) or m >= mins(setting(con, "owner_notice.hand_to"), 1260):
        return []
    out = []
    f_from, f_to = mins(setting(con, "owner_notice.hand_from"), 480), mins(setting(con, "owner_notice.hand_to"), 1260)
    hm = "%02d:%02d" % (f_from // 60, f_from % 60)
    groups = {}
    for found, rows in marg_hand_change.message_groups(con, since, now).items():
        # R2's N1: a row's key depends on the row alone -- found inside the hours: its own time; outside: the next morning's batch
        try:
            ft = dt.datetime.strptime(found[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        fm = ft.hour * 60 + ft.minute
        if f_from <= fm < f_to:
            key = found
        else:
            day = ft.date() if fm < f_from else ft.date() + dt.timedelta(days=1)
            key = "%s %s (overnight)" % (day.isoformat(), hm)
        groups.setdefault(key, []).extend(rows)
    for found, rows in groups.items():
        lines = [marg_hand_change.message_line(r) for r in rows]
        more = (" … and %d more" % (len(lines) - 8)) if len(lines) > 8 else ""
        body = "No sale, bill or voucher behind it: %s%s. Expiry watch, top section." % ("; ".join(lines[:8]), more)
        out.append(dict(key="hand:%s" % found, kind="hand", title="Stock changed in Marg by hand — %s" % plural(len(rows), "item"),
                        body=body))
    return out


def _s722_seen():
    """The Marg door's note of the medical PC's beat: (last beat, waiting or None, first beat after a gap) as naive IST datetimes, or None."""
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        at = dt.datetime.strptime(norm_ts(d.get("at")), "%Y-%m-%d %H:%M:%S")
    except (OSError, ValueError, TypeError, AttributeError):
        return None
    try:
        first = dt.datetime.strptime(norm_ts(d.get("first_at")), "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        first = at
    w = d.get("waiting")
    return at, (int(w) if isinstance(w, int) and w >= 0 else None), min(first, at)


def _s722_when(t, n):
    return t.strftime("%H:%M") if t.date() == n.date() else t.strftime("%d-%m %H:%M")


def _s722_span(a, b):
    m = max(0, int((b - a).total_seconds() // 60))
    return ("%d h %d min" % (m // 60, m % 60)) if m >= 60 else "%d min" % m


def _part_medical(con, now):
    """S722 (F-1134): the medical PC silent inside its working window -> 'Medical PC offline', once per silence; heard again ->
    'Medical PC back' with the reports it pushed since.  Reads the Marg door's note, owner_notice and mi_file only."""
    seen = _s722_seen()
    if seen is None:
        return []                                                 # no beat has ever come: the medical half is not installed yet
    last, waiting, first = seen
    n = now.replace(tzinfo=None)
    out = []
    off = None
    if _table(con, "owner_notice"):
        off = con.execute("SELECT key FROM owner_notice WHERE kind='medical_off' ORDER BY id DESC LIMIT 1").fetchone()
    if off is not None:
        stamp_off = str(off[0]).split(":", 1)[1]
        try:
            went = dt.datetime.strptime(stamp_off, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            went = None
        if went is not None and last > went and not con.execute("SELECT 1 FROM owner_notice WHERE key=?",
                                                                ("medical_back:%s" % stamp_off,)).fetchone():
            back = first if first > went else last                # the first beat after the silence (the door keeps it)
            wait_min = int(setting(con, "owner_notice.medical_back_wait_min") or 15)
            if waiting == 0 or n - back >= dt.timedelta(minutes=wait_min):
                rows = []
                if _table(con, "mi_file"):
                    rows = [(norm_ts(r[0]), str(r[1] or "")) for r in con.execute(
                        "SELECT received_at, type FROM mi_file WHERE source='push' AND verdict != 'REFUSED' AND received_at >= ? "
                        "ORDER BY received_at", (went.strftime("%Y-%m-%d"),)).fetchall()]
                    rows = [(t, k) for t, k in rows if t and t > stamp(went) and t <= stamp(n)]
                names = []
                for _t, k in rows:
                    nm = REPORT_NAMES.get(k, (k or "a report not recognised").replace("_", " ").lower().capitalize())
                    if nm not in names:
                        names.append(nm)
                body = "Back at %s after %s. " % (back.strftime("%H:%M"), _s722_span(went, back))
                body += ("%s delivered since: %s." % (plural(len(rows), "report"), ", ".join(names))) if rows else (
                    "No report delivered yet." if waiting else "No report was waiting on it.")
                if waiting:
                    body += " %s still waiting to be sent." % plural(waiting, "report")
                out.append(dict(key="medical_back:%s" % stamp_off, kind="medical_back", title="Medical PC back ✓", body=body))
    start = mins(setting(con, "owner_notice.medical_from"), 540)
    end = mins(setting(con, "owner_notice.medical_to_sunday" if n.weekday() == 6 else "owner_notice.medical_to"), 1200)
    m = n.hour * 60 + n.minute
    if start <= m < end:
        if last.date() == n.date() and last.hour * 60 + last.minute >= start:   # heard inside today's window
            due = n - last >= dt.timedelta(minutes=int(setting(con, "owner_notice.medical_quiet_min") or 20))
        else:                                                     # not heard today (a beat at night or before 09:00 is not "today"):
                                                                  # it is usually switched on 09:15-10:50
            due = m >= mins(setting(con, "owner_notice.medical_first_by"), 660)
        if due:
            out.append(dict(key="medical_off:%s" % stamp(last), kind="medical_off", title="Medical PC offline",
                            body="Nothing from the medical PC since %s. Reports made on it now wait there until it is back. Check that it is "
                                 "switched on and its internet works." % _s722_when(last, n)))
    return out


def collect(con, now):
    """-> (messages, errors).  Reads only.  Each part is fail-soft: one part's fault never stops the others."""
    since = norm_ts(setting(con, "owner_notice.since")) or "~ (not set: nothing is announced)"
    out, errors = [], []
    s = None
    try:
        s = _status(con, now)
    except Exception as e:                                        # noqa: BLE001
        errors.append("status: %s" % e.__class__.__name__)
    parts = []
    if s is not None:
        parts += [("pair", lambda: _part_pair(s, since, now)), ("valuation", lambda: _part_valuation(con, s, now, since)),
                  ("amir", lambda: _part_amir(con, s, now, since))]
    parts += [("purchase_in", lambda: _part_purchase_in(con, now, since)),     # S1434
              ("sheets", lambda: _part_sheets(con, now, since)), ("lists", lambda: _part_lists(con, now, since)),
              ("phone", lambda: _part_phone(con, now)), ("hand", lambda: _part_hand(con, now, since)),
              ("medical", lambda: _part_medical(con, now))]                     # S722 (F-1134)
    if s is not None and now.hour >= 21:                         # an evening export of today's pair is said that evening, not at midnight
        try:
            s2 = _status(con, now, day=now.date() + dt.timedelta(days=1))
            parts.insert(1, ("pair_tonight", lambda: _part_pair(s2, since, now)))
        except Exception as e:                                    # noqa: BLE001
            errors.append("pair_tonight: %s" % e.__class__.__name__)
    for name, fn in parts:
        try:
            out += fn()
        except Exception as e:                                    # noqa: BLE001
            errors.append("%s: %s" % (name, e.__class__.__name__))
        try:
            con.commit()                                          # a module's ensure() may have opened a write; never hold it across parts
        except sqlite3.Error:
            pass
    seen, uniq = set(), []
    for m in out:
        if m["key"] not in seen:
            seen.add(m["key"])
            uniq.append(m)
    return uniq, errors


# ------------------------------------------------------------------ sending
def _payload(key, title, body):
    return dict(kind="owner", title="Sanjeevni · " + title, body=body, url=(HAND_URL if str(key).startswith("hand:") else
                                                                                  WATCH_URL if str(key).startswith("purchase_") else CONSOLE_URL),
                tag="owner-" + key, ttl=86400,
                renotify=True, ts=int(dt.datetime.now().timestamp() * 1000))


def deliver(con, key, title, body):
    """-> (sent, how).  Never prints a URL, a key or an endpoint."""
    stub = os.environ.get("OWNER_NOTICE_STUB", "")
    if stub:
        with open(stub, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(key=key, title=title, body=body), ensure_ascii=False) + "\n")
        return True, "stub"
    if os.environ.get("ORDER_PUSH_STUB") or os.environ.get("ORDER_PUSH_NONE"):
        return False, "a walk's push stub is set -- nothing sent"
    if not _is_live(con):
        return False, "not the live database -- nothing sent"
    sent, tried = 0, []
    to_key = "owner_notice.summaries_to" if str(key).startswith("summaries:") else "owner_notice.to"   # S755: the summaries line goes to the owner and Shavez
    for u in [x.strip().lower() for x in setting(con, to_key).split(",") if x.strip()]:
        try:
            import order_rules                                    # noqa: PLC0415 -- the one Web Push road (portal_push's store and key)
            a, b = order_rules._push(u, _payload(key, title, body))
            sent += int(a or 0)
            tried.append("%s %d/%d" % (u, int(a or 0), int(a or 0) + int(b or 0)))
        except Exception as e:                                    # noqa: BLE001
            tried.append("%s %s" % (u, e.__class__.__name__))
    if sent:
        return True, "clinic app: " + ", ".join(tried)
    ok, how = _ntfy("Sanjeevni: " + title, body, done=("✓" in title))
    return ok, "ntfy (no clinic-app device: %s): %s" % (", ".join(tried) or "no login", how)


def ascii_title(s):
    """An HTTP header carries latin-1 only (the cold review: 'Morning reports ✓' raised UnicodeEncodeError before any connection)."""
    s = str(s).replace("✓", "OK").replace("—", "-").replace("·", "-")
    return s.encode("ascii", "replace").decode("ascii")


def _ntfy(title, body, done=False):
    """The same private ntfy topic the morning alarms use (reports_watch reads NTFY_URL from freshness.conf; never printed)."""
    try:
        import urllib.request                                     # noqa: PLC0415
        import reports_watch                                      # noqa: PLC0415
        url = reports_watch._conf_url()
    except Exception as e:                                        # noqa: BLE001
        return False, "ntfy %s" % e.__class__.__name__
    if not url:
        return False, "NTFY_URL not set -- nothing sent"
    try:
        req = urllib.request.Request(url, data=str(body).encode("utf-8"), method="POST",
                                     headers={"Title": ascii_title(title), "Priority": "default",
                                              "Tags": "white_check_mark" if done else "warning"})
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:                                        # noqa: BLE001
        return False, "ntfy FAILED (%s) -- tried again at the next tick" % e.__class__.__name__
    return True, "ntfy"


LOCK_FILE = os.environ.get("OWNER_NOTICE_LOCK", "/tmp/owner_notice.lock")


def tick(con, now=None):
    """The five-minute pass, one at a time (the cold review: two ticks at once would send twice).  Never raises."""
    try:
        import fcntl                                              # noqa: PLC0415
        lk = open(LOCK_FILE, "a")
        try:
            fcntl.flock(lk.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lk.close()
            return {"ok": True, "busy": "another tick holds %s" % LOCK_FILE}
    except Exception as e:                                        # noqa: BLE001
        return {"ok": False, "error": "lock: %s" % e.__class__.__name__}
    try:
        return _tick(con, now)
    finally:
        try:
            lk.close()
        except Exception:                                         # noqa: BLE001
            pass


def _tick(con, now=None):
    try:
        off = _off()
        if off:
            return {"ok": True, "off": os.path.basename(off)}
        ensure(con)
        if setting(con, "owner_notice.on").strip().lower() != "on":
            return {"ok": True, "off": "owner_notice.on"}
        if now is None or now.tzinfo is None:
            now = now_ist()
        try:                                                      # S706: the hand-change rows, when the spine was rebuilt (fail-soft)
            import marg_hand_change                               # noqa: PLC0415
            marg_hand_change.refresh(con)
        except Exception:                                         # noqa: BLE001
            pass
        msgs, errors = collect(con, now)
        made = 0
        for m in msgs:
            cur = con.execute("INSERT OR IGNORE INTO owner_notice (key, kind, title, body, made_at) VALUES (?,?,?,?,?)",
                              (m["key"], m["kind"], m["title"], m["body"], stamp(now)))
            made += cur.rowcount or 0
        con.commit()
        floor = stamp(now - dt.timedelta(days=1))
        con.execute("UPDATE owner_notice SET how=? WHERE sent_at IS NULL AND (made_at < ? OR tries >= ?) AND COALESCE(how,'') NOT LIKE 'given up%'",
                    ("given up (older than a day, or %d tries)" % MAX_TRIES, floor, MAX_TRIES))
        con.commit()
        unsent = con.execute("SELECT id, key, title, body FROM owner_notice WHERE sent_at IS NULL AND made_at >= ? AND tries < ? "
                             "AND COALESCE(how,'') NOT LIKE 'given up%' ORDER BY id", (floor, MAX_TRIES)).fetchall()
        sent = 0
        hows = []
        for rid, key, title, body in unsent:
            ok, how = deliver(con, key, title, body)
            con.execute("UPDATE owner_notice SET tries=tries+1, how=?, sent_at=? WHERE id=?",
                        (how[:300], stamp(now_ist()) if ok else None, rid))
            con.commit()
            sent += 1 if ok else 0
            hows.append(how[:80])
        return {"ok": True, "made": made, "sent": sent, "unsent": len(unsent) - sent, "errors": errors, "how": hows[:3]}
    except Exception as e:                                        # noqa: BLE001
        return {"ok": False, "error": ("%s: %s" % (e.__class__.__name__, e))[:160]}


def test(con):
    """The install's proof of the road: one message, said as a test."""
    ensure(con)
    now = now_ist()
    key = "test:%s" % stamp(now)
    title = "Messages are on ✓"
    body = ("This is the install's test (%s). From now you are told when Shavez's morning reports, Amir's exports and Darpan's order sheet "
            "are in, and about your three lists." % now.strftime("%d-%m %H:%M"))
    ok, how = deliver(con, key, title, body)
    con.execute("INSERT OR IGNORE INTO owner_notice (key, kind, title, body, made_at, sent_at, how, tries) VALUES (?,?,?,?,?,?,?,1)",
                (key, "test", title, body, stamp(now), stamp(now) if ok else None, how[:300]))
    con.commit()
    return ok, how


# ------------------------------------------------------------------ the command line
def _connect(db, ro=False):
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30) if ro else sqlite3.connect(db, timeout=30)
    con.row_factory = sqlite3.Row
    return con


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else ""
    db = os.environ.get("FINANCE_DB", LIVE_DB)
    if "--db" in argv:
        db = argv[argv.index("--db") + 1]
    now = None
    if "--now" in argv:
        now = dt.datetime.fromisoformat(argv[argv.index("--now") + 1]).replace(tzinfo=IST)
    if cmd == "tick":
        con = _connect(db)
        r = tick(con, now)
        print("%s owner_notice %s tick %s" % (stamp(now_ist()), KIT, json.dumps(r, ensure_ascii=False)))
        return 0 if r.get("ok") else 1
    if cmd == "test":
        con = _connect(db)
        ok, how = test(con)
        print("owner_notice test: %s -- %s" % ("SENT" if ok else "NOT SENT", how))
        return 0 if ok else 1
    if cmd == "collect":
        con = _connect(db, ro=True)
        msgs, errors = collect(con, now or now_ist())
        for m in msgs:
            print("%-40s %s | %s" % (m["key"][:40], m["title"], m["body"].replace("\n", " / ")))
        print("collect: %d message(s); errors: %s" % (len(msgs), "; ".join(errors) or "none"))
        return 0
    if cmd == "show":
        con = _connect(db)
        ensure(con)
        for r in con.execute("SELECT made_at, key, sent_at, how FROM owner_notice ORDER BY id DESC LIMIT 15").fetchall():
            print("%s  %-36s  %s  %s" % (r[0], r[1][:36], r[2] or "(not sent)", (r[3] or "")[:70]))
        return 0
    print(__doc__)
    return 2


# S756 (F-1207): the command-line guard is at the END of this file, after every section.



# ---- S755 (08-Nov-2026, Sanjeevni session 408, kit S755_SUMMARY_REMINDERS; D870, F-1190 -- the owner's go 19:10 IST) -------------------------
#  THE AWAITED SUMMARIES, one line a day: for every counted month that has ended, while a dealer's summary is still awaited on row 7 of the
#  purchase check, at owner_notice.summaries_hhmm -- "October 2026: 13 summaries awaited" with the dealers' names -- to the logins in
#  owner_notice.summaries_to (the owner and Shavez; a login with no clinic-app device gets nothing, the ntfy fallback carries it when nobody
#  has one). One message per month per day (key summaries:<month>:<day>); nothing once none is awaited. Reads only (scan_register.s755_awaited).
KIT_S755 = "S755_SUMMARY_REMINDERS"
CHECK_URL = "/finance/purchase/page/check?month=%s"


def _part_summaries(con, now):
    hm = mins(setting(con, "owner_notice.summaries_hhmm"), 10 * 60 + 30)
    if now.hour * 60 + now.minute < hm:
        return []
    day = now.strftime("%Y-%m-%d")
    shared = os.environ.get("SHARED_LIB_DIR") or os.path.join(os.path.dirname(HERE), "shared")   # cron runs from /root/finance with no SHARED_LIB_DIR
    if os.path.isdir(shared) and shared not in sys.path:
        sys.path.append(shared)
    import scan_register as SR                                    # noqa: PLC0415 -- this project's register; read only
    out = []
    if SR.s750_summary_scans(con) is None:                        # S756: assets.db unread -> every dealer would look awaited; say nothing
        return []
    for m in SR._s755_ended_months(con):
        key = "summaries:%s:%s" % (m, day)
        try:
            if con.execute("SELECT 1 FROM owner_notice WHERE key=?", (key,)).fetchone():
                continue                                          # said today -- the register is not read again
        except sqlite3.Error:
            pass
        aw = SR.s755_awaited(con, m)
        if not aw:
            continue
        names = [" ".join(str(d["name"]).split()).title() for d in aw]   # S756: Marg's padding gone
        title = "%s: %d summar%s awaited" % (SR.month_name(m), len(aw), "y" if len(aw) == 1 else "ies")
        body = ("%s. Reception's list carries each until the summary is scanned. A dealer who never sends one: mark 'gives no summary' "
                "once on your purchase check." % ", ".join(names))
        out.append(dict(key=key, kind="summaries", title=title, body=body))
    return out


_collect_before_s755 = collect


def collect(con, now):                                            # noqa: F811 -- S755: + the awaited summaries, fail-soft like every part
    msgs, errors = _collect_before_s755(con, now)
    try:
        more = _part_summaries(con, now)
    except Exception as e:                                        # noqa: BLE001
        more, errors = [], errors + ["summaries: %s" % e.__class__.__name__]
    try:
        con.commit()
    except sqlite3.Error:
        pass
    seen = {m["key"] for m in msgs}
    return msgs + [m for m in more if m["key"] not in seen], errors


_payload_before_s755 = _payload


def _payload(key, title, body):                                   # noqa: F811 -- S755: a summaries message opens the month's purchase check
    p = _payload_before_s755(key, title, body)
    if str(key).startswith("summaries:"):
        p["url"] = CHECK_URL % str(key).split(":")[1]
    return p
# ---- S755 end -------------------------------------------------------------------------------------------------------------------------------



# ---- S756 (09-Nov-2026, Sanjeevni session 412, kit S756_SUMMARY_DEALER_WA; the owner's go 06:31 IST) -------------------------------------
#  THE DEALER REMINDER RIDES THIS TICK: after the five-minute pass, scan_register.s756_queue(con, now) queues the day's WhatsApp to each
#  awaited dealer (from the 7th, at summary_wa.hhmm, Sundays too) on the supplier_msg road -- fail-soft, its answer in the tick's log line.
#  The tick's own switches stop it too (ALL_OFF, OWNER_NOTICE_OFF, owner_notice.on) -- and withdraw what was queued. Also S756: the command-line guard is moved to the END
#  of this file -- S755's section had been appended after it, so cron's `owner_notice.py tick` exited before S755 was defined and the
#  morning summaries line never ran (F-1207).
KIT_S756 = "S756_SUMMARY_DEALER_WA"
_tick_before_s756 = _tick


def _tick(con, now=None):                                         # noqa: F811 -- S756: + the dealer reminder, after the pass
    r = _tick_before_s756(con, now)
    try:
        n = now if (now is not None and now.tzinfo is not None) else now_ist()
        shared = os.environ.get("SHARED_LIB_DIR") or os.path.join(os.path.dirname(HERE), "shared")
        if os.path.isdir(shared) and shared not in sys.path:
            sys.path.append(shared)
        import scan_register as SR                                # noqa: PLC0415 -- this project's register
        if r.get("off"):                                          # a switch is off: nothing is left for the phone either (the cold review)
            r["summary_wa"] = {"withdrawn": SR.s756_withdraw_all(con, "switched off (%s)" % r.get("off")), "why": "owner_notice is off"}
        else:
            r["summary_wa"] = SR.s756_queue(con, n)
    except Exception as e:                                        # noqa: BLE001
        r["summary_wa"] = {"error": e.__class__.__name__}
    return r
# ---- S756 end -------------------------------------------------------------------------------------------------------------------------------


# ---- S803 (12-Nov-2026, Sanjeevni session 438, kit S803_MARG_WATCH_BILLS; plan v3 6.5 with D923-D928, D935, D936) --------------------------
#  A BILL CHANGED AFTER ITS DAY, TOLD ONCE: a sale or purchase bill removed, added late or altered in Marg after the day's report was taken
#  (marg_billwatch.py). One message per new finding that counts and is still open -- "Sale bill A004591 (3-Nov, Rs 1,760) is gone from Marg;
#  6 items back in Marg's stock." -- between owner_notice.hand_from and hand_to; more than three at once come as one message. A change that
#  its scanned paper settles is not told. Nothing found before the Marg watch began (billchange.since) is ever told. Tapping opens the Marg
#  watch. Before the pass the tick notes what is new and judges it once (marg_billwatch.refresh, .judge -- its own table billwatch_seen
#  only); collect only reads. A report of an older day that arrives late brings history: never told.
#  OFF until the owner turns it on, on the Marg watch page (billchange.on); then only what is found after that moment, one bill at most
#  once a week, never more than six messages a day. Every switch this file already obeys stops it too.
KIT_S803 = "S803_MARG_WATCH_BILLS"
BILLS_URL = "/finance/sanjeevni/marg-watch"
BILLS_A_DAY = 6


def _part_bills(con, now):
    n = now.replace(tzinfo=None)
    m = n.hour * 60 + n.minute
    if m < mins(setting(con, "owner_notice.hand_from"), 480) or m >= mins(setting(con, "owner_notice.hand_to"), 1260):
        return []
    import marg_billwatch as BW                                   # noqa: PLC0415 -- this project's Marg watch; one cheap read here
    rows = BW.tellable(con, n)                                    # judged by the tick (BW.judge): nothing is built or compared here
    if not rows:
        return []
    told = {r[0] for r in con.execute("SELECT key FROM owner_notice WHERE kind='bill'")}
    if sum(1 for r in con.execute("SELECT made_at FROM owner_notice WHERE kind='bill'") if str(r[0] or "")[:10] == n.strftime("%Y-%m-%d")) >= BILLS_A_DAY:
        return []                                                 # the last line of defence: never more than six bill messages in a day
    cover = max([k[len("bill:batch:"):] for k in told if k.startswith("bill:batch:")] or [""])   # a batch covers what was JUDGED up to its moment
    un = [f for f in rows if ("bill:" + f["fkey"]) not in told and f["judged_at"] > cover]
    if not un:
        return []
    if len(un) <= 3:
        return [dict(key="bill:%s" % f["fkey"], kind="bill",
                     title=("A bill was removed from Marg" if f["kind"] == "gone" else "A bill was added late in Marg" if f["kind"] == "late"
                            else "A bill was changed in Marg after its day"),
                     body="%s Marg watch." % f["line"]) for f in un]
    lines = [f["line"] for f in un]
    more = (" … and %d more." % (len(lines) - 5)) if len(lines) > 5 else ""
    return [dict(key="bill:batch:%s" % max(f["judged_at"] for f in un), kind="bill", title="%d bills changed in Marg after their day" % len(un),
                 body="%s%s Marg watch." % (" ".join(lines[:5]), more))]


_collect_before_s803 = collect


def collect(con, now):                                            # noqa: F811 -- S803: + a bill changed after its day, fail-soft like every part
    msgs, errors = _collect_before_s803(con, now)
    try:
        more = _part_bills(con, now)
    except Exception as e:                                        # noqa: BLE001
        more, errors = [], errors + ["bills: %s" % e.__class__.__name__]
    try:
        con.commit()
    except sqlite3.Error:
        pass
    seen = {m["key"] for m in msgs}
    return msgs + [m for m in more if m["key"] not in seen], errors


_payload_before_s803 = _payload


def _payload(key, title, body):                                   # noqa: F811 -- S803: a bill message opens the Marg watch
    p = _payload_before_s803(key, title, body)
    if str(key).startswith("bill:"):
        p["url"] = BILLS_URL
    return p


_tick_before_s803 = _tick


def _tick(con, now=None):                                         # noqa: F811 -- S803: note what is new before the pass (its own table only)
    try:
        if not _off() and setting(con, "owner_notice.on").strip().lower() == "on":
            import marg_billwatch as BW                           # noqa: PLC0415
            BW.refresh(con)
            BW.judge(con, (now if (now is not None and now.tzinfo is not None) else now_ist()).replace(tzinfo=None))
    except Exception:                                             # noqa: BLE001 -- the tick never waits for the Marg watch
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    return _tick_before_s803(con, now)
# ---- S803 end -------------------------------------------------------------------------------------------------------------------------------


# ---- S814 (13-Nov-2026, Sanjeevni session 445, kit S814_MARG_WATCH_ASK; plan v4 section 8.3) ------------------------------------------------
#  A STAFF ANSWER CAME BACK on the Marg watch (Amir's one tap on his card): one line, "Marg watch: Amir answered -- 'Marg mein theek kar diya'
#  -- 2 rows". OFF until the owner turns it on, on the Marg watch page (ask.notice); then only answers that came after that moment; between
#  owner_notice.hand_from and hand_to; never more than six a day. Tapping opens the Marg watch. Every switch this file already obeys stops it.
KIT_S814 = "S814_MARG_WATCH_ASK"
ASK_A_DAY = 6


def _part_ask(con, now):
    n = now.replace(tzinfo=None)
    m = n.hour * 60 + n.minute
    if m < mins(setting(con, "owner_notice.hand_from"), 480) or m >= mins(setting(con, "owner_notice.hand_to"), 1260):
        return []
    import marg_billwatch as BW                                   # noqa: PLC0415
    rows = BW.ask_messages(con, n)
    if not rows:
        return []
    told = {r[0] for r in con.execute("SELECT key FROM owner_notice WHERE kind='ask'")}
    today = n.strftime("%Y-%m-%d")
    left = ASK_A_DAY - sum(1 for r in con.execute("SELECT made_at FROM owner_notice WHERE kind='ask'") if str(r[0] or "")[:10] == today)
    return [dict(key=r["key"], kind="ask", title=r["title"], body=r["body"]) for r in rows if r["key"] not in told][:max(0, left)]


_collect_before_s814 = collect


def collect(con, now):                                            # noqa: F811 -- S814: + a staff answer, fail-soft like every part
    msgs, errors = _collect_before_s814(con, now)
    try:
        more = _part_ask(con, now)
    except Exception as e:                                        # noqa: BLE001
        more, errors = [], errors + ["ask: %s" % e.__class__.__name__]
    seen = {m["key"] for m in msgs}
    return msgs + [m for m in more if m["key"] not in seen], errors


_payload_before_s814 = _payload


def _payload(key, title, body):                                   # noqa: F811 -- S814: an answer opens the Marg watch
    p = _payload_before_s814(key, title, body)
    if str(key).startswith("ask:"):
        p["url"] = BILLS_URL
    return p
# ---- S814 end -------------------------------------------------------------------------------------------------------------------------------


# ---- S815 (13-Nov-2026, Sanjeevni session 446, kit S815_MARG_WATCH_DARPAN_REPORTS) -------------------------------------------------------------
#  The Marg watch's report asks: closed when their files have come, and the cluster rule's asks made (D929) -- every five minutes, before the
#  pass, its own tables only. Fail-soft: the tick never waits for the Marg watch. Nothing here sends anything.
KIT_S815 = "S815_MARG_WATCH_DARPAN_REPORTS"
_tick_before_s815 = _tick


def _tick(con, now=None):                                         # noqa: F811 -- S815
    try:
        if not _off():
            import marg_billwatch as BW                           # noqa: PLC0415
            BW.rpt_tick(con)
    except Exception:                                             # noqa: BLE001
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    return _tick_before_s815(con, now)
# ---- S815 end -------------------------------------------------------------------------------------------------------------------------------


# ---- S1048 (01-Dec-2026, Sanjeevni session 585, kit S1048_AMIR_VISIT_REPORT) ------------------------------------------------------------
#  The owner's report of each Amir visit (amir_visit.py) rides on this five-minute pass: collect() also asks amir_visit.tick (fail-soft --
#  its fault is one error line, never the other parts), and its notification opens the visit's own page.
KIT_S1048 = "S1048_AMIR_VISIT_REPORT"
_collect_before_s1048 = collect
_payload_before_s1048 = _payload


def collect(con, now):                                            # noqa: F811
    out, errors = _collect_before_s1048(con, now)
    try:
        import amir_visit                                         # noqa: PLC0415
        out = out + [m for m in amir_visit.tick(con, now) if m["key"] not in {x["key"] for x in out}]
    except Exception as e:                                        # noqa: BLE001
        errors.append("amir_visit: %s" % e.__class__.__name__)
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    return out, errors


def _payload(key, title, body):                                   # noqa: F811
    p = _payload_before_s1048(key, title, body)
    if str(key).startswith("amir_visit:"):
        p["url"] = "/finance/amir/visit?d=%s" % str(key).split(":", 1)[1][:10]
    return p
# ---- S1048 end ---------------------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":                                        # S756 (F-1207): the guard stands LAST, after every section
    sys.exit(main())
