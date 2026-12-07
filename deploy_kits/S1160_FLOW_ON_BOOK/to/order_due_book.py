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
