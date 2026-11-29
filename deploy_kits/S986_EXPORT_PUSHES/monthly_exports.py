"""monthly_exports.py -- kit S986_EXPORT_PUSHES (29-Nov-2026, Sanjeevni session 550; D1114, kit C of S543_BATCH_SWAP_DESIGN).

The owner's monthly Marg exports -- the Batch Stock, the category-wise item list, the salt-wise item list -- each tell him, on his own
devices, what became of them the minute the door has filed them:
    "Batch Stock received -- whole shop (412 items), checked"      the expiry watch's own whole-shop test (expiry.whole_fraction)
    "Batch Stock came as a FILTERED list (40 items ...) -- export the whole list again"
    "Category-wise item list received"  /  "Salt-wise item list received"
    "<name> REFUSED at the door -- <why> -- export it again"       a refusal typed as one of the three, or a file whose TITLE the
                                                                  door matched to one of them while its columns did not match
and ONE push when the month's set is in ("All 3 monthly exports for November are in").  A Batch Stock that cannot be checked at once
(its archived file not found, no spine closing) is looked at again every 30 minutes for a day, and taken as whole once the nightly
Expiry watch has judged that very file whole; its result is pushed when it comes.  The Expiry watch page carries the box
"This month's exports" (box_html), read from the same rows.

It READS mi_file (the door's own record), the archived Batch Stock file (found by its checksum), the spine's closing (the yardstick
of a whole shop) and stock_expiry_run; it WRITES only its own tables (monthly_export_seen, monthly_export_month, monthly_export_meta)
and the audit line of each push.  At its first run (a marker in monthly_export_meta) every export already filed is marked seen
WITHOUT a push (no push for history), the current month too if complete.  It logs only when it did something.

    /root/wa/venv/bin/python3 -B /root/finance/monthly_exports.py tick      the cron (# S986_EXPORT_PUSHES, every minute 07:00-22:59 IST)
    /root/wa/venv/bin/python3 -B /root/finance/monthly_exports.py show      what it knows (no names, no push)
Switches: /root/finance/_off/ALL_OFF . /root/finance/_off/S986_OFF . setting exports.on = 0.  A walk sets ORDER_PUSH_STUB.
(Not to be confused with export_watch.py -- S240's missed-export check for Amir's daily reports, untouched.)
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sqlite3
import sys

KIT = "S986_EXPORT_PUSHES"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
SPINE_DEFAULT = os.path.join(HERE, "spine", "spine.db")
ARCHIVE_DEFAULT = os.path.join(os.environ.get("MARG_INGEST", "/root/marg_ingest"), "archive")
OFF_FLAGS = (os.path.join(HERE, "_off", "ALL_OFF"), os.path.join(HERE, "_off", "S986_OFF"))
PAGE_OWNER = "/finance/sanjeevni/expiry"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
TYPES = (("BATCH_STOCK", "Batch Stock"), ("CATEGORY_WISE_ITEM_LIST", "Category-wise item list"),
         ("SALT_WISE_ITEM_LIST", "Salt-wise item list"))
NAME = dict(TYPES)
TRIES = 3                          # a push no device took is tried again at the next ticks, then left
LOOK_EVERY = 30                    # minutes between looks at a Batch Stock not yet checked
LOOKS = 48                         # ... for about a day
TITLE_RE = re.compile(r"^title matches ([A-Z_/]+) but the column layout does not")
SETTINGS = {
    "exports.on": ("1", "S986: the monthly-export pushes (1 on, 0 off)"),
    "exports.push_to": ("manoj", "S986: who is told of each monthly export (logins, comma-separated)"),
}


def now_ist():
    return dt.datetime.now(IST)


def setting(con, key):
    d = SETTINGS[key][0]
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def switched_off(con=None):
    if any(os.path.exists(f) for f in OFF_FLAGS):
        return True
    return con is not None and setting(con, "exports.on") in ("0", "off", "no")


def ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS monthly_export_seen (md5 TEXT PRIMARY KEY, type TEXT NOT NULL, month TEXT NOT NULL, "
                "received_at TEXT, verdict TEXT, judged TEXT, items INTEGER, shop_items INTEGER, words TEXT, seeded INTEGER DEFAULT 0, "
                "tries INTEGER DEFAULT 0, told_at TEXT, sent INTEGER DEFAULT 0, failed INTEGER DEFAULT 0, at TEXT, "
                "looks INTEGER DEFAULT 0, look_at TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS monthly_export_month (month TEXT PRIMARY KEY, complete_at TEXT, seeded INTEGER DEFAULT 0, "
                "tries INTEGER DEFAULT 0, told_at TEXT, sent INTEGER DEFAULT 0, failed INTEGER DEFAULT 0)")
    con.execute("CREATE TABLE IF NOT EXISTS monthly_export_meta (key TEXT PRIMARY KEY, value TEXT)")


def _audit(con, action, after):
    try:
        con.execute("INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                    ("monthly_export_seen", 0, action, None, json.dumps(after, sort_keys=True, default=str), "system",
                     now_ist().replace(microsecond=0).isoformat()))
    except sqlite3.Error:
        pass


def month_name(ym):
    try:
        return "%s %s" % (MON[int(ym[5:7])], ym[:4])
    except (ValueError, IndexError):
        return ym


def prev_month(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return "%04d-%02d" % ((y, m - 1) if m > 1 else (y - 1, 12))


def dmon_hm(iso):
    try:
        t = dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if t.tzinfo is not None:
            t = t.astimezone(IST)
        return "%d-%s %02d:%02d" % (t.day, MON[t.month][:3], t.hour, t.minute)
    except ValueError:
        return str(iso or "")[:16]


# ---------------------------------------------------------------------------------------------------------------- the judgment
def kind_of(row):
    """The export this row is: its type when one of the three; else, for a refusal whose TITLE the door matched to exactly one of
    the three AND to no other report, that one; else None (not one of his monthly exports)."""
    if row["type"] in NAME:
        return row["type"]
    if (row["verdict"] or "") == "REFUSED":
        m = TITLE_RE.match(str(row["reason"] or ""))
        if m:
            hit = [t for t in m.group(1).split("/") if t]
            if len(hit) == 1 and hit[0] in NAME:                      # second look M1: a title the door also matched to another report
                return hit[0]                                         # (Batch Stock / daily STOCK_CLOSING share title and header) is never his
    return None


def find_file(archive, typ, md5):
    """The archived file of this export: the door names it ...__<md5[:8]>.<ext>; the whole checksum is checked."""
    if not md5:
        return None
    for p in glob.glob(os.path.join(archive, typ, "*", "*__%s.*" % md5[:8])):
        try:
            if hashlib.md5(open(p, "rb").read()).hexdigest() == md5:
                return p
        except OSError:
            continue
    return None


def _watch_said_whole(con, md5):
    """The nightly Expiry watch judged this very file the whole shop (stock_expiry_run). -> (items, shop) or None."""
    try:
        r = con.execute("SELECT export_items, closing_items FROM stock_expiry_run WHERE export_md5=? AND whole=1 ORDER BY id DESC LIMIT 1",
                        (md5,)).fetchone()
    except sqlite3.Error:
        return None
    return (r[0], r[1]) if r else None


def judge(con, row, kind, archive, spine_path):
    """-> (judged, items, shop_items, words).  judged: refused | whole | filtered | unread | received (and unchecked: unread after a day of looks)."""
    nm = NAME[kind]
    if (row["verdict"] or "") != "VERIFIED":
        reason = str(row["reason"] or "")
        if TITLE_RE.match(reason):
            why = "its columns are not the usual ones (a different Marg layout or report variant?)"
        else:
            why = " ".join(reason.split())[:90] or "no reason given"
        return "refused", None, None, "%s REFUSED at the door -- %s -- export it again" % (nm, why)
    if kind != "BATCH_STOCK":
        return "received", None, None, "%s received" % nm
    try:
        w = _watch_said_whole(con, row["md5"])
        if w:
            return "whole", w[0], w[1], "Batch Stock received -- whole shop (%s items), checked" % w[0]
        import expiry_watch as EW                                     # noqa: PLC0415 -- beside this file: the watch's own test
        p = find_file(archive, "BATCH_STOCK", row["md5"])
        if not p:
            return "unread", None, None, "Batch Stock received -- it is checked again within the hour"
        R = EW.read_batch_stock(p)
        if not R["ok"]:
            return "refused", None, None, ("Batch Stock received but cannot be read (%s) -- export it again"
                                           % "; ".join(R["failed"])[:80])
        sp = sqlite3.connect("file:%s?mode=ro" % spine_path, uri=True)
        try:
            n_close, _on = EW.closing_items_on(sp, R["as_on"])
        finally:
            sp.close()
        frac = float(EW.setting(con, "expiry.whole_fraction"))
        if n_close > 0 and R["items"] >= frac * n_close:
            return "whole", R["items"], n_close, "Batch Stock received -- whole shop (%d items), checked" % R["items"]
        if n_close <= 0:
            return "unread", R["items"], 0, "Batch Stock received (%d items) -- it is checked again within the hour" % R["items"]
        return "filtered", R["items"], n_close, ("Batch Stock came as a FILTERED list (%d items; the shop holds %d) -- export the "
                                                 "whole list again" % (R["items"], n_close))
    except Exception as ex:                                           # noqa: BLE001 -- a judgment never stops the tick
        return "unread", None, None, "Batch Stock received -- it is checked again within the hour (%s)" % ex.__class__.__name__


def _good(judged, typ):
    return judged == "whole" if typ == "BATCH_STOCK" else judged == "received"


def month_state(con, ym):
    """-> dict(type -> newest seen row of the month) and complete (bool): a whole Batch Stock + both lists received."""
    out = {}
    for t, _n in TYPES:
        r = con.execute("SELECT * FROM monthly_export_seen WHERE type=? AND month=? ORDER BY received_at DESC, rowid DESC", (t, ym)).fetchall()
        good = [x for x in r if _good(x["judged"], t)]
        out[t] = dict(newest=(r[0] if r else None), good=(good[0] if good else None), n=len(r))
    return out, all(out[t]["good"] is not None for t, _n in TYPES)


# ---------------------------------------------------------------------------------------------------------------- the pushes
def _push(con, title, body, tag):
    to = [x.strip().lower() for x in setting(con, "exports.push_to").split(",") if x.strip()]
    sent = failed = 0
    try:
        import order_rules as _OR                                     # noqa: PLC0415 -- beside this file (portal push / walk stub)
    except Exception:                                                 # noqa: BLE001
        return 0, len(to)
    payload = dict(kind="count", title=title, body=body, url=PAGE_OWNER, tag=tag, ttl=21600, renotify=True,
                   ts=int(now_ist().timestamp() * 1000))
    for u in to:
        try:
            s, f = _OR._push(u, payload)
            sent += int(s or 0)
            failed += int(f or 0)
        except Exception:                                             # noqa: BLE001
            failed += 1
    _audit(con, "s986_push", dict(to=to, title=title, body=body, sent=sent, failed=failed))
    return sent, failed


def _candidates(con):
    """Not yet seen: rows typed as one of the three, and refusals whose title the door matched (kind_of decides)."""
    q = ("SELECT md5, type, verdict, reason, received_at FROM mi_file WHERE md5 IS NOT NULL AND md5<>'' "
         "AND md5 NOT IN (SELECT md5 FROM monthly_export_seen) AND (type IN (%s) OR (verdict='REFUSED' AND reason LIKE 'title matches %%')) "
         "ORDER BY received_at" % ",".join("?" * len(TYPES)))
    return con.execute(q, [t for t, _n in TYPES]).fetchall()


def _insert(con, r, kind, j, it, shop, w, now, seeded=False):
    ym = str(r["received_at"] or "")[:7]
    con.execute("INSERT OR IGNORE INTO monthly_export_seen (md5, type, month, received_at, verdict, judged, items, shop_items, words, "
                "seeded, told_at, at, look_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (r["md5"], kind or "OTHER", ym, r["received_at"], r["verdict"], j, it, shop, w, 1 if seeded else 0,
                 "seeded" if seeded else ("not ours" if kind is None else None), now.isoformat(), now.isoformat()))


def seed(con, archive, spine_path, now):
    """First run: every export already filed marked seen, no push; the months already complete marked told."""
    n = 0
    cur = now.strftime("%Y-%m")
    for r in _candidates(con):
        kind = kind_of(r)
        if kind is None:
            _insert(con, r, None, "other", None, None, "", now, seeded=True)
        elif str(r["received_at"] or "")[:7] == cur:
            j, it, shop, w = judge(con, r, kind, archive, spine_path)
            _insert(con, r, kind, j, it, shop, w, now, seeded=True)
        else:
            _insert(con, r, kind, "old", None, None, "", now, seeded=True)
        n += 1
    for ym in (cur, prev_month(cur)):
        _st, complete = month_state(con, ym)
        if complete:
            con.execute("INSERT OR IGNORE INTO monthly_export_month (month, complete_at, seeded, told_at) VALUES (?,?,1,'seeded')",
                        (ym, now.isoformat()))
    con.execute("INSERT OR REPLACE INTO monthly_export_meta (key, value) VALUES ('seeded_at', ?)", (now.isoformat(),))
    return n


def _tell(con, title, body, tag, table, key_col, key, now):
    """Count the try FIRST (committed), then push, then record: a failed write never makes a push repeat without end."""
    with con:
        con.execute("UPDATE %s SET tries=tries+1 WHERE %s=?" % (table, key_col), (key,))
    s, f = _push(con, title, body, tag)
    with con:
        con.execute("UPDATE %s SET sent=sent+?, failed=failed+?, told_at=? WHERE %s=?" % (table, key_col),
                    (s, f, now.isoformat() if s else None, key))
    return bool(s)


def tick(db=DB_DEFAULT, spine_path=SPINE_DEFAULT, archive=ARCHIVE_DEFAULT, now=None, log=print):
    """The cron. Never raises; returns 0 when it ran (or was switched off), 1 when the database cannot be opened."""
    now = now or now_ist()
    try:
        con = sqlite3.connect(db, timeout=60)
        con.row_factory = sqlite3.Row
    except sqlite3.Error as ex:
        log("monthly_exports %s: no database (%s)" % (KIT, ex))
        return 1
    try:
        if switched_off(con):
            return 0
        with con:
            ensure(con)
            if con.execute("SELECT 1 FROM monthly_export_meta WHERE key='seeded_at'").fetchone() is None:
                n = seed(con, archive, spine_path, now)
                log("monthly_exports %s seeded: %d export(s) already filed marked seen, no push" % (KIT, n))
                return 0
            new = 0
            for r in _candidates(con):
                kind = kind_of(r)
                if kind is None:
                    _insert(con, r, None, "other", None, None, "", now)
                    continue
                j, it, shop, w = judge(con, r, kind, archive, spine_path)
                _insert(con, r, kind, j, it, shop, w, now)
                new += 1
            # a Batch Stock not yet checked: looked at again every LOOK_EVERY minutes for LOOKS looks; a result is told anew
            looked = 0
            due = (now - dt.timedelta(minutes=LOOK_EVERY)).isoformat()
            for r in con.execute("SELECT * FROM monthly_export_seen WHERE judged='unread' AND type='BATCH_STOCK' AND looks<? "
                                 "AND (look_at IS NULL OR look_at<=?)", (LOOKS, due)).fetchall():
                row = con.execute("SELECT md5, type, verdict, reason, received_at FROM mi_file WHERE md5=?", (r["md5"],)).fetchone()
                if row is None:
                    continue
                j, it, shop, w = judge(con, row, "BATCH_STOCK", archive, spine_path)
                looked += 1
                if j == "unread" and r["looks"] + 1 >= LOOKS:              # second look S2: a day of looks -- one closing push
                    con.execute("UPDATE monthly_export_seen SET judged='unchecked', words=?, looks=looks+1, look_at=?, tries=0, "
                                "told_at=NULL WHERE md5=?", ("Batch Stock could not be checked within a day -- export it again", now.isoformat(), r["md5"]))
                elif j == "unread":
                    con.execute("UPDATE monthly_export_seen SET looks=looks+1, look_at=? WHERE md5=?", (now.isoformat(), r["md5"]))
                else:
                    con.execute("UPDATE monthly_export_seen SET judged=?, items=?, shop_items=?, words=?, looks=looks+1, look_at=?, "
                                "tries=0, told_at=NULL WHERE md5=?", (j, it, shop, w, now.isoformat(), r["md5"]))
        told = 0
        for r in con.execute("SELECT * FROM monthly_export_seen WHERE told_at IS NULL AND tries<? ORDER BY received_at", (TRIES,)).fetchall():
            told += int(_tell(con, "Sanjeevni - monthly export", r["words"], "export-" + r["md5"][:8],
                              "monthly_export_seen", "md5", r["md5"], now))
        months = 0
        for ym in (now.strftime("%Y-%m"), prev_month(now.strftime("%Y-%m"))):   # a set completed on the month's last night too
            with con:
                _st, complete = month_state(con, ym)
                if complete and con.execute("SELECT 1 FROM monthly_export_month WHERE month=?", (ym,)).fetchone() is None:
                    con.execute("INSERT INTO monthly_export_month (month, complete_at) VALUES (?,?)", (ym, now.isoformat()))
            m = con.execute("SELECT * FROM monthly_export_month WHERE month=? AND told_at IS NULL AND tries<?", (ym, TRIES)).fetchone()
            if m is not None:
                months += int(_tell(con, "Sanjeevni - monthly exports", "All 3 monthly exports for %s are in" % month_name(ym),
                                    "exports-" + ym, "monthly_export_month", "month", ym, now))
        if new or looked or told or months:                            # quiet otherwise: no line a minute in the log
            log("monthly_exports %s tick %s: new %d, looked again %d, told %d, month set told %d"
                % (KIT, now.strftime("%d-%m %H:%M"), new, looked, told, months))
        return 0
    except Exception as ex:                                           # noqa: BLE001 -- a cron line never raises
        log("monthly_exports %s: tick failed (%s: %s)" % (KIT, ex.__class__.__name__, str(ex)[:120]))
        return 0
    finally:
        con.close()


# ---------------------------------------------------------------------------------------------------------------- the box
def _esc(v):
    return (str(v if v is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def box_html(con, today=None):
    """The Expiry watch page's box 'This month's exports' (English). Fail-soft: '' when the tables are not there yet."""
    today = today or now_ist().date()
    ym = today.strftime("%Y-%m")
    try:
        con.execute("SELECT 1 FROM monthly_export_seen LIMIT 1")
        st, complete = month_state(con, ym)
    except sqlite3.Error:
        return ""
    rows = []
    for t, nm in TYPES:
        x = st[t]
        g, nw = x["good"], x["newest"]
        if g is not None:
            extra = (" (whole shop, %s items)" % g["items"]) if t == "BATCH_STOCK" and g["items"] else ""
            line = '<span class="ok">&#10003; in %s%s</span>' % (_esc(dmon_hm(g["received_at"])), _esc(extra))
        elif nw is not None and nw["judged"] == "unread":
            line = '<span class="m">%s &middot; received, being checked</span>' % _esc(dmon_hm(nw["received_at"]))
        elif nw is not None:
            line = '<span class="bad">%s &middot; %s</span>' % (_esc(dmon_hm(nw["received_at"])), _esc(nw["words"] or nw["judged"]))
        else:
            line = '<span class="m">not yet this month</span>'
        rows.append('<tr><td>%s</td><td>%s</td></tr>' % (_esc(nm), line))
    badge = ('<span class="count">all 3 in</span>' if complete else
             '<span class="count amber">%d of 3</span>' % sum(1 for t, _n in TYPES if st[t]["good"] is not None))
    return ('<details%s><summary><h3>This month\'s exports &middot; %s</h3>%s</summary>'
            '<p class="what">The three monthly Marg exports -- you are told on your phone as each one reaches the server, and once more '
            'when all three are in.</p><div class="tbl"><table><tbody>%s</tbody></table></div></details>'
            % ("" if complete else " open", _esc(month_name(ym)), badge, "".join(rows)))


def show(db=DB_DEFAULT):
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    con.row_factory = sqlite3.Row
    try:
        for r in con.execute("SELECT type, month, judged, seeded, told_at IS NOT NULL told, sent FROM monthly_export_seen "
                             "WHERE type<>'OTHER' ORDER BY received_at DESC LIMIT 12"):
            print(dict(r))
        for r in con.execute("SELECT * FROM monthly_export_month ORDER BY month DESC LIMIT 3"):
            print(dict(r))
    except sqlite3.Error as ex:
        print("monthly_exports: nothing yet (%s)" % ex)
    finally:
        con.close()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "tick":
        sys.exit(tick())
    if cmd == "show":
        show()
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
