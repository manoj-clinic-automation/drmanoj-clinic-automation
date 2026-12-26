#!/usr/bin/env python3
"""stk_sets.py -- S1648_STATIONERY_SETS_RIGHT (Scan App S784, 26-Dec-2026). Kit 3 of S780_STATIONERY_REVIEW part 3, its first half:
the monthly sets and the stock words right. Mounted LAST, from stk_books.mount (one guarded line); if it cannot load, everything
runs exactly as before. It re-binds stationery's own functions and two of its doors by name:

  C1 (F-2449)  a set issued for a month ahead -- its issue lines carry that month's first day (their moment stays the moment they
               left the shelf, so the stock is as before); every reader of 'this month', 'used in 30 days' and the demand order
               then counts it in its own month, and the 30-day readers stop at today (_s1215_use30, _s1356_used30).
  C15          voiding a month's set says, line by line, whether the stock goes back up or a later count stands -- as the void of
               one issue already does.
  C10          an item never counted, received or issued says 'not counted yet' on the one page and the console, not 'stock nil'.
  data         the set issues already made for a month ahead get that month's day (old days kept in stk_s1648_undo).

    python3 -B stk_sets.py --data <assets.db> [--dry]     the installer's data step (once; again = nothing)
    python3 -B stk_sets.py --undo <assets.db>             puts the data step back
    python3 -B stk_sets.py --look <assets.db>             read only: the set issues ahead, and C17 -- two live set lines for one
                                                          place and item (expected none)
No number in this file."""
import datetime
import json
import sqlite3
import sys

VERSION = "S1648"
MOUNTED = False
ST = None
AR = None
_OLD = {}
UNDO_DDL = ("CREATE TABLE IF NOT EXISTS stk_s1648_undo(id INTEGER PRIMARY KEY, tbl TEXT NOT NULL, rid INTEGER, what TEXT NOT NULL, "
            "old TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', undone_at TEXT NOT NULL DEFAULT '')")
NOT_YET = "not counted yet"


def _rows(db, sql, args=()):
    cur = db.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _ahead(ym, day):
    return bool(ym) and len(ym) >= 7 and ym[:7] > (day or "")[:7]


def date_ahead(db, set_ids):
    """C1: each set issue of these ids made for a later month than the day it was made -- its live lines get the month's first day."""
    n = 0
    for s in _rows(db, "SELECT id, ym, day, moves FROM stk_set_issue WHERE id IN (%s)" % ",".join("?" * len(set_ids)), list(set_ids)) if set_ids else []:
        if not _ahead(s["ym"], s["day"]):
            continue
        for m in json.loads(s["moves"] or "[]"):
            n += db.execute("UPDATE stationery_move SET day=? WHERE id=? AND voided_at='' AND day<>?", (s["ym"][:7] + "-01", m, s["ym"][:7] + "-01")).rowcount
    return n


# ---------------------------------------------------------------------------------------------- C1: the readers
def _s1215_use30(db, iid):
    today = ST._today().isoformat()
    since = (ST._today() - datetime.timedelta(days=30)).isoformat()
    return sum(r["qty"] or 0 for r in ST._s1214_rows(db, "SELECT qty FROM stationery_move WHERE item_id=? AND voided_at='' AND day>? AND day<=? "
                                                        "AND COALESCE(by_whom,'')<>?", (iid, since, today, ST.HISTORY_BY)))


def _s1356_used30(db):
    today = ST._today().isoformat()
    since = (ST._today() - datetime.timedelta(days=30)).isoformat()
    out = {}
    for r in db.execute("SELECT item_id, SUM(qty) FROM stationery_move WHERE voided_at='' AND COALESCE(by_whom,'')<>? AND day>? AND day<=? "
                        "GROUP BY item_id", (ST.HISTORY_BY, since, today)).fetchall():
        out[r[0]] = r[1] or 0
    return out


def _issue_view(orig):
    def v():
        db = AR.get_db()
        top = db.execute("SELECT COALESCE(MAX(id), 0) FROM stk_set_issue").fetchone()[0]
        rv = orig()
        try:
            ids = [r[0] for r in db.execute("SELECT id FROM stk_set_issue WHERE id>? AND voided_at=''", (top,))]
            if ids and date_ahead(db, ids):
                ST._audit(db, "stationery_set_ahead_dated", {"sets": ids, "by": VERSION})
                db.commit()
        except Exception as ex:                                      # noqa: BLE001
            print("stk_sets S1648: the month ahead not dated (%r)" % ex, file=sys.stderr)
        return rv
    v.__name__ = getattr(orig, "__name__", "s1648_issue")
    v._s1648 = True
    return v


# ---------------------------------------------------------------------------------------------- C15: the set's void
def unissue_post():
    """The owner voids a month's set issue: every issue line of it voided (kept); the words say what the stock does."""
    from flask import flash, request
    db = AR.get_db()
    try:
        sid = int(request.form.get("sid") or 0)
    except ValueError:
        sid = 0
    r = db.execute("SELECT * FROM stk_set_issue WHERE id=? AND voided_at=''", (sid,)).fetchone()
    if r is None:
        flash("That issue is not there or was already voided.")
        return ST._s1215_back()
    ids = json.loads(r["moves"] or "[]")
    back = stood = 0
    now, who = ST._now(), ST._who()
    for m in ids:
        mv = db.execute("SELECT item_id, ts FROM stationery_move WHERE id=? AND voided_at=''", (m,)).fetchone()
        if mv is None:
            continue
        lc = db.execute("SELECT MAX(ts) FROM stationery_count WHERE item_id=?", (mv["item_id"],)).fetchone()[0]
        if lc is not None and mv["ts"] <= lc:
            stood += 1
        else:
            back += 1
        db.execute("UPDATE stationery_move SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (now, who, m))
    db.execute("UPDATE stk_set_issue SET voided_at=?, voided_by=? WHERE id=?", (now, who, sid))
    ST._audit(db, "stationery_set_issue_voided", {"id": sid, "moves": ids, "back": back, "count_stands": stood, "by": VERSION})
    db.commit()
    bits = []
    if back:
        bits.append("%d line%s back on the shelf" % (back, "" if back == 1 else "s"))
    if stood:
        bits.append("%d made before the latest count, so the stock does not change — the count stands" % stood)
    flash("Voided — %s's set for %s (%s)." % (ST.SET_WORD_S1215.get(r["place"], r["place"]), ST._ym_word(r["ym"]), "; ".join(bits) or "no live line"))
    return ST._s1215_back()


# ---------------------------------------------------------------------------------------------- C10: 'not counted yet'
def touched(db):
    out = set()
    for sql in ("SELECT DISTINCT item_id FROM stationery_count", "SELECT DISTINCT item_id FROM stationery_line WHERE voided_at=''",
                "SELECT DISTINCT item_id FROM stk_recv WHERE COALESCE(voided_at,'')=''", "SELECT DISTINCT item_id FROM stationery_move WHERE voided_at=''"):
        try:
            out |= {r[0] for r in db.execute(sql)}
        except sqlite3.Error:
            pass
    return out


def s1357_issue_rows(db, ok):
    reg, prn = _OLD["s1357_issue_rows"](db, ok)
    try:
        t = touched(db)
        for r in reg:
            if r.get("nil") and r["id"] not in t:
                r["nil"] = False
                r["stock_text"] = NOT_YET
    except Exception as ex:                                          # noqa: BLE001
        print("stk_sets S1648: 'not counted yet' left out (%r)" % ex, file=sys.stderr)
    return reg, prn


# ---------------------------------------------------------------------------------------------- the mount
NAMES = ("_s1215_use30", "_s1356_used30", "s1357_issue_rows")


def bind(st):
    global ST
    if _OLD:
        return
    ST = st
    for n in NAMES:
        _OLD[n] = getattr(st, n)
    st._s1215_use30 = _s1215_use30
    st._s1356_used30 = _s1356_used30
    s1357_issue_rows._s1625 = s1357_issue_rows._s1634 = True
    st.s1357_issue_rows = s1357_issue_rows


def mount(st, ar):
    global MOUNTED, AR
    if MOUNTED:
        return VERSION
    AR = ar
    bind(st)
    vf = ar.app.view_functions
    if "s1215_issue" in vf and not getattr(vf["s1215_issue"], "_s1648", False):
        vf["s1215_issue"] = _issue_view(vf["s1215_issue"])
    if "s1215_unissue" in vf:
        vf["s1215_unissue"] = ar.owner_required(unissue_post)
    try:                                                              # S1651: the X-ray envelopes counted right (C9, C12)
        import stk_env as _stk_env_s1651                              # noqa: PLC0415
        _stk_env_s1651.mount(st, ar)
    except Exception as _ex_s1651:                                    # noqa: BLE001 -- everything as before
        print("stk_sets S1651: stk_env NOT mounted (%r)" % _ex_s1651, file=sys.stderr)
    MOUNTED = True
    return VERSION


# ---------------------------------------------------------------------------------------------- the data step (installer, once)
def _now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")


def data_step(path, dry=False):
    con = sqlite3.connect(path, timeout=30)
    con.row_factory = sqlite3.Row
    out = []
    try:
        con.execute("BEGIN IMMEDIATE")
        con.execute(UNDO_DDL)
        now = _now()
        for s in con.execute("SELECT id, place, ym, day, moves FROM stk_set_issue WHERE voided_at=''").fetchall():
            if not _ahead(s["ym"], s["day"]):
                continue
            d1 = s["ym"][:7] + "-01"
            n = 0
            for m in json.loads(s["moves"] or "[]"):
                r = con.execute("SELECT day FROM stationery_move WHERE id=? AND voided_at=''", (m,)).fetchone()
                if r is None or r["day"] == d1:
                    continue
                con.execute("INSERT INTO stk_s1648_undo(tbl, rid, what, old, at) VALUES('stationery_move', ?, 'day', ?, ?)", (m, r["day"], now))
                con.execute("UPDATE stationery_move SET day=? WHERE id=?", (d1, m))
                n += 1
            if n:
                out.append("dated: %s's set for %s, %d line%s (made %s)" % (s["place"], s["ym"][:7], n, "" if n == 1 else "s", s["day"]))
        if dry:
            con.rollback()
        else:
            con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return out or ["nothing to do"]


def undo_step(path):
    con = sqlite3.connect(path, timeout=30)
    con.row_factory = sqlite3.Row
    out = []
    try:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("SELECT 1 FROM sqlite_master WHERE name='stk_s1648_undo'").fetchone():
            con.rollback()
            return ["nothing to undo"]
        now = _now()
        for u in con.execute("SELECT * FROM stk_s1648_undo WHERE undone_at='' ORDER BY id DESC").fetchall():
            con.execute("UPDATE stationery_move SET day=? WHERE id=?", (u["old"], u["rid"]))
            con.execute("UPDATE stk_s1648_undo SET undone_at=? WHERE id=?", (now, u["id"]))
            out.append("undone: move %d" % u["rid"])
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return ["undone: %d line%s" % (len(out), "" if len(out) == 1 else "s")] if out else ["nothing to undo"]


def look(path):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        ah = [s for s in con.execute("SELECT id, place, ym, day, moves FROM stk_set_issue WHERE voided_at=''").fetchall() if _ahead(s["ym"], s["day"])]
        two = con.execute("SELECT place, item_id, COUNT(*) FROM stk_set WHERE COALESCE(removed_at,'')='' GROUP BY 1, 2 HAVING COUNT(*)>1").fetchall()
    finally:
        con.close()
    return ["set issues for a month ahead: %d (%s)" % (len(ah), ", ".join("%s %s made %s" % (s["place"], s["ym"][:7], s["day"]) for s in ah) or "none"),
            "C17 two live set lines for one place and item: %d%s" % (len(two), (" (" + ", ".join("%s/%s x%d" % tuple(t) for t in two) + ")") if two else "")]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--data"] and len(a) >= 2:
        print("\n".join(data_step(a[1], dry="--dry" in a)))
    elif a[:1] == ["--undo"] and len(a) >= 2:
        print("\n".join(undo_step(a[1])))
    elif a[:1] == ["--look"] and len(a) >= 2:
        print(" | ".join(look(a[1])))
    else:
        print(__doc__)
        sys.exit(2)
