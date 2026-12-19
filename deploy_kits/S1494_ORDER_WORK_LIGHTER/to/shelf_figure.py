#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  shelf_figure.py  ·  v1.0  ·  kit S454_BILL_REGISTER (part 3)  ·  Session 283 (Sanjeevni)  ·  D667 / F-696
#
#  ONE SHELF FIGURE (S454 9.1). The owner, 03-Oct-2026: "The order quantities worked out from 6 September count becomes a norm for future
#  stock, stock check flow also." For every item:
#       its newest physical count  +  purchases  -  sales  +  returns since that count  +  what has arrived and is not yet in Marg
#    * the newest count: the latest of a spot-count answer / "Stock batao" (stock_point, any source but the full count's own copy) and the
#      item's row in a full count -- the whole count family (stock_count, its parts in stock_count_part, the desk's corrections in
#      stock_shelf_fix: the latest winning);
#    * movements by the spine's item key (stock_watch.Spine.key: the 20-character clip with the spine's aliases), with the boundary the
#      orthotic shelf uses: the count day's sales in, its purchases out (sales date >= the count day, purchases date > the count day);
#      the spine's sale units already net the returns;
#    * arrived, not yet in Marg: tapped arrivals and the lines of orders that arrived by a bill's scan (S454 4.4: order_scan_tie.arrived) under
#      stock_figure's ONE rule (S583: carried / expired -- the tap count and the scan count both live in stock_figure and are added in its shelf());
#    * items that share one spine key are split as the orthotic shelf splits them (by their counted share) and marked approximate;
#    * an item with no count has NO shelf figure (shelf=None, named 'no_count'; S577, charter 3 -- never Marg's); below zero is zero ('below_zero').
#  Base units (tabs / pieces), the pack size beside. Read only.
#  S577_STOCK_ON_SPINE (18-Oct-2026, rung 4b): the figures come from stock_figure.py -- THE one stock function (Marg's figure and the shelf
#  figure, each on the closing it stands on, by printed name over the spine's own closing captures: sp_close_name). latest_snapshot and the
#  stock_feed capture lookups of S524 are retired; the shelf-gap sets are judged on usable captures only and written to
#  s577_shelf_gap (one set per end_day, with the capture's md5); the S454 gap table stays as a record, read by nothing.
# =============================================================================
import datetime as dt
import os
import re
import sqlite3
import sys

VERSION = "2.1"
KIT = "S583_ARRIVALS_ONE_RULE"                                 # v2.0 was S577_STOCK_ON_SPINE, v1.0 S454_BILL_REGISTER (part 3)
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
FULL = "full_count"


def _sw():
    import stock_watch                                        # noqa: PLC0415 -- beside this file; no stock_app import at module level there
    return stock_watch


def _pa():
    import purchase_app                                       # noqa: PLC0415
    return purchase_app


def today():
    v = os.environ.get("ORDER_TODAY", "")
    try:
        return dt.date.fromisoformat(v) if v else dt.date.today()
    except ValueError:
        return dt.date.today()


def dmy_iso(s):
    s = str(s or "").strip()
    m = re.match(r"^(\d\d)-(\d\d)-(\d{4})$", s)
    return "%s-%s-%s" % (m.group(3), m.group(2), m.group(1)) if m else s[:10]


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def _sf():
    import stock_figure                                       # noqa: PLC0415 -- beside this file: THE one stock function (S577); it imports this file lazily
    return stock_figure


def count_family(con, ctx=None):
    """{item: dict(qty, day iso, at, count_id, fixed, marg0)} -- the newest full count's row of every item with the desk's corrections laid
    over (S577: stock_figure.count_family -- the one read of the count tables; a retired fix, count_id < 0, is never read)."""
    return _sf().count_family(con, ctx)


def points(con, ctx=None):
    """{item_norm: dict(qty, at, source, item)} -- the newest stock point that is not the full count's own copy and not superseded
    (S577: stock_figure.points -- the one change: a superseded point is excluded)."""
    return _sf().points(con, ctx)


def movements(sp, item, d_from, d_to, incl_from=True, ctx=None):
    """(sold, returned, bought) units of the item's spine key between two days. A credit note (bill CN...) is a return: the spine keeps its
    units positive, so it is told apart by its bill, as the orthotic shelf does. Purchases net of purchase returns; the count day's sales
    in (incl_from), its purchases out. S577: the key is stock_figure.key_of (charter 12), never a bare clip."""
    op = ">=" if incl_from else ">"
    k = _sf().key_of(sp, item, ctx)
    # the spine's own movement ledger (sp_move: SALE negative, SALE_RETURN positive, PURCHASE / PURCHASE_RETURN signed) -- the one its daily
    # check against Marg's closing uses; sp_purchase_line alone misses purchases some exports carry (e.g. PANSPED L on 03-Oct)
    r = sp.q("SELECT COALESCE(SUM(CASE WHEN kind='SALE' THEN -units ELSE 0 END),0) AS s, COALESCE(SUM(CASE WHEN kind='SALE_RETURN' THEN units ELSE 0 END),0) AS r "
             "FROM sp_move WHERE k20=? AND date %s ? AND date<=?" % op, k, d_from, d_to)
    b = sp.q("SELECT COALESCE(SUM(CASE WHEN kind IN ('PURCHASE','PURCHASE_RETURN') THEN units ELSE 0 END),0) AS b FROM sp_move WHERE k20=? AND date>? AND date<=?",
             k, d_from, d_to)
    sold = float(r[0]["s"] or 0) if r else 0.0
    ret = float(r[0]["r"] or 0) if r else 0.0
    return sold, ret, (float(b[0]["b"] or 0) if b else 0.0)


BOUND_DAYS = 7


def boundary_purchases(con, sp, item, base_day, marg0, marg_now, marg_as_on, pack, ctx=None):
    """S454 9.1, the boundary: a purchase dated on (or up to BOUND_DAYS before) the count day that Marg did not carry yet at the count -- the bill
    entered after the count with an earlier date (PANSPED L: counted 0 at 14:41 on 06-09, its bill of 06-09 entered later; SHELCAL XT: a bill
    of 05-09). Marg's own figure at the count (marg0) tells: what Marg gained since the count beyond its sales, returns, later purchases and
    the count's vouchers filed. Such purchases are taken newest first while they fit that gain (one pack's tolerance). Units.
    S577: marg_now / marg_as_on come from stock_figure.closing (the newest usable capture); the key is key_of."""
    if marg0 is None or marg_now is None or not marg_as_on or not sp.ok or marg_as_on < base_day:
        return 0.0
    sold, ret, bought = movements(sp, item, base_day, marg_as_on, ctx=ctx)
    gain = float(marg_now) - (float(marg0) - sold + ret + bought) - filed_vouchers(con, item, base_day, marg_as_on, sp=sp, ctx=ctx)
    tol = float(max(1, pack))
    if gain < tol:
        return 0.0
    d0 = (dt.date.fromisoformat(base_day) - dt.timedelta(days=BOUND_DAYS)).isoformat()
    took = 0.0
    for r in sp.q("SELECT date, units FROM sp_move WHERE k20=? AND kind='PURCHASE' AND units>0 AND date>=? AND date<=? ORDER BY date DESC",
                  _sf().key_of(sp, item, ctx), d0, base_day):
        u = float(r["units"] or 0)
        if took + u <= gain + tol:
            took += u
    return took


def figures(con, sp=None, items=None, upto=None, ctx=None):
    """{item: dict(item, key, shelf, marg, marg_as_on, pack_size, packing, pack_src, base, base_kind, base_day, base_at, sold, returned,
    bought, boundary, arrived, approx, named, marg0, capture)} -- S577: both figures from stock_figure.figures, kept apart. marg =
    stock_figure.marg().figure (Marg's newest usable closing carried by the spine); marg_as_on = that capture's printed as_on; shelf =
    stock_figure.shelf() -- None with named='no_count' for an item no count has reached (never Marg's figure: charter 3). pack_size /
    packing from sp_close_name through qty_words.pack_of, else sp_item (pack_src names the one used).
    items: the names to figure (default: the newest usable capture's printed names plus the count's items). upto: the last day of
    movements (default today)."""
    sw = _sw()
    sp = sp or sw.Spine()
    SF = _sf()
    ctx = ctx or SF.Ctx(con, sp)
    t = (upto or today()).isoformat() if not isinstance(upto, str) else upto
    if items is None:
        cap = SF.capture_at(sp, t, ctx)
        printed = sorted({r["name"] for r in sp.q("SELECT DISTINCT name FROM sp_close_name WHERE md5=?", cap["md5"])}) if cap else []
        names = sorted(set(printed) | set(count_family(con, ctx)))
    else:
        names = list(items)
    rows = {}
    for nm in names:
        F = SF.figures(con, sp, [nm], t, ctx)[nm]
        M, S = F["marg"], F["shelf"]
        c = (M or {}).get("closing") or {}
        pk, packing, src = SF.pack_of(con, sp, nm, ctx)
        rows[nm] = dict(item=nm, key=S.get("key"), marg=(M["figure"] if M else None), marg_as_on=(c.get("as_on") or None),
                        capture=dict(md5=c.get("md5"), stamp_iso=c.get("stamp_iso"), end_day=c.get("end_day"), by=c.get("by")) if c else None,
                        pack_size=int(pk or 1), packing=packing or "", pack_src=src,
                        base=S.get("base"), base_kind=S.get("base_kind"), base_day=S.get("base_day"), base_at=S.get("base_at"),
                        sold=S.get("sold") or 0.0, returned=S.get("returned") or 0.0, bought=S.get("bought") or 0.0, arrived=S.get("arrived") or 0.0,
                        approx=bool(S.get("approx") or (M or {}).get("approx")), named=S.get("named"), shelf=S.get("shelf"),
                        marg0=S.get("marg0"), boundary=S.get("boundary") or 0.0)
    return rows


# ------------------------------------------------------------------ S454 9.3 / S577: Marg's closing beside the shelf figure, per usable capture
GAP_DDL = ("CREATE TABLE IF NOT EXISTS s577_shelf_gap (end_day TEXT NOT NULL, item TEXT NOT NULL, capture_md5 TEXT, shelf REAL, marg REAL, gap REAL, "
           "marg_move REAL, voucher REAL, base_day TEXT, pack INTEGER, approx INTEGER NOT NULL DEFAULT 0, flagged INTEGER NOT NULL DEFAULT 0, why TEXT, "
           "at TEXT NOT NULL, PRIMARY KEY (end_day, item))")                 # S577 (R2-B6): one set per END DAY, from the newest usable capture (charter 4)


def _setting(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return str(r[0]).strip() if r and r[0] not in (None, "") else default
    except sqlite3.Error:
        return default


def _s488_entry_day(entered_on, at):
    """S488 (F-754): the ISO day a voucher batch was filed -- entered_on when it reads as dd-mm-yyyy, dd/mm/yyyy or ISO, else the day of
    `at` (the entry's own stamp). None when neither is a date."""
    s = str(entered_on or "").strip()
    m = re.match(r"^(\d\d)[-/](\d\d)[-/](\d{4})$", s)
    for cand in (("%s-%s-%s" % (m.group(3), m.group(2), m.group(1))) if m else s[:10] if re.match(r"^\d{4}-\d\d-\d\d", s) else "",
                 str(at or "")[:10]):
        try:
            return dt.date.fromisoformat(cand).isoformat()
        except ValueError:
            continue
    return None


def _capture_moments(con, sp, lo, hi, ctx):
    """(stamp_iso of the capture standing for the end of lo, the same for hi) -- stock_figure.capture_for: the newest usable capture by stamp
    for each end_day (the one choice rule); None where none stands for that day. S577: the closing's own capture, never a stock_feed push
    (the 22:30 re-send moved the old S524 lookup)."""
    SF = _sf()
    cf = SF.capture_for(sp, lo, ctx) if lo else None
    ct = SF.capture_for(sp, hi, ctx)
    return (cf["stamp_iso"] if cf else None), (ct["stamp_iso"] if ct else None)


def filed_vouchers(con, item, d_from, d_to, sp=None, ctx=None):
    """Units of the count's vouchers for this item that Amir filed in Marg between two closings (stock_voucher_line by round and batch,
    stock_voucher_entered) -- the change Marg is EXPECTED to show without a sale or a purchase.
    S488 (F-754): stock_voucher_entered is an append-only log -- the newest row (highest id) of each (count, round, kind, batch) is the
    batch's state, and a batch counts only while that row carries a voucher number (the rule the stage proof keeps).
    S524 (F-848) / S577: a batch is judged by its MOMENT -- it counts in (d_from, d_to] when capture(d_from) < at <= capture(d_to), the
    captures being the spine's own usable closing captures standing for those end days (stock_figure.capture_for, the newest by stamp).
    When EITHER capture is unknown, S488's day rule decides for that batch: its day is entered_on read as a date (dd-mm-yyyy, dd/mm/yyyy or
    ISO), else the day of `at`; it counts when d_from < day <= d_to (ISO days)."""
    if not (_has(con, "stock_voucher_line") and _has(con, "stock_voucher_entered")):
        return 0.0
    lo, hi = str(d_from or "")[:10], str(d_to or "")[:10]
    if not hi:
        return 0.0
    try:
        state = {}
        for cid, rno, kind, bno, vno, eon, at in con.execute("SELECT count_id, round_no, kind, batch_no, marg_voucher_no, entered_on, at "
                                                             "FROM stock_voucher_entered ORDER BY id"):
            state[(cid, rno, kind, bno)] = (vno, eon, at)
        sp = sp or _sw().Spine()
        ctx = ctx or _sf().Ctx(con, sp)
        c_from, c_to = _capture_moments(con, sp, lo, hi, ctx)
        filed = set()
        for k, (vno, eon, at) in state.items():
            if not str(vno or "").strip():
                continue
            if c_from and c_to:
                if c_from < str(at or "") <= c_to:
                    filed.add(k)
            else:
                day = _s488_entry_day(eon, at)
                if day and lo < day <= hi:
                    filed.add(k)
        if not filed:
            return 0.0
        tot = 0.0
        try:                                                  # S537: the one void filter (stock_app._void_sql); a voided batch is never entered,
            import stock_app as _sa537                        # noqa: PLC0415 -- so where stock_app cannot be loaded the sum is the same
            vf = " AND " + _sa537._void_sql("l")
        except Exception:                                     # noqa: BLE001
            vf = ""
        for cid, rno, kind, bno, ch in con.execute("SELECT count_id, round_no, kind, batch_no, change FROM stock_voucher_line l WHERE item=?" + vf, (item,)):
            if (cid, rno, kind, bno) in filed:
                tot += float(ch or 0)
        return tot
    except sqlite3.Error:
        return 0.0

def _s494_ddmm_hm(ts):
    s = str(ts or "").replace("T", " ")
    return ("%s-%s %s" % (s[8:10], s[5:7], s[11:16])) if len(s) >= 16 else s


def rejudge(con, sp=None, ctx=None):
    """S494 (F-765): A FLAG IS JUDGED AGAIN WHEN LATER EVIDENCE ARRIVES. record_gaps judges a closing once -- often before that day's sale or
    purchase report has reached the spine. Every first flag (an ORIGIN: flagged, its why written by record_gaps for its own end day --
    'Marg moved ... on <its own end_day>') of a set within stock.gap_rejudge_days days of the newest is worked out again exactly as
    record_gaps works it, from the stored s577_shelf_gap rows and the spine as it is now; when its move is now explained
    (|move - vouchers| < stock.gap_min_packs packs) it is cleared, and every later copy of it (the same item, flagged, the same why) with it.
    ONE DIRECTION ONLY: it never raises a flag and never touches an unflagged row, an approximate row or a flag whose origin lies before the
    window (the spine's evidence can shrink for a while -- F-737). Nothing is written when nothing clears. Returns the rows cleared.
    S577: s577_shelf_gap alone (its window fills from the second pass); prev = the newest earlier set."""
    if not _has(con, "s577_shelf_gap"):
        return 0
    newest = con.execute("SELECT MAX(end_day) FROM s577_shelf_gap").fetchone()[0]
    if not newest:
        return 0
    try:
        days = int(float(_setting(con, "stock.gap_rejudge_days", "7")))
    except ValueError:
        days = 7
    try:
        lo = (dt.date.fromisoformat(str(newest)[:10]) - dt.timedelta(days=days)).isoformat()
    except ValueError:
        return 0
    origins = [r for r in con.execute("SELECT end_day, item, marg, pack, why, at FROM s577_shelf_gap WHERE flagged=1 AND approx=0 AND end_day>=? "
                                      "AND why LIKE 'Marg moved %' ORDER BY end_day, item", (lo,)).fetchall()
               if (" on %s" % r[0]) in str(r[4] or "")]
    if not origins:
        return 0
    sp = sp or _sw().Spine()
    if not sp.ok:
        return 0
    ctx = ctx or _sf().Ctx(con, sp)
    try:
        mins = float(_setting(con, "stock.gap_min_packs", "1"))
    except ValueError:
        mins = 1.0
    stamp = dt.datetime.now().replace(microsecond=0).strftime("%d-%m %H:%M")
    clear = []
    for d, item, marg, pack, why, at in origins:                   # pass 1: each origin, oldest end day first
        prev = con.execute("SELECT MAX(end_day) FROM s577_shelf_gap WHERE end_day<?", (d,)).fetchone()[0]
        if not prev or marg is None:
            continue
        p = con.execute("SELECT marg FROM s577_shelf_gap WHERE end_day=? AND item=?", (prev, item)).fetchone()
        if not p or p[0] is None:
            continue
        sold, ret, bought = movements(sp, item, prev, d, incl_from=False, ctx=ctx)
        move = float(marg) - float(p[0]) - (bought - sold + ret)
        vch = filed_vouchers(con, item, prev, d, sp=sp, ctx=ctx)
        pk = int(pack or 1)
        thr = mins * (pk if pk > 1 else 1)
        if thr > 0 and abs(move - vch) < thr:
            clear.append((d, item, why, move, vch, "explained by a report that arrived later (first flagged %s; judged again %s)" % (_s494_ddmm_hm(at), stamp)))
    if not clear:
        return 0
    n = 0
    try:
        for d, item, why, move, vch, new_why in clear:
            n += con.execute("UPDATE s577_shelf_gap SET flagged=0, marg_move=?, voucher=?, why=? WHERE end_day=? AND item=? AND flagged=1 AND approx=0",
                             (move, vch, new_why, d, item)).rowcount or 0
        for d, item, why, move, vch, new_why in clear:                # pass 2: its copies, matched on the origin's why as it stood
            n += con.execute("UPDATE s577_shelf_gap SET flagged=0, why=? WHERE item=? AND end_day>? AND flagged=1 AND approx=0 AND why=?",
                             (new_why, item, d, why)).rowcount or 0
        con.commit()
    except sqlite3.Error:
        con.rollback()
        raise
    return n


def record_gaps(con, sp=None, ctx=None):
    """S577 (charter 1b, 4): ONE set of rows per END DAY, from the NEWEST usable closing capture (stock_figure: the one choice rule) that the
    spine's sale and purchase reach covers (stock_figure.tryable). For each item the capture prints: the shelf figure (movements up to that
    end day) against Marg's figure at the capture, and Marg's move since the PREVIOUS usable capture (its figure from stock_figure.closing,
    never a stored row) beyond its own sales, returns, purchases and the vouchers Amir filed between the two captures' moments. A move a
    pack or more (stock.gap_min_packs) unexplained is flagged -- never an approximate item (a family figure), never an item with no count.
    A flag carries forward only from an earlier s577_shelf_gap set. Writes nothing while stock_figure.ready() is False ('not yet'), nothing
    when the newest covered end day is recorded already. Only the newest covered end day is written by a pass. Returns the rows written."""
    con.execute(GAP_DDL)
    sw = _sw()
    sp = sp or sw.Spine()
    SF = _sf()
    ctx = ctx or SF.Ctx(con, sp)
    try:                                                      # S494 (F-765): first judge again what later reports explain
        rejudge(con, sp, ctx)
    except Exception:                                         # noqa: BLE001 -- never stops the set's own rows
        pass
    if not SF.ready(sp):
        return 0
    R = SF.reach(sp)
    covered = sorted({c["end_day"] for c in SF.usable_captures(sp, ctx) if SF.tryable(c, R, con, ctx)[0]})   # S587 (R2-B4): purchase_cover -- one cover with the proof
    if not covered:
        return 0
    E = covered[-1]
    C = SF.capture_for(sp, E, ctx)
    if C is None or con.execute("SELECT 1 FROM s577_shelf_gap WHERE end_day=? LIMIT 1", (E,)).fetchone():
        return 0
    earlier = [c["end_day"] for c in SF.usable_captures(sp, ctx) if c["end_day"] < E]
    P = SF.capture_for(sp, max(earlier), ctx) if earlier else None
    prev_set = con.execute("SELECT MAX(end_day) FROM s577_shelf_gap WHERE end_day<?", (E,)).fetchone()[0]
    prow = {r[0]: dict(base_day=r[1], flagged=r[2], why=r[3]) for r in
            con.execute("SELECT item, base_day, flagged, why FROM s577_shelf_gap WHERE end_day=?", (prev_set,))} if prev_set else {}
    try:
        mins = float(_setting(con, "stock.gap_min_packs", "1"))
    except ValueError:
        mins = 1.0
    names = sorted({r["name"] for r in sp.q("SELECT DISTINCT name FROM sp_close_name WHERE md5=?", C["md5"]) if r["name"]})
    now = dt.datetime.now().replace(microsecond=0).isoformat()
    rows = []                                                 # S1494: every item worked out first, then all written in one short go
    for item in names:
        f = figures(con, sp=sp, items=[item], upto=E, ctx=ctx).get(item) or {}
        if f.get("shelf") is None or f.get("named") in ("no_count", "no_spine") or f.get("marg") is None:
            continue
        m_now = float(f["marg"])
        gap = float(f["shelf"]) - m_now
        flagged, why, move, vch = 0, None, None, None
        pack = int(f.get("pack_size") or 1)
        p0 = SF.closing(con, sp, item, P["end_day"], ctx) if P else None
        if p0 is not None and sp.ok:
            sold, ret, bought = movements(sp, item, P["end_day"], E, incl_from=False, ctx=ctx)
            move = m_now - float(p0["units"]) - (bought - sold + ret)    # Marg's change its own sales, returns and purchases do not explain
            vch = filed_vouchers(con, item, P["end_day"], E, sp=sp, ctx=ctx)
            thr = mins * (pack if pack > 1 else 1)
            p = prow.get(item)
            if f.get("approx"):
                why = "approximate (one spine key, several items) -- never flagged"
            elif p and p.get("base_day") != f.get("base_day"):
                why = "a new count since the last closing (rebased)"
            elif abs(move - vch) >= thr and thr > 0:
                flagged = 1
                why = "Marg moved %+g beyond its own sales and purchases on %s%s" % (round(move, 1), E, (" (vouchers filed: %+g)" % vch) if vch else " with no voucher filed")
            elif p and p.get("flagged"):                      # it stays flagged until the item is counted again (a new base)
                flagged, why = 1, p.get("why")
        rows.append((E, item, C["md5"], f["shelf"], m_now, gap, move, vch, f.get("base_day"), pack, int(bool(f.get("approx"))), flagged, why, now))
    con.executemany("INSERT OR REPLACE INTO s577_shelf_gap (end_day, item, capture_md5, shelf, marg, gap, marg_move, voucher, base_day, pack, approx, flagged, why, at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit()
    return len(rows)


def gap_flags(con):
    """(end_day, [dict(item, gap, marg_move, why)]) -- the items flagged in the newest recorded set (s577_shelf_gap)."""
    try:
        con.execute(GAP_DDL)
        end_day = con.execute("SELECT MAX(end_day) FROM s577_shelf_gap").fetchone()[0]
        if not end_day:
            return None, []
        return end_day, [dict(item=r[0], gap=r[1], marg_move=r[2], why=r[3]) for r in
                         con.execute("SELECT item, gap, marg_move, why FROM s577_shelf_gap WHERE end_day=? AND flagged=1 ORDER BY item", (end_day,))]
    except sqlite3.Error:
        return None, []


def gap_flag(con, item_norm, ctx=None):
    """1 when the item (stock_watch.norm_name) is flagged in the newest recorded set -- one more reason on the spot-count roster. S577: a
    flagged item is matched under every printed form of it (a renamed item's old and new names: stock_figure.printed_forms)."""
    _d, fl = gap_flags(con)
    if not fl:
        return 0
    sw, SF = _sw(), _sf()
    ctx = ctx or SF.Ctx(con, None)
    for x in fl:
        if any(sw.norm_name(f) == item_norm for f in SF.printed_forms(con, x["item"], ctx)):
            return 1
    return 0


def gap_line(con):
    """The owner's one line: the count of such items and their names."""
    end_day, fl = gap_flags(con)
    if not fl:
        return None
    return dict(cls="info", target="porders", text="Marg and the shelf figure moved apart on %d item%s (closing of %s): %s -- they go up Darpan's spot-count list"
                % (len(fl), "" if len(fl) == 1 else "s", "%s-%s" % (end_day[8:10], end_day[5:7]), ", ".join(x["item"] for x in fl[:8]) + ((" and %d more" % (len(fl) - 8)) if len(fl) > 8 else "")))       # S761 (F-1199)


def shelf_map(con, names):
    """{item: shelf figure} for a count about to be recorded -- worked out BEFORE the count becomes the newest base (stock_app)."""
    try:
        F = figures(con, items=[n for n in names if n])
        return {k: v["shelf"] for k, v in F.items()}
    except Exception:                                         # noqa: BLE001 -- a count is never refused for it
        return {}


def boundary_report(con):
    """S454 9.1: counts whose clock time makes the boundary (the count day's sales in) wrong -- a base taken after the shop opened
    (09:00 IST) on a day that already had sales before it."""
    out = []
    sw = _sw()
    sp = sw.Spine()
    seen = set()
    for item, f in count_family(con).items():
        key = (f["day"], f["at"][11:16])
        if key in seen:
            continue
        seen.add(key)
        hh = f["at"][11:16]
        if hh and hh > "09:00":
            n = sp.q("SELECT COUNT(DISTINCT bill) AS n FROM sp_sale_line WHERE date=?", f["day"]) if sp.ok else []
            out.append(dict(kind="count", day=f["day"], at=f["at"], sales_that_day=(n[0]["n"] if n else None)))
    if _has(con, "stock_point"):
        for at, src, nm in con.execute("SELECT at, source, item FROM stock_point WHERE source<>? AND substr(at,12,5)>'09:00' ORDER BY at", (FULL,)):
            out.append(dict(kind=src, day=str(at)[:10], at=str(at), item=nm))
    return out
