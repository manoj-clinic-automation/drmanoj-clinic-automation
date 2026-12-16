# -*- coding: utf-8 -*-
"""order_due_book.py -- kit S1160_FLOW_ON_BOOK (07-Dec-2026, Sanjeevni session 644; S617_BUILD_SEQUENCE row 9 = SJ-6, plan v2 step 4 K4b-2;
S644_SJ6_PLAN v1, his 'ok' 09:23 IST).

order_flow.groups() -- the one reading behind reception's home strip, the lower part of his /finance/porders/flow, Darpan's old view,
the Hub / console line "Purchase orders: ..." and the two order duties (order_flow_due) -- is re-read through the ORDER BOOK when setting
book.pages names 'flow': every order line's STATE is the book's (order_book_line), never the raw order columns.
    book on_the_way    -> open        (an order something of which came: awaiting before its due time, short after it)
    book still_to_come -> part (something of the line came) / short (nothing of it)
    book came          -> came
    book dropped       -> settled, with the book's reason (not supplied -- dropped dd-mm / ordered again / not needed now / never came)
    book out_of_stock  -> oos while the old reading still waits for his word on it (the team list); else settled, with the book's reason
Then the SAME grouping rule groups() uses (late / way / arr / gap / done; missing; counts). WHEN an order is late is unchanged: the
row's own due time (order_track.due_at -- the order's day + order.deliver_days, skip days not counted, the due hour). An order 'arrived'
when the book reads anything of it came. A line the book does not hold (before order.track_since) keeps its old state. The team list
(his word on out of stock / substitutes) is groups()' own, unchanged. Layout, buttons and every writer are untouched.
A book older than BOOK_MAX_AGE_H hours, no book, or any fault: groups() exactly as before (the caller's wrap). Reads only; writes nothing.
"""
import datetime as dt
import sqlite3

KIT = "S1160_FLOW_ON_BOOK"
VERSION = "1.0"
PAGE = "flow"
BOOK_MAX_AGE_H = 9          # the book is built every 10 minutes 08-22 and at 00:12 -- at 07:00 the 00:12 build is under 7 h old
GROUPS = ("late", "way", "arr", "gap", "done")


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return PAGE in [p.strip().lower() for p in str((r[0] if r else "") or "").split(",")]
    except sqlite3.Error:
        return False


def book_at(con, now):
    """The newest build's time; raises when there is no book or it is older than BOOK_MAX_AGE_H hours at `now`."""
    if not _has(con, "order_book_line") or not _has(con, "order_book_run"):
        raise RuntimeError("no order book")
    r = con.execute("SELECT at FROM order_book_run ORDER BY id DESC LIMIT 1").fetchone()
    if not r:
        raise RuntimeError("the order book was never built")
    at = dt.datetime.fromisoformat(str(r[0])[:19])
    if (now - at).total_seconds() > BOOK_MAX_AGE_H * 3600:
        raise RuntimeError("the order book is stale: built %s" % r[0])
    return at


def book_lines(con):
    """{line_id: dict(state, reason, came_packs)} -- the book's table only."""
    out = {}
    for lid, st, why, cp in con.execute("SELECT line_id, state, reason, came_packs FROM order_book_line"):
        out[int(lid)] = dict(state=str(st), reason=str(why or ""), came=float(cp or 0))
    return out


def _past(r, now):
    d = r.get("due_at")
    return isinstance(d, dt.datetime) and now > d


def regroup(con, now, G):
    """groups()' answer with every booked line's state from the book and the rows regrouped by groups()' own rule. Raises on a stale or
    missing book (the caller then keeps G as it was)."""
    book_at(con, now)
    B = book_lines(con)
    out = {g: [] for g in GROUPS}
    for g in GROUPS:
        for r in G.get(g) or []:
            if not r.get("id") or r.get("orderless"):
                out[g].append(r)                                  # a bill with no order: as it was
                continue
            booked = [l for l in r["lines"] if int(l["id"]) in B]
            if not booked:
                out[g].append(r)                                  # an order the book does not hold: as it was
                continue
            came_any = any(B[int(l["id"])]["came"] > 0 or B[int(l["id"])]["state"] == "came" for l in booked)
            past = _past(r, now)
            lines = []
            for l in r["lines"]:
                b = B.get(int(l["id"]))
                if b is None:
                    lines.append(l)
                    continue
                st, how, came = b["state"], b["reason"], b["came"]
                if st == "on_the_way":
                    s = ("short" if past else "awaiting") if came_any else "open"
                elif st == "still_to_come":
                    s = "part" if came > 0 else "short"
                elif st == "came":
                    s = "came"
                elif st == "out_of_stock":
                    s = "oos" if l.get("state") in ("oos", "sub") else "settled"     # his word (the team list) decides; settled stays settled
                else:
                    s = "settled"
                lines.append(dict(l, state=s, how=how, came=int(round(came)) if came == int(came) else came))
            arrived = came_any
            late = (not arrived) and past
            unresolved = [l for l in lines if l["state"] in ("short", "part", "open", "awaiting")]
            waiting = [l for l in lines if l["state"] in ("oos", "sub")]
            missing = [l for l in lines if l["state"] in ("short", "part", "oos", "sub")] + \
                      ([l for l in lines if l["state"] == "open"] if (late and not arrived) else [])
            if not arrived:
                ng = ("late" if late else "way") if [l for l in lines if l["state"] in ("open", "awaiting")] else ("gap" if waiting else "done")
            elif not r.get("in_marg"):
                ng = "arr" if [l for l in lines if l["state"] != "settled"] else "done"
            else:
                ng = "gap" if (unresolved or waiting) else "done"
            out[ng].append(dict(r, lines=lines, missing=missing, group=ng, late=late))
    for g in GROUPS:
        out[g].sort(key=lambda r: (r.get("day") or "", r.get("vendor") or ""), reverse=(g in ("done", "arr", "way")))
    res = dict(G)
    res.update(out)
    res["counts"] = dict(G.get("counts") or {}, late=len(out["late"]), way=len(out["way"]), arr=len(out["arr"]), gap=len(out["gap"]),
                         done=len(out["done"]), team=len(G.get("team") or []), arr_short=sum(1 for r in out["arr"] if r.get("missing")),
                         gap_meds=sum(len(r.get("missing") or []) for r in out["gap"]),
                         oldest=max([int(r.get("age") or 0) for g in ("late", "way", "arr", "gap") for r in out[g]] or [0]))
    res["book"] = KIT
    return res


# ---- S1161_SCAN_DUTY_ON_BOOK (07-Dec-2026, Sanjeevni session 644; SJ-6, S644_SJ6_PLAN v1 decision 4; his 'go' 09:34 IST) -----------------
#  reception.bill_scan's ORDER half on the book: a received order asks for its bill paper only when the book reads goods of it came on
#  reception's tap ALONE -- a line came with no Marg bill and no scan (order_book_line: state came or came_packs > 0, bill_no empty,
#  scan_id empty). An order whose goods came on a Marg bill has its paper on that bill (the Marg half asks for it, once); one whose scan
#  was read or tied is done. The other conditions are the duty map's own, unchanged (received, no scan tied, a counted month, within
#  purchase.arrival_scan_days, no unscanned Marg bill of that dealer since the order) + the staff floor aaj.from on the arrival day.
#  scan_due(con, now) -> dict(n, since, ids) for order_flow_due's row 'reception.bill_scan_orders'; tap_only(con) for the door's list.
#  A stale or missing book raises (the callers keep the old count). Reads only.
S1161_KIT = "S1161_SCAN_DUTY_ON_BOOK"
S1161_SQL = ("SELECT o.id, substr(o.created_at,1,10) FROM purchase_order o WHERE o.status = 'received' "
             "AND NOT EXISTS (SELECT 1 FROM order_scan_tie t WHERE t.order_id = o.id) "
             "AND substr(o.received_at,1,7) >= substr(COALESCE((SELECT value FROM setting WHERE key = 'purchase.register_from'), '2026-10-01'),1,7) "
             "AND date(substr(o.received_at,1,10)) > date(?, '-' || COALESCE((SELECT value FROM setting WHERE key = 'purchase.arrival_scan_days'), '7') || ' days') "
             "AND substr(o.received_at,1,10) >= ? "
             "AND NOT EXISTS (SELECT 1 FROM purchase_bill b WHERE b.supplier_norm = COALESCE(o.supplier_norm, o.vendor) AND b.bill_date >= substr(o.created_at,1,10) AND COALESCE(b.amount_p,0) >= 0 "
             "AND NOT EXISTS (SELECT 1 FROM purchase_scan_link k WHERE k.bill_id = b.id)) ORDER BY o.created_at, o.id")


def staff_floor(con):
    """aaj_kaam.staff_floor's rule: the setting aaj.from when it is a date, else 01-Oct-2026."""
    try:
        r = con.execute("SELECT value FROM setting WHERE key='aaj.from'").fetchone()
    except sqlite3.Error:
        r = None
    v = str((r[0] if r else "") or "").strip()[:10]
    return v if len(v) == 10 and v[4] == "-" and v[7] == "-" else "2026-10-01"


def tap_only(con):
    """{order_id} -- orders with a line the book reads came on reception's tap alone (no Marg bill, no scan)."""
    return {int(r[0]) for r in con.execute("SELECT DISTINCT order_id FROM order_book_line WHERE (state = 'came' OR COALESCE(came_packs, 0) > 0)"
                                           " AND COALESCE(bill_no, '') = '' AND scan_id IS NULL")}


def scan_due(con, now=None):
    now = now or dt.datetime.now()
    book_at(con, now)
    tap = tap_only(con)
    rows = [(int(i), str(d)) for i, d in con.execute(S1161_SQL, (now.date().isoformat(), staff_floor(con))) if int(i) in tap]
    return dict(n=len(rows), since=(min(d for _, d in rows) if rows else None), ids=[i for i, _ in rows])
# ---- S1161 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1174_JUDGE_ON_BOOK (07-Dec-2026, Sanjeevni session 651; S646_SJ7_PLAN kit 5 K4c-c, order_judge; his 'yes' 15:29 IST) ---------------
#  order_judge (S1057) still decides, for every order groups() reads, whether it is IN MARG, and regroup() above groups an arrived order by
#  that word: not in Marg -> 'arr' ("goods came, Marg entry pending"), in Marg -> 'gap' / 'done'. Every line's state is already the book's.
#  When setting book.pages names 'judge' (beside 'flow'), an order on whose lines the BOOK reads a Marg bill (order_book_line.bill_no -- the
#  book's own match, day rule included) stands in Marg, with the book's bills added. ONE WAY ONLY: the book adds the word, it never takes
#  it away -- on the 07-Dec copy the book reads no bill on seven call / paper orders written after their goods and Marg bill came (Mannat
#  60/71/82, Gunina 67, Janta 68, L.K. 70, Jubilee 114 -- "came -- reception's 'Maal aaya', no bill scanned yet"), which order_judge rightly
#  keeps in Marg; that is a gap of the book's own match (an F at the S651 close, before kit 6). The scan box (S1058 scan ties) stays
#  order_judge's. 'judge' not named, the book stale or missing, or any fault: regroup() exactly as before. Reads only; writes nothing.
S1174_KIT = "S1174_JUDGE_ON_BOOK"
S1174_PAGE = "judge"


def s1174_on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return S1174_PAGE in [p.strip().lower() for p in str((r[0] if r else "") or "").split(",")]
    except sqlite3.Error:
        return False


def s1174_marg(con):
    """{order_id: set of the Marg bill numbers the book reads on its lines} -- orders with at least one; the book's table only."""
    out = {}
    for oid, bno in con.execute("SELECT order_id, bill_no FROM order_book_line WHERE COALESCE(TRIM(bill_no), '') <> ''"):
        out.setdefault(int(oid), set()).add(str(bno).strip())
    return out


def s1174_orders(con, G):
    """G with every order the book reads a Marg bill on standing in Marg (its bills joined). A new dict; G itself is not changed."""
    M = s1174_marg(con)
    res = dict(G)
    for g in GROUPS:
        rows = []
        for r in G.get(g) or []:
            if r.get("id") and not r.get("orderless") and int(r["id"]) in M:
                r = dict(r, in_marg=True, bills=sorted(set(map(str, r.get("bills") or [])) | M[int(r["id"])]))
            rows.append(r)
        res[g] = rows
    return res


_regroup_before_s1174 = regroup


def regroup(con, now, G):                                        # noqa: F811 -- S1174
    if s1174_on(con):
        try:
            book_at(con, now)
            G = s1174_orders(con, G)
        except Exception as e:                                    # noqa: BLE001 -- order_judge's word stands
            print("S1174 in-Marg on the book failed, order_judge's word: %r" % (e,), file=__import__("sys").stderr)
    return _regroup_before_s1174(con, now, G)
# ---- S1174 end --------------------------------------------------------------------------------------------------------------------------
