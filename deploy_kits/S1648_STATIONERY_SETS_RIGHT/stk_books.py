#!/usr/bin/env python3
"""stk_books.py -- S1646_STATIONERY_NUMBERS_RIGHT (Scan App S784, 26-Dec-2026). Kit 2 of S780_STATIONERY_REVIEW part 3: the
numbers right. Mounted LAST, from stk_counts.mount (one guarded line); if it cannot load, everything runs exactly as before. It
re-binds stationery's own functions by name (every reader looks them up when it is called):

  N0 (F-2447 / the parent's F-2370)  s1214_slips   -- the number IN USE of the OPD and X-ray slips is read inside the book the slip
                                       desk has open: the parent's slip_book.book_id (S1644) and its slip_book_log. Never MAX over the
                                       whole series. A copy without S1644's key is read exactly as before.
  B2 (F-2452)                         slip state    -- a voided slip is never 'used': every reader of the slip book counts state
                                       ok / missing only (the 30-day count too).
  N0                                  s1260_books   -- each print's numbers left: the books the desk has used are matched to the
                                       print they came from (the newest print made before the book began, else the oldest that
                                       holds its numbers); a book's highest number used marks its print's numbers up to it as gone;
                                       the print holding the open book is 'in use', a print with nothing used above it is stock, one
                                       below the open book is 'spare'. A print marked 'used' never counts (B3).
  B11                                 s1260_used_in -- Physio slips are counted from Bhati's register (physio_session), not the slip book.
  B5=C5                               s1214_model   -- the lab's books reach Remaining, 'lasts' and 'low': the Booking slip from NK's
                                       own records (stk_numbers.booking_state), the NK receipt book from the books not yet given
                                       (stk_give.state); so the order list, the home tile and the console see them (the
                                       one page's own rows keep their words: S1630's books left, S1634's 'With NK now').
  A5=B1 (F-2451)                      save_lines    -- a re-save keeps a line's numbers: its tie (stk_numfor / stk_numfor_part) moves to
                                       the new line of the same item; a line no longer on the paper lets its own prints go (voided)
                                       -- refused while a book of them is given out.
  A5                                  void_lines    -- a paper taken out of Stationery lets its own prints go the same way.
  A10=B8                              the print void (k1) -- voiding a print unties its line (the line asks again) and voids the
                                       books given from it.
  A9=B12                              _s1357_order_state -- a numbered order line typed as '2 books' or '200' closes when they come.
  data (his word 07:07 26-Dec)        'Receipt book — Clinic' retired (not used). And any tie left on a voided line by an earlier
                                       re-save moved to the paper's live line of the same item.

    python3 -B stk_books.py --data <assets.db> [--dry]     the installer's data step (once; again = nothing)
    python3 -B stk_books.py --undo <assets.db>             puts the data step back
    python3 -B stk_books.py --look <assets.db> <finance.db>   read only: each OPD / X-ray row's in use, Remaining, books -- old -> new
No number in this file."""
import datetime
import json
import re
import sqlite3
import sys
import threading

VERSION = "S1646"
MOUNTED = False
ST = None
AR = None
_OLD = {}
_HERE = threading.local()
LIVE = "state IN ('ok','missing')"
KEYED = ("opd", "xp")
RETIRE = "Receipt book — Clinic"
UNDO_DDL = ("CREATE TABLE IF NOT EXISTS stk_s1646_undo(id INTEGER PRIMARY KEY, tbl TEXT NOT NULL, rid INTEGER, what TEXT NOT NULL, "
            "old TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', undone_at TEXT NOT NULL DEFAULT '')")
WORDS = {"hang": "%s %s–%s has a book given out (%s–%s) — undo that book first. Nothing was saved.",
         "gone_print": "the paper's numbers are let go (%s)"}
PIECE_BOOKS = re.compile(r"^\s*(\d{1,4})\s*(books?|bundles?|pads?)?\s*$", re.I)


# ---------------------------------------------------------------------------------------------- small helpers
def _rows(db, sql, args=()):
    cur = db.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _cols(db, t):
    try:
        return {r[1] for r in db.execute("PRAGMA table_info(%s)" % t)}
    except sqlite3.Error:
        return set()


def _has(db, t):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def _live_state(c):
    return LIVE if "state" in _cols(c, "slip") else "1=1"


def _keyed(c, series):
    """The slip book's S1644 key, when it is there: (slip_book row, its book id) else (row or None, None)."""
    try:
        b = c.execute("SELECT * FROM slip_book WHERE series=?", (series,)).fetchone()
    except sqlite3.Error:
        return None, None
    if b is None:
        return None, None
    b = dict(zip([d[0] for d in c.execute("SELECT * FROM slip_book LIMIT 0").description], b))
    if "book_id" in b and b["book_id"] is not None and "book_id" in _cols(c, "slip") and _has(c, "slip_book_log"):
        return b, int(b["book_id"])
    return b, None


def in_use(c, series, since):
    """(the number in use in the open book, the slips written in the last 30 days), or None when the slip book cannot say."""
    st = _live_state(c)
    b, bid = _keyed(c, series)
    if bid is None:
        return None                                                  # no S1644 key (an old copy): the old reader stands, as before
    n = c.execute("SELECT MAX(slip_no) FROM slip WHERE series=? AND book_id=? AND slip_no BETWEEN ? AND ? AND %s" % st,
                  (series, bid, b["first_no"], b["last_no"])).fetchone()[0]
    if n is None:
        n = int(b["start_no"] if b.get("start_no") is not None else b["first_no"]) - 1
    if n is None:
        return None
    key = "COALESCE(book_id,0) || ':' || slip_no" if "book_id" in _cols(c, "slip") else "slip_no"
    m = c.execute("SELECT COUNT(DISTINCT %s) FROM slip WHERE series=? AND day>? AND %s" % (key, st), (series, since)).fetchone()[0]
    return int(n), int(m or 0)


# ---------------------------------------------------------------------------------------------- N0 + B2: the number in use
def s1214_slips(today):
    out = _OLD["s1214_slips"](today)                                  # S1357's: the physio register kept as it is
    c = ST._s1214_fin()
    if c is None:
        return out
    try:
        since = (today - datetime.timedelta(days=30)).isoformat()
        for s in KEYED:
            try:
                v = in_use(c, s, since)
            except sqlite3.Error:
                v = None
            if v is not None:
                out[s] = v
    finally:
        c.close()
    return out


def s1260_used_in(series, a, b):
    """How many numbers of [a, b] are used: the slip book (live slips only), or Bhati's register for Physio. None when unreadable."""
    c = ST._s1214_fin()
    if c is None:
        return None
    try:
        if series == "physio":
            return int(c.execute("SELECT COUNT(DISTINCT slip_no) FROM physio_session WHERE voided_at='' AND slip_no BETWEEN ? AND ?",
                                 (a, b)).fetchone()[0] or 0)
        return int(c.execute("SELECT COUNT(DISTINCT slip_no) FROM slip WHERE series=? AND slip_no BETWEEN ? AND ? AND %s" % _live_state(c),
                             (series, a, b)).fetchone()[0] or 0)
    except sqlite3.Error:
        return None
    finally:
        c.close()


def assign(prints, books):
    """[(print, book, (lo, hi))]: each book's numbers matched to the print they came from -- for every stretch of numbers a book
    shares with a print, the print among those holding that stretch that was made last on or before the book began; when none was
    made before it, the one made first."""
    out = []
    key = lambda p: ((p.get("day") or ""), p["id"])                    # noqa: E731
    for bk in books:
        began = (bk.get("began_day") or "")[:10]
        for p in prints:
            lo, hi = max(p["from_no"], bk["first_no"]), min(p["to_no"], bk["last_no"])
            if lo > hi:
                continue
            rivals = [q for q in prints if not (q["to_no"] < lo or q["from_no"] > hi)]
            before = [q for q in rivals if began and (q.get("day") or "")[:10] <= began]
            win = max(before, key=key) if before else min(rivals, key=key)
            if win["id"] == p["id"]:
                out.append((p, bk, (lo, hi)))
    return out


def books_keyed(c, r, pr, series, has_state):
    """S1644's books -> the row's 'books' line and true Remaining. pr: the item's live prints (state included)."""
    cur, bid = _keyed(c, series)
    books = _rows(c, "SELECT * FROM slip_book_log WHERE series=? ORDER BY id", (series,))
    st = _live_state(c)
    now = r.get("now")
    high = {}
    for p, bk, (lo, hi) in assign(pr, books):
        if bk["id"] == bid:
            h = now if now is not None else (int(cur["start_no"] if cur.get("start_no") is not None else cur["first_no"]) - 1)
            x = high.setdefault(p["id"], [None, False])
            x[1] = min(max(int(h), lo - 1), hi)                         # the open book: its own number in use is the whole story
            continue
        else:
            h = c.execute("SELECT MAX(slip_no) FROM slip WHERE book_id=? AND slip_no BETWEEN ? AND ? AND %s" % st, (bk["id"], lo, hi)).fetchone()[0]
            high.setdefault(p["id"], [None, False])
        if h is not None:
            h = min(int(h), hi)
            x = high[p["id"]]
            x[0] = h if x[0] is None else max(x[0], h)
    first_open = cur["first_no"] if (cur is not None and bid is not None) else None
    rem, parts = 0, []
    for p in pr:
        state = ((p.get("state") if has_state else "") or "")
        if state == "used":
            continue
        a, b = int(p["from_no"]), int(p["to_no"])
        h, open_ = high.get(p["id"], [None, False])
        if open_ is not False:
            left = b - open_
        else:
            left = b - max(a - 1, h if h is not None else a - 1)
        if open_ is not False:
            word = "in use"
        elif left <= 0:
            continue
        elif state == "spare" or (first_open is not None and b < first_open) or h is not None:
            word = "spare, below the one in use"
        else:
            word = ""
        rem += left
        tail = [x for x in (word, ("%s left" % ST._grp(left)) if word else "") if x]
        parts.append(({"in use": 0, "": 1}.get(word, 2), a, "%d–%d" % (a, b) + ((" (" + ", ".join(tail) + ")") if tail else "")))
    r["books"] = " · ".join(x[2] for x in sorted(parts))
    r["rem"] = rem
    r["lasts"] = (rem / r["used"]) if r.get("used") else None
    r["is_low"] = r.get("low") is not None and rem <= r["low"]


def s1260_books(db, num):
    meta = ST.s1214_meta(db)
    has = ST._s1260_has_state(db)
    prints = ST._s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at='' ORDER BY from_no, id")
    c = ST._s1214_fin()
    rest = []
    try:
        for r in num:
            series = ST.SLIP_SRC_S1214.get(ST._s1214_kind(meta, r["id"])[2])
            pr = [p for p in prints if p["item_id"] == r["id"]]
            if pr and series in KEYED and c is not None and _keyed(c, series)[1] is not None:
                try:
                    books_keyed(c, r, pr, series, has)
                    continue
                except sqlite3.Error as ex:
                    print("stk_books S1646: %s books by the old rule (%r)" % (series, ex), file=sys.stderr)
            rest.append(r)
    finally:
        if c is not None:
            c.close()
    if rest:
        _OLD["s1260_books"](db, rest)
    return num


# ---------------------------------------------------------------------------------------------- B5 = C5: the lab's books counted
def lab_rem(db, num):
    meta = ST.s1214_meta(db)
    sn, sg = sys.modules.get("stk_numbers"), sys.modules.get("stk_give")
    for r in num:
        if r.get("rem") is not None:
            continue
        src = ST._s1214_kind(meta, r["id"])[2]
        size = ST._s1357_book(src, r.get("name") or "")
        left = used = None
        if src == "lab_booking" and sn is not None and getattr(sn, "ST", None) is not None:
            bs = sn.booking_state(db, r["id"], size)
            if bs is not None:
                left, used = bs["left"], bs["month"]
        elif src == "nk_receipt" and sg is not None and getattr(sg, "ST", None) is not None:
            s2 = sg.state(db, r["id"], size)
            left, used = s2["left"], s2["n30"] * size
        if left is None:
            continue
        rem = left * size
        r["rem"], r["used"] = rem, used
        r["lasts"] = (rem / used) if used else None
        r["is_low"] = r.get("low") is not None and rem <= r["low"]
    return num


def s1214_model(db):
    m = _OLD["s1214_model"](db)
    if getattr(_HERE, "one_page", False):                          # the one page's rows keep their own words (S1630, S1634)
        return m
    try:
        lab_rem(db, m.get("num") or [])
        if "low_n" in m:
            m["low_n"] = len([r for k in ("num", "cnt", "reg") for r in (m.get(k) or []) if r.get("is_low")])
    except Exception as ex:                                          # noqa: BLE001
        print("stk_books S1646: the lab's books left out of Remaining (%r)" % ex, file=sys.stderr)
    return m


def s1357_issue_rows(db, ok):
    _HERE.one_page = True
    try:
        return _OLD["s1357_issue_rows"](db, ok)
    finally:
        _HERE.one_page = False


# ---------------------------------------------------------------------------------------------- A5 / A10: the ties
def ties_of(db, lid):
    """[(print id, how 'new' / 'taken')] every print a line's numbers hold."""
    out = []
    if _has(db, "stk_numfor_part"):
        out += [(r[0], r[1]) for r in db.execute("SELECT print_id, how FROM stk_numfor_part WHERE line_id=?", (lid,))]
    if _has(db, "stk_numfor"):
        r = db.execute("SELECT print_id, how FROM stk_numfor WHERE line_id=?", (lid,)).fetchone()
        if r and r[0] is not None and r[0] not in [x[0] for x in out]:
            out.append((r[0], "new" if r[1] == "print" else "taken"))
    return out


def tied_lines(db, b):
    if not _has(db, "stk_numfor"):
        return []
    return _rows(db, "SELECT l.id, l.item_id, l.line_no, l.side FROM stationery_line l JOIN stk_numfor f ON f.line_id=l.id "
                     "WHERE l.bill_id=? AND l.bill_created_at=? AND l.voided_at='' ORDER BY l.line_no, l.id", (b["id"], b["created_at"] or ""))


def _hanging(db, lid):
    """The first book given out from a print this line made, or None."""
    if not _has(db, "stk_book_issue"):
        return None
    for pid, how in ties_of(db, lid):
        if how != "new":
            continue
        p = db.execute("SELECT item_id, from_no, to_no FROM stk_print WHERE id=?", (pid,)).fetchone()
        if p is None:
            continue
        g = db.execute("SELECT from_no, to_no FROM stk_book_issue WHERE voided_at='' AND (print_id=? OR (item_id=? AND from_no BETWEEN ? AND ?)) "
                       "ORDER BY from_no LIMIT 1", (pid, p[0], p[1], p[2])).fetchone()
        if g:
            return (p[1], p[2], g[0], g[1])
    return None


def untie(db, lid, let_go, who, now, why):
    """The line's numbers let go: the tie rows deleted (kept in the audit); its own new prints voided when let_go."""
    t = ties_of(db, lid)
    voided = []
    if let_go:
        for pid, how in t:
            if how == "new" and db.execute("UPDATE stk_print SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (now, who, pid)).rowcount:
                voided.append(pid)
    db.execute("DELETE FROM stk_numfor WHERE line_id=?", (lid,))
    if _has(db, "stk_numfor_part"):
        db.execute("DELETE FROM stk_numfor_part WHERE line_id=?", (lid,))
    ST._audit(db, "stationery_numbers_untied", {"line": lid, "ties": t, "voided": voided, "why": why, "by": VERSION})
    return voided


def _move(db, old, new):
    db.execute("UPDATE stk_numfor SET line_id=? WHERE line_id=?", (new, old))
    if _has(db, "stk_numfor_part"):
        db.execute("UPDATE stk_numfor_part SET line_id=? WHERE line_id=?", (new, old))


def _match(db, b, before):
    """Each tied line of the paper before a re-save -> the paper's live line of the same item now (same line number first)."""
    after = _rows(db, "SELECT id, item_id, line_no, side FROM stationery_line WHERE bill_id=? AND bill_created_at=? AND voided_at='' "
                      "ORDER BY line_no, id", (b["id"], b["created_at"] or ""))
    tied_now = {r[0] for r in db.execute("SELECT line_id FROM stk_numfor")}
    free = [x for x in after if x["id"] not in tied_now]
    pairs, lost = [], []
    for o in before:
        cand = [x for x in free if x["item_id"] == o["item_id"]]
        pick = next((x for x in cand if x["line_no"] == o["line_no"]), None) or (cand[0] if cand else None)
        if pick is None:
            lost.append(o)
        else:
            free.remove(pick)
            pairs.append((o, pick))
    return pairs, lost


def save_lines(db, b, lines, who=None):
    before = tied_lines(db, b)
    if before:
        keep = set()
        for x in (lines or []):
            v = str((x or {}).get("item") or "").strip() if isinstance(x, dict) else ""
            if v.isdigit():
                keep.add(int(v))
        for o in before:
            if o["item_id"] not in keep:
                h = _hanging(db, o["id"])
                if h:
                    name = (db.execute("SELECT name FROM stationery_item WHERE id=?", (o["item_id"],)).fetchone() or ["?"])[0]
                    raise ValueError(WORDS["hang"] % (name, h[0], h[1], h[2], h[3]))
    out = _OLD["save_lines"](db, b, lines, who)
    if before:
        pairs, lost = _match(db, b, [o for o in before if db.execute("SELECT voided_at FROM stationery_line WHERE id=?", (o["id"],)).fetchone()[0]])
        w, now = (ST._who() if who is None else who), ST._now()
        for o, n in pairs:
            _move(db, o["id"], n["id"])
        if pairs:
            ST._audit(db, "stationery_numbers_kept", {"bill": b["id"], "moved": [[o["id"], n["id"]] for o, n in pairs], "by": VERSION})
        for o in lost:
            untie(db, o["id"], True, w, now, "the line is no longer on the paper")
    return out


def void_lines(db, b, who=None, why=""):
    before = tied_lines(db, b)
    for o in before:
        h = _hanging(db, o["id"])
        if h:
            name = (db.execute("SELECT name FROM stationery_item WHERE id=?", (o["item_id"],)).fetchone() or ["?"])[0]
            raise ValueError(WORDS["hang"] % (name, h[0], h[1], h[2], h[3]))
    n = _OLD["void_lines"](db, b, who, why)
    if n and before:
        w, now = (ST._who() if who is None else who), ST._now()
        for o in before:
            untie(db, o["id"], True, w, now, "the paper left Stationery: %s" % (why or ""))
    return n


def after_print_void(db, pid, who, now):
    """A10: a print voided by hand -- the line it was tied to asks again; the books given from it are voided."""
    if db.execute("SELECT 1 FROM stk_print WHERE id=? AND voided_at<>''", (pid,)).fetchone() is None:
        return 0
    n = 0
    lids = set()
    if _has(db, "stk_numfor_part"):
        lids |= {r[0] for r in db.execute("SELECT line_id FROM stk_numfor_part WHERE print_id=?", (pid,))}
    if _has(db, "stk_numfor"):
        lids |= {r[0] for r in db.execute("SELECT line_id FROM stk_numfor WHERE print_id=?", (pid,))}
    for lid in sorted(lids):
        untie(db, lid, False, who, now, "print %d voided" % pid)
        n += 1
    if _has(db, "stk_book_issue"):
        p = db.execute("SELECT item_id, from_no, to_no FROM stk_print WHERE id=?", (pid,)).fetchone()
        n += db.execute("UPDATE stk_book_issue SET voided_at=?, voided_by=? WHERE voided_at='' AND (print_id=? OR (item_id=? AND from_no BETWEEN ? AND ?))",
                        (now, who, pid, p[0], p[1], p[2])).rowcount
    return n


def _void_view(orig):
    def v():
        from flask import request
        rv = orig()
        try:
            if (request.form.get("what") or "") == "print":
                db = AR.get_db()
                pid = int(request.form.get("id") or 0)
                if after_print_void(db, pid, ST._who(), ST._now()):
                    db.commit()
        except Exception as ex:                                      # noqa: BLE001
            print("stk_books S1646: after the print void (%r)" % ex, file=sys.stderr)
        return rv
    v.__name__ = getattr(orig, "__name__", "s1646_void")
    v._s1646 = True
    return v


# ---------------------------------------------------------------------------------------------- A9 = B12: '2 books' on an order
def _count_of(text, size):
    m = PIECE_BOOKS.match(text or "")
    if not m:
        return None
    n = int(m.group(1))
    return n * size if (m.group(2) or n <= 100) else n


def _s1357_order_state(db, o, paper=None, extra=None, prints=None):
    try:
        ls = json.loads(o.get("lines") or "[]") if hasattr(o, "get") else json.loads(o["lines"] or "[]")
        moved = False
        meta = None
        for l in ls:
            if l.get("num") and l.get("count") is None:
                if meta is None:
                    meta = ST.s1214_meta(db)
                size = ST._s1357_book(ST._s1214_kind(meta, l.get("item_id"))[2], l.get("name") or "")
                n = _count_of(l.get("text"), size)
                if n:
                    l["count"] = n
                    moved = True
        if moved:
            o = dict(o)
            o["lines"] = json.dumps(ls, ensure_ascii=False)
    except Exception as ex:                                          # noqa: BLE001
        print("stk_books S1646: order line as typed (%r)" % ex, file=sys.stderr)
    return _OLD["_s1357_order_state"](db, o, paper, extra, prints)


# ---------------------------------------------------------------------------------------------- the mount
NAMES = ("s1214_slips", "s1260_used_in", "s1260_books", "s1214_model", "save_lines", "void_lines", "_s1357_order_state", "s1357_issue_rows")


def bind(st):
    global ST
    if _OLD:
        return
    ST = st
    for n in NAMES:
        _OLD[n] = getattr(st, n)
    st.s1214_slips = s1214_slips
    st.s1260_used_in = s1260_used_in
    st.s1260_books = s1260_books
    st.s1214_model = s1214_model
    st.save_lines = save_lines
    st.void_lines = void_lines
    st._s1357_order_state = _s1357_order_state
    s1357_issue_rows._s1625 = s1357_issue_rows._s1634 = True          # the wrappers already sit inside it
    st.s1357_issue_rows = s1357_issue_rows


def mount(st, ar):
    global MOUNTED, AR
    if MOUNTED:
        return VERSION
    AR = ar
    bind(st)
    vf = ar.app.view_functions
    if "s1214_void" in vf and not getattr(vf["s1214_void"], "_s1646", False):
        vf["s1214_void"] = _void_view(vf["s1214_void"])
    MOUNTED = True
    try:                                                             # S1648: the sets and the stock words (its own file, mounted after this one)
        import stk_sets as _stk_sets_s1648
        _stk_sets_s1648.mount(st, ar)
    except Exception as _ex_s1648:                                   # noqa: BLE001
        print("stk_books S1648: stk_sets NOT mounted (%r)" % _ex_s1648, file=sys.stderr)
    return VERSION


# ---------------------------------------------------------------------------------------------- the data step (installer, once)
def _now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")


def data_step(path, dry=False):
    """The 'Receipt book — Clinic' row retired; ties stranded on voided lines moved to the paper's live line. Returns the words."""
    con = sqlite3.connect(path, timeout=30)
    con.row_factory = sqlite3.Row
    out = []
    try:
        con.execute("BEGIN IMMEDIATE")
        con.execute(UNDO_DDL)
        now = _now()
        for r in con.execute("SELECT id FROM stationery_item WHERE name=? AND active=1", (RETIRE,)).fetchall():
            con.execute("UPDATE stationery_item SET active=0 WHERE id=?", (r["id"],))
            con.execute("INSERT INTO stk_s1646_undo(tbl, rid, what, old, at) VALUES('stationery_item', ?, 'retired', '1', ?)", (r["id"], now))
            out.append("retired: %s (item %d)" % (RETIRE, r["id"]))
        if _has(con, "stk_numfor"):
            stranded = con.execute("SELECT f.line_id, l.bill_id, l.bill_created_at, l.item_id, l.line_no FROM stk_numfor f "
                                   "JOIN stationery_line l ON l.id=f.line_id WHERE l.voided_at<>''").fetchall()
            for s in stranded:
                tied = {r[0] for r in con.execute("SELECT line_id FROM stk_numfor")}
                cand = [x for x in con.execute("SELECT id, line_no FROM stationery_line WHERE bill_id=? AND bill_created_at=? AND item_id=? "
                                               "AND voided_at='' ORDER BY line_no, id", (s["bill_id"], s["bill_created_at"], s["item_id"])).fetchall()
                        if x["id"] not in tied]
                pick = next((x for x in cand if x["line_no"] == s["line_no"]), None) or (cand[0] if cand else None)
                if pick is None:
                    out.append("left: line %d's numbers (its paper has no live line of that item)" % s["line_id"])
                    continue
                con.execute("UPDATE stk_numfor SET line_id=? WHERE line_id=?", (pick["id"], s["line_id"]))
                if _has(con, "stk_numfor_part"):
                    con.execute("UPDATE stk_numfor_part SET line_id=? WHERE line_id=?", (pick["id"], s["line_id"]))
                con.execute("INSERT INTO stk_s1646_undo(tbl, rid, what, old, at) VALUES('stk_numfor', ?, 'moved', ?, ?)", (pick["id"], str(s["line_id"]), now))
                out.append("moved: line %d's numbers -> line %d" % (s["line_id"], pick["id"]))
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
        if not _has(con, "stk_s1646_undo"):
            con.rollback()
            return ["nothing to undo"]
        now = _now()
        for u in con.execute("SELECT * FROM stk_s1646_undo WHERE undone_at='' ORDER BY id DESC").fetchall():
            if u["what"] == "retired":
                con.execute("UPDATE stationery_item SET active=1 WHERE id=?", (u["rid"],))
            elif u["what"] == "moved":
                con.execute("UPDATE stk_numfor SET line_id=? WHERE line_id=?", (int(u["old"]), u["rid"]))
                if _has(con, "stk_numfor_part"):
                    con.execute("UPDATE stk_numfor_part SET line_id=? WHERE line_id=?", (int(u["old"]), u["rid"]))
            con.execute("UPDATE stk_s1646_undo SET undone_at=? WHERE id=?", (now, u["id"]))
            out.append("undone: %s %s" % (u["what"], u["rid"]))
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return out or ["nothing to undo"]


def look(path, fin=None):
    """Read only: each OPD / X-ray numbered row -- the number in use and the books line, by the old rules and by these (the app's
    own functions on `path` = assets.db and the parent's finance.db, both opened read only)."""
    import os
    if fin:
        os.environ["FINANCE_DB_FOR_STOCK"] = fin
    import stationery as st
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    meta = st.s1214_meta(db)
    rows = [i for i in st.item_rows(db, active_only=True) if st._s1214_kind(meta, i["id"])[0] == "numbered"
            and st.SLIP_SRC_S1214.get(st._s1214_kind(meta, i["id"])[2]) in KEYED]
    today = st._today()

    def run():
        sl = st.s1214_slips(today)
        out = []
        for i in rows:
            s = st.SLIP_SRC_S1214[st._s1214_kind(meta, i["id"])[2]]
            now, used = sl.get(s, (None, None))
            r = {"id": i["id"], "name": i["name"], "now": now, "used": used, "low": i["low_level"]}
            st.s1260_books(db, [r])
            out.append(r)
        return out
    old = run()
    bind(st)
    new = run()
    db.close()
    return ["%s: in use %s -> %s; Remaining %s -> %s; books %s" % (a["name"], a["now"], b["now"], a.get("rem"), b.get("rem"), b.get("books") or "-")
            for a, b in zip(old, new)] or ["no OPD / X-ray numbered row"]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--data"] and len(a) >= 2:
        print("\n".join(data_step(a[1], dry="--dry" in a)))
    elif a[:1] == ["--look"] and len(a) >= 2:
        print(" | ".join(look(a[1], a[2] if len(a) >= 3 else None)))
    elif a[:1] == ["--undo"] and len(a) >= 2:
        print("\n".join(undo_step(a[1])))
    else:
        print(__doc__)
        sys.exit(2)
