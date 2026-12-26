#!/usr/bin/env python3
"""stk_counts.py -- S1642_STATIONERY_COUNTS_RIGHT (Scan App S782, 26-Dec-2026). Kit 1 of S780_STATIONERY_REVIEW part 3:
the stationery stock counts right. Mounted LAST from stationery.py (one guarded block, S1642); if it cannot load, everything
runs exactly as before. It re-binds stationery's own functions by name (every reader looks them up when it is called):

  A1 (F-2446)  _counted_sql   -- one rule: a clinic-side line on a live Stationery paper (as before) OR an NK-side line of an item
                                 kept at the lab (stk_meta place 'lab') on a live Stationery paper or a live NK Pathology
                                 (lab_purchase) paper; and never a line on a paper that is a supplier statement's bill.
  A2           save_lines     -- a listed supplier's BILL or estimate sorted into Stationery & packaging gets no stock lines (its
                                 goods are counted from the challans); any it had are voided, with the words.
  A3 (F-2448)  the line's clock -- a line's ts is the noon (IST) of its own day when that day is earlier than the day it was
                                 sorted: two triggers on stationery_line (made by the data step) + the data step re-stamping
                                 the lines already there (old values kept in stk_s1642_undo).
  C2/B10 (F-2450) issue       -- a counted or numbered item is never issued (refused with the words); a monthly set skips such
                                 a line (shown 'counted monthly, not issued'); the set editor offers regular items only.
  A4           to_sort / the sort save -- an item kept in packets of N is pre-filled with the unit READ from the paper, so the
                                 packet check asks; the check's words reach the staff login too (English).
  C7/A9        orders         -- what came for an order is what was sorted AFTER the order was made (the order's own moment,
                                 not its midnight); a numbered item by the prints made after it (or tied to a line sorted
                                 after it); the numbered suggestion is books x the book's size of the last challan line.
  C6           stk_set_issue  -- one live issue per place and month (a unique index, made by the data step when the live
                                 rows allow it).
  C8           item_used      -- prints, receipts without a paper, set lines, use names, shelf records and books given count.
  C13          count / save_count -- a second count of an item on the same day replaces the first (the Lab shelf too); the
                                 data step merges the same-day pairs already there (kept in stk_s1642_undo).
  data (his word 07:07 26-Dec) -- the NK Ayushman pad's 26-Oct challan line (B-0235, 2,000) is lifted from its void as an NK
                                 line on its paper's date; the 07-Dec hand entry stays.

    python3 -B stk_counts.py --data <assets.db> [--dry]     the installer's data step (once; again = nothing)
    python3 -B stk_counts.py --undo <assets.db>             puts the data step back (triggers and index dropped)
    python3 -B stk_counts.py --look <assets.db> [--after <copy>]  read only: each item's stock, old rules / these (after the data step)
"""
import json
import sqlite3
import sys
import time

VERSION = "S1642"
MOUNTED = False
ST = None
_OLD = {}
UNDO_DDL = ("CREATE TABLE IF NOT EXISTS stk_s1642_undo(id INTEGER PRIMARY KEY, tbl TEXT NOT NULL, rid INTEGER, what TEXT NOT NULL, "
            "old TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', undone_at TEXT NOT NULL DEFAULT '')")
LAB_LANE = "(b.dup_of IS NULL AND b.status<>'rejected' AND COALESCE(b.lane,'')='lab_purchase')"
_DAYOK = "NEW.voided_at='' AND NEW.day GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*' AND substr(NEW.day,1,10) < date(NEW.ts,'unixepoch','+330 minutes')"
_RESTAMP = "UPDATE stationery_line SET ts=CAST(strftime('%s', substr(NEW.day,1,10)||' 06:30:00') AS REAL) WHERE id=NEW.id;"
TRIGGERS = (("s1642_line_day_ins", "CREATE TRIGGER IF NOT EXISTS s1642_line_day_ins AFTER INSERT ON stationery_line WHEN " + _DAYOK +
             " BEGIN " + _RESTAMP + " END"),
            ("s1642_line_day_upd", "CREATE TRIGGER IF NOT EXISTS s1642_line_day_upd AFTER UPDATE OF day ON stationery_line WHEN " + _DAYOK +
             " BEGIN " + _RESTAMP + " END"))
SET_INDEX = ("s1642_set_once", "CREATE UNIQUE INDEX IF NOT EXISTS s1642_set_once ON stk_set_issue(place, ym) WHERE voided_at=''")
USED_TABLES = ("stk_print", "stk_recv", "stk_set", "stk_use", "stk_shelf", "stk_shelf_count", "stk_book_issue", "stk_hist")
AYUSHMAN = ("NK Ayushman pad", "B-0235", 2000)
NOT_ISSUED = {"counted": "%s is counted every month, never issued: its use is worked out from the counts. Nothing was saved.",
              "numbered": "%s is a numbered book, never issued: its use is read from the numbers written. Nothing was saved."}


# ---------------------------------------------------------------------------------------------- small helpers
def _cols(db, t):
    try:
        return {r[1] for r in db.execute("PRAGMA table_info(%s)" % t)}
    except sqlite3.Error:
        return set()


def _kind(db, iid):
    try:
        return ST._s1214_kind(ST.s1214_meta(db), iid)[0]
    except Exception:                                                # noqa: BLE001
        return "regular"


def _rows(db, sql, args=()):
    try:
        return [dict(r) for r in db.execute(sql, args)]
    except sqlite3.Error:
        return []


# ---------------------------------------------------------------------------------------------- A1 + A2 (read side)
def counted_sql(db):
    """The one WHERE over stationery_line l JOIN bills b for every reader of the stock (F-2446)."""
    paper = ST._paper_sql(db, "b")
    lc = _cols(db, "stationery_line")
    side = "COALESCE(l.side,'clinic')" if "side" in lc else "'clinic'"
    rule = "(%s='clinic' AND %s)" % (side, paper)
    if _cols(db, "stk_meta"):
        rule = "(%s OR (%s='nk' AND l.item_id IN (SELECT m.item_id FROM stk_meta m WHERE m.place='lab') AND (%s OR %s)))" % (rule, side, paper, LAB_LANE)
    sc = _cols(db, "stationery_stmt")
    stmt = ""
    if "bill_id" in sc:
        on = "s.bill_id=b.id" + (" OR s.nk_bill_id=b.id" if "nk_bill_id" in sc else "")
        stmt = " AND NOT EXISTS (SELECT 1 FROM stationery_stmt s WHERE COALESCE(s.voided_at,'')='' AND (%s))" % on
    return "l.voided_at='' AND l.item_id IS NOT NULL AND l.not_stock=0 AND l.qty IS NOT NULL AND " + rule + stmt


def _stmt_bills(db):
    sc = _cols(db, "stationery_stmt")
    if "bill_id" not in sc:
        return set()
    cols = "bill_id" + (", nk_bill_id" if "nk_bill_id" in sc else "")
    out = set()
    for r in _rows(db, "SELECT %s FROM stationery_stmt WHERE COALESCE(voided_at,'')=''" % cols):
        out |= {v for v in r.values() if v}
    return out


def account_rows(db, keys=None):
    """A2: a statement's own bill is never a line of the account (its goods are the challans' lines)."""
    rows = _OLD["account_rows"](db, keys)
    sb = _stmt_bills(db)
    return [r for r in rows if r.get("bid") not in sb] if sb else rows


def listed_bill(db, b):
    try:
        return (b["doc_kind"] or "") in ("bill", "estimate") and ST.is_listed(db, b["vendor"])
    except Exception:                                                # noqa: BLE001
        return False


def save_lines(db, b, lines, who=None):
    """A2 (write side): a listed supplier's bill or estimate gets no stationery lines."""
    if lines and listed_bill(db, b):
        msg = ("Stationery: %s is %s's bill — its goods are counted from the challans, never twice; join it to the month's statement "
               "on the Stationery page." % (ST._stamp_of(b), (b["vendor"] or "the supplier").strip()))
        if ST.has_lines(db, b):
            ST.void_lines(db, b, who, "a listed supplier's bill: counted from its challans (S1642)")
            msg += " Its earlier stationery lines are taken off the stock."
        return [msg]
    return _OLD["save_lines"](db, b, lines, who)


# ---------------------------------------------------------------------------------------------- C2 / B10
def issue(db, iid, qty, place, who=None, use=None):
    k = _kind(db, iid)
    if k in NOT_ISSUED:
        it = next((i for i in ST.item_rows(db) if i["id"] == iid), None)
        raise ValueError(NOT_ISSUED[k] % (it["name"] if it else "This item"))
    return _OLD["issue"](db, iid, qty, place, who, use)


def s1215_sets(db, ym=None):
    v = _OLD["s1215_sets"](db, ym)
    meta = ST.s1214_meta(db)
    for s in v.get("sets", []):
        for l in s.get("lines", []):
            if ST._s1214_kind(meta, l.get("item_id"))[0] in NOT_ISSUED and l.get("active"):
                l["active"] = False
                l["name"] = "%s — counted monthly, not issued" % l["name"] if ST._s1214_kind(meta, l.get("item_id"))[0] == "counted" \
                    else "%s — numbered, not issued" % l["name"]
        if "short" in s:
            s["short"] = [l["name"] for l in s.get("lines", []) if l.get("active") and l.get("qty", 0) > l.get("stock", 0) + 1e-9]
    if "regular" in v:
        v["regular"] = [r for r in v["regular"] if ST._s1214_kind(meta, r["id"])[0] == "regular"]
    return v


# ---------------------------------------------------------------------------------------------- C8
def item_used(db, iid):
    if _OLD["item_used"](db, iid):
        return True
    for t in USED_TABLES:
        try:
            if db.execute("SELECT 1 FROM %s WHERE item_id=? LIMIT 1" % t, (iid,)).fetchone():
                return True
        except sqlite3.Error:
            pass
    return False


# ---------------------------------------------------------------------------------------------- C13
def _drop_today(db, table, iids, place=None):
    day = ST._today().isoformat()
    n = 0
    for iid in iids:
        sql = "SELECT * FROM %s WHERE item_id=? AND day=?" % table + (" AND place=?" if place else "")
        args = (iid, day) + ((place,) if place else ())
        for r in _rows(db, sql, args):
            db.execute("DELETE FROM %s WHERE id=?" % table, (r["id"],))
            ST._audit(db, "stationery_count_replaced", {"table": table, "row": r, "by": "S1642"})
            n += 1
    return n


def count(db, got, who=None):
    _drop_today(db, "stationery_count", list(got))
    return _OLD["count"](db, got, who)


def _save_count(db, got_c, got_s):
    _drop_today(db, "stationery_count", list(got_c))
    _drop_today(db, "stk_shelf_count", list(got_s), place="lab")
    return _OLD["save_count"](db, got_c, got_s)


# ---------------------------------------------------------------------------------------------- C7 / A9
def _moment(o):
    a = (o.get("at") or "").strip()
    return a[:19] if len(a) >= 16 else ((o.get("day") or "")[:10] + " 00:00:00")


def _first_sort(db):
    """{bill id: the first moment any stationery line of it was saved} (voided lines too: a re-save keeps the paper's moment)."""
    return {r["bill_id"]: (r["a"] or "") for r in _rows(db, "SELECT bill_id, MIN(COALESCE(at,'')) AS a FROM stationery_line GROUP BY bill_id")}


def _ties(db):
    """{print id: the line it is tied to} from stk_numfor_part (S1628), when the table is there."""
    return {r["print_id"]: r["line_id"] for r in _rows(db, "SELECT print_id, line_id FROM stk_numfor_part")}


def _s1357_order_state(db, o, paper=None, extra=None, prints=None):
    paper = ST.received_rows(db) if paper is None else paper
    extra = _rows(db, "SELECT * FROM stk_recv WHERE voided_at=''") if extra is None else extra
    prints = _rows(db, "SELECT * FROM stk_print WHERE voided_at=''") if prints is None else prints
    o = dict(o)
    t0 = _moment(o)
    fs = _first_sort(db)
    ties = _ties(db)
    lmom = {r["id"]: fs.get(r["bill_id"], "") for r in _rows(db, "SELECT id, bill_id FROM stationery_line")} if ties else {}
    ls = []
    for l in json.loads(o.get("lines") or "[]"):
        i = l.get("item_id")
        if l.get("num"):
            came = 0
            for p in prints:
                if p["item_id"] != i:
                    continue
                at = (p.get("at") or "")[:19] or ((p.get("day") or "") + " 00:00:00")
                tied = ties.get(p["id"])
                if at >= t0 or (tied is not None and lmom.get(tied, "") >= t0):
                    came += p["to_no"] - p["from_no"] + 1
            want = l.get("count")
        else:
            came = sum(x["qty"] or 0 for x in paper if x["item_id"] == i and (fs.get(x["bill_id"]) or "") >= t0) + \
                sum(x["qty"] or 0 for x in extra if x["item_id"] == i and ((x.get("at") or "")[:19] or (x["day"] + " 12:00:00")) >= t0)
            want = l.get("qty")
        left = (want - came) if (want is not None and want - came > 0) else (None if want is None else 0)
        ls.append({"item_id": i, "name": l.get("name", "?"), "want": l.get("text") or (ST._s1214_n(want) if want is not None else ""),
                   "wantn": want, "came": came, "left": left})
    return ls


def s1215_kept(db):
    v = _OLD["s1215_kept"](db)
    byid = {o["id"]: o for o in _rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id DESC LIMIT 20")}
    paper = ST.received_rows(db)
    extra = _rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
    prints = _rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
    for o in v:
        if o.get("id") not in byid:
            continue
        st = _s1357_order_state(db, byid[o["id"]], paper, extra, prints)
        if len(st) == len(o.get("lines", [])):
            for a, s in zip(o["lines"], st):
                a["came"], a["left"] = s["came"], s["left"]
            o["open"] = any(a["left"] for a in o["lines"])
    return v


def s1215_order_rows(db):
    rows = _OLD["s1215_order_rows"](db)
    meta = ST.s1214_meta(db)
    up = {}
    for p in _rows(db, "SELECT item_id, MAX(to_no) AS t FROM stk_print WHERE voided_at='' GROUP BY item_id"):
        up[p["item_id"]] = p["t"]
    for r in rows:
        if not r.get("num"):
            continue
        _k, _w, src, _s = ST._s1214_kind(meta, r["id"])
        size = ST._s1357_book(src, r["name"])
        last = _rows(db, "SELECT l.qty FROM stationery_line l WHERE l.item_id=? AND l.voided_at='' AND l.qty>0 ORDER BY l.ts DESC, l.id DESC LIMIT 1", (r["id"],))
        books = int(last[0]["qty"]) if (last and last[0]["qty"] and float(last[0]["qty"]).is_integer() and last[0]["qty"] <= 100) else 1
        nx = (up[r["id"]] + 1) if up.get(r["id"]) is not None else None
        if nx and size:
            r["sug"] = "%d–%d" % (nx, nx + books * size - 1)
    return rows


# ---------------------------------------------------------------------------------------------- A4
def to_sort(db):
    out = _OLD["to_sort"](db)
    items = {i["id"]: i for i in ST.item_rows(db)}
    for p in out:
        try:
            rl = ST.read_lines(db, p["b"], ST._reading_of(db, p["b"]["id"]))
        except Exception:                                            # noqa: BLE001
            continue
        for ln, r in zip(p.get("lines", []), rl):
            if not ln.get("sug") or ln.get("read") != r.get("name"):
                continue
            it = next((i for i in items.values() if i["name"] == ln.get("name")), None)
            if it is not None and ST.pack_of(it["unit"]):
                ln["unit"] = r.get("unit") or ""
    return out


def sort_save_post():
    from flask import abort, flash, redirect, request
    db = ST.AR.get_db()
    f = request.form
    owner = ST._role() == "owner"
    if not ST.may_sort(db):
        abort(403)
    try:
        b = db.execute("SELECT * FROM bills WHERE id=?", (int(f.get("paper") or 0),)).fetchone()
        if b is None or not ST.is_listed(db, b["vendor"]):
            raise ValueError("That paper is not a listed supplier's.")
        if any((l["stmt_id"] if "stmt_id" in l.keys() else None) for l in ST._live_lines(db, b)):
            raise ValueError("%s is on a statement — change it from the statement, not here." % ST._stamp_of(b))
        msgs = ST.sort_save(db, b, f, owner=owner)
        db.commit()
        if owner:
            flash(" ".join(msgs))
        else:
            chk = [m[m.index("Check:"):] for m in msgs if "Check:" in m]
            flash("Saved — %s." % ST._stamp_of(b) + ((" " + " ".join(chk)) if chk else ""))
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(ST._back(f))


# ---------------------------------------------------------------------------------------------- the mount
NAMES = ("_counted_sql", "account_rows", "save_lines", "issue", "s1215_sets", "item_used", "count", "_s1357_order_state", "s1215_kept",
         "s1215_order_rows", "to_sort")


def bind(st):
    """Re-bind stationery's functions (no app needed: the data step's look uses it too). Once."""
    global ST
    if _OLD:
        return
    ST = st
    for n in NAMES:
        _OLD[n] = getattr(st, n)
    st._counted_sql = counted_sql
    st.account_rows = account_rows
    st.save_lines = save_lines
    st.issue = issue
    st.s1215_sets = s1215_sets
    st.item_used = item_used
    st.count = count
    st._s1357_order_state = _s1357_order_state
    st.s1215_kept = s1215_kept
    st.s1215_order_rows = s1215_order_rows
    st.to_sort = to_sort


def mount(st, ar):
    global MOUNTED
    bind(st)
    sj = sys.modules.get("staff_jobs")
    if sj is None:
        try:
            import staff_jobs as sj                                  # noqa: F811
        except Exception:                                            # noqa: BLE001
            sj = None
    if sj is not None and hasattr(sj, "save_count") and "save_count" not in _OLD:
        _OLD["save_count"] = sj.save_count
        sj.save_count = _save_count
    vf = ar.app.view_functions
    if "s674_sort_save" in vf:
        vf["s674_sort_save"] = ar.checker_required(sort_save_post)
    MOUNTED = True
    try:                                                             # S1646: the numbers right (its own file, mounted after this one)
        import stk_books as _stk_books_s1646
        _stk_books_s1646.mount(st, ar)
    except Exception as _ex_s1646:                                   # noqa: BLE001
        print("stk_counts S1646: stk_books NOT mounted (%r)" % _ex_s1646, file=sys.stderr)


# ---------------------------------------------------------------------------------------------- the data step (installer, once)
def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() + 19800))


def _keep(db, tbl, rid, what, old):
    db.execute("INSERT INTO stk_s1642_undo(tbl, rid, what, old, at) VALUES(?,?,?,?,?)", (tbl, rid, what, json.dumps(old), _now()))


def data_step(path, dry=False):
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    say = []
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='stk_s1642_undo'").fetchone() and \
            db.execute("SELECT 1 FROM stk_s1642_undo WHERE what='done' AND undone_at='' LIMIT 1").fetchone():
        return ["the data step is already done: nothing written"]
    db.execute("BEGIN IMMEDIATE")
    db.execute(UNDO_DDL)
    # A3 -- the triggers, then the lines already there
    for _n, sql in TRIGGERS:
        db.execute(sql)
    re_ = _rows(db, "SELECT id, ts, day FROM stationery_line WHERE voided_at='' AND day GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*' "
                    "AND substr(day,1,10) < date(ts,'unixepoch','+330 minutes')")
    for r in re_:
        _keep(db, "stationery_line", r["id"], "ts", {"ts": r["ts"]})
        db.execute("UPDATE stationery_line SET ts=CAST(strftime('%s', substr(day,1,10)||' 06:30:00') AS REAL) WHERE id=?", (r["id"],))
    say.append("%d line%s now on their paper's day (A3)" % (len(re_), "" if len(re_) == 1 else "s"))
    # C13 -- same-day counts merged (the last one stands, with the first one's 'book said' and opening)
    merged = 0
    for tbl, key in (("stationery_count", "item_id, day"), ("stk_shelf_count", "item_id, place, day")):
        if not _cols(db, tbl):
            continue
        for g in _rows(db, "SELECT %s, COUNT(*) AS n FROM %s GROUP BY %s HAVING COUNT(*)>1" % (key, tbl, key)):
            w = " AND ".join("%s=?" % k.strip() for k in key.split(","))
            rs = _rows(db, "SELECT * FROM %s WHERE %s ORDER BY ts, id" % (tbl, w), tuple(g[k.strip()] for k in key.split(",")))
            first, last = rs[0], rs[-1]
            for r in rs[:-1]:
                _keep(db, tbl, r["id"], "deleted", r)
                db.execute("DELETE FROM %s WHERE id=?" % tbl, (r["id"],))
            if tbl == "stationery_count":
                _keep(db, tbl, last["id"], "merged", {k: last[k] for k in ("opening", "stock_before", "diff")})
                before = first["stock_before"]
                db.execute("UPDATE stationery_count SET opening=?, stock_before=?, diff=? WHERE id=?",
                           (max(r["opening"] or 0 for r in rs), before, (last["counted"] - before) if before is not None else last["diff"], last["id"]))
            merged += len(rs) - 1
    say.append("%d same-day count%s merged into the later one (C13)" % (merged, "" if merged == 1 else "s"))
    # C6 -- one live set issue per place and month
    if _cols(db, "stk_set_issue"):
        dup = _rows(db, "SELECT place, ym, COUNT(*) AS n FROM stk_set_issue WHERE voided_at='' GROUP BY place, ym HAVING COUNT(*)>1")
        if dup:
            say.append("NOT made: one set issue a month (C6) -- live doubles: %s (left for the owner)" % ", ".join("%s %s x%d" % (d["place"], d["ym"], d["n"]) for d in dup))
        else:
            db.execute(SET_INDEX[1])
            say.append("one set issue a month: the guard made (C6)")
    # his word 07:07 -- the Ayushman pad's 26-Oct line
    name, stamp, qty = AYUSHMAN
    hit = _rows(db, "SELECT l.*, b.bill_date AS bd, b.lane AS lane FROM stationery_line l JOIN bills b ON b.id=l.bill_id "
                    "JOIN stationery_item i ON i.id=l.item_id WHERE i.name=? AND b.stamp_no=? AND l.qty=? AND l.voided_at<>''", (name, stamp, qty))
    live = _rows(db, "SELECT l.id FROM stationery_line l JOIN bills b ON b.id=l.bill_id JOIN stationery_item i ON i.id=l.item_id "
                     "WHERE i.name=? AND b.stamp_no=? AND l.voided_at=''", (name, stamp))
    if len(hit) == 1 and not live:
        h = hit[0]
        _keep(db, "stationery_line", h["id"], "unvoid", {k: h[k] for k in ("voided_at", "voided_by", "side", "day", "ts")})
        bd = (h["bd"] or "")[:10] or h["day"]
        db.execute("UPDATE stationery_line SET voided_at='', voided_by='', side='nk', day=? WHERE id=?", (bd, h["id"]))
        say.append("%s: the %s line of %s (%s) is back, as an NK line dated %s (lane %s)" % (name, ST._s1214_n(qty) if ST else qty, stamp, h["bd"], bd, h["lane"]))
    elif live:
        say.append("%s: %s already has a live line -- left as it is" % (name, stamp))
    else:
        say.append("%s: the voided line of %s was not found (%d) -- nothing done" % (name, stamp, len(hit)))
    _keep(db, "-", None, "done", {"version": VERSION})
    if dry:
        db.rollback()
        return ["DRY (nothing written): " + s for s in say]
    db.commit()
    return say


def undo_step(path):
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='stk_s1642_undo'").fetchone():
        return ["nothing to undo"]
    db.execute("BEGIN IMMEDIATE")
    for n, _s in TRIGGERS:
        db.execute("DROP TRIGGER IF EXISTS %s" % n)
    db.execute("DROP INDEX IF EXISTS %s" % SET_INDEX[0])
    n = 0
    for u in _rows(db, "SELECT * FROM stk_s1642_undo WHERE undone_at='' ORDER BY id DESC"):
        old = json.loads(u["old"] or "{}")
        if u["what"] in ("ts", "unvoid", "merged"):
            sets = ", ".join("%s=?" % k for k in old)
            db.execute("UPDATE %s SET %s WHERE id=?" % (u["tbl"], sets), list(old.values()) + [u["rid"]])
        elif u["what"] == "deleted":
            ks = list(old)
            db.execute("INSERT OR REPLACE INTO %s(%s) VALUES(%s)" % (u["tbl"], ", ".join(ks), ", ".join("?" * len(ks))), [old[k] for k in ks])
        db.execute("UPDATE stk_s1642_undo SET undone_at=? WHERE id=?", (_now(), u["id"]))
        n += 1
    db.commit()
    return ["%d record%s put back; the triggers and the set guard dropped" % (n, "" if n == 1 else "s")]


def look(path, after=None):
    """Read only: each regular or counted item's stock by the old rules on `path` and by S1642's on `after` (the same file, or a
    copy the data step has run on) -- the app's own functions."""
    import stationery as st
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    old = st.stock_book(db)
    meta = st.s1214_meta(db)
    names = {i["id"]: i["name"] for i in st.item_rows(db)}
    bind(st)
    da = sqlite3.connect("file:%s?mode=ro" % (after or path), uri=True, timeout=10)
    da.row_factory = sqlite3.Row
    new = st.stock_book(da)
    out = []
    for i in sorted(new):
        if st._s1214_kind(meta, i)[0] == "numbered":
            continue                                                 # a numbered item's stock is its number ranges, not these
        a, b = old.get(i, {}).get("stock", 0.0), new[i]["stock"]
        if abs(a - b) > 1e-9:
            out.append("%s %s -> %s" % (names.get(i, i), st._s1214_n(a), st._s1214_n(b)))
    return out or ["no item's stock changes"]


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--data":
        try:
            import stationery as _st
            ST = _st
        except Exception:                                            # noqa: BLE001
            ST = None
        print("\n".join(data_step(sys.argv[2], dry="--dry" in sys.argv)))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--undo":
        print("\n".join(undo_step(sys.argv[2])))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--look":
        print("; ".join(look(sys.argv[2], sys.argv[sys.argv.index("--after") + 1] if "--after" in sys.argv else None)))
    else:
        print(__doc__)
