# -*- coding: utf-8 -*-
"""order_track_book.py -- kit S1165_TRACK_ON_BOOK (07-Dec-2026, Sanjeevni session 647; S617_BUILD_SEQUENCE row 10 = SJ-7 K4c-a,
S646_SJ7_PLAN v1 kit 3, his "PLAN OK" 11:54 IST; F-2051).

Two screens still drew order state from the raw order columns beside the order book: Shavez's order list /finance/porders/s454/track
(order_track_page.model <- order_track.light_all) and the red "Purane order" box of the order screen with the cards' "PURANA · N din"
tags (order_s778.red_lines <- order_track.late_orders + order_carry + Marg's old group). When setting book.pages names 'track':
  * the order list re-reads every booked line's STATE and REASON from order_book_line:
        came                        -> came
        on_the_way                  -> open (awaited)
        still_to_come               -> part (something of the line came, the rest awaited) / open (nothing of it yet)
        dropped / out_of_stock      -> short with the book's reason, when goods of that order came (the order came short);
                                       settled with the book's reason, when nothing of it came (S958: an order no longer awaited);
                                       came, when the book counts every pack of the line in
    and the order's own fields (arrived, in Marg, late, open, short, its section) are worked out from those lines by light_all's own
    rule. WHEN an order is late is unchanged: its own due time (order_track.due_at). Arrived = the book reads something of it came;
    in Marg = a came line carries a Marg bill in the book, or Marg's bill already stood on the order (older than the book's 30-day
    look-back). The scan half (stamps, heads, other dealers) is untouched.
  * the red box's lines are the book's OPEN lines (on the way / still to come), one per dealer + medicine, kind 'late', ref
    'order:line' -- the same filters after (3 working days, Out of stock, Dobara order karo, ordered again); carries and Marg's old
    group no longer feed it (A-D245: a list shows an order line as waiting only on the book's open lines).
A book older than order_due_book.BOOK_MAX_AGE_H hours, no book, the page off, or any fault: both exactly as before (the callers' wraps).
Words: the owner reads the book's reason as it is; the staff read it in Roman Hindi (why_hi), the English kept where no rule fits.
Reads only; writes nothing.
"""
import re
import sqlite3

KIT = "S1165_TRACK_ON_BOOK"
VERSION = "1.0"
PAGE = "track"
OPEN = ("on_the_way", "still_to_come")
SETTLE = ("dropped", "out_of_stock")


def on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return PAGE in [p.strip().lower() for p in str((r[0] if r else "") or "").split(",")]
    except sqlite3.Error:
        return False


def _odb():
    import order_due_book as D                                # noqa: PLC0415 -- beside this file
    return D


def _ot():
    import order_track as OT                                  # noqa: PLC0415
    return OT


def fresh(con, now):
    """Raises when there is no book or it is older than order_due_book.BOOK_MAX_AGE_H hours at `now` (S1160's rule)."""
    return _odb().book_at(con, now)


def book(con):
    """{line_id: dict(state, why, came, bill, order_id)} -- the book's table only."""
    out = {}
    for lid, oid, st, why, cp, bill in con.execute("SELECT line_id, order_id, state, reason, came_packs, bill_no FROM order_book_line"):
        out[int(lid)] = dict(state=str(st), why=str(why or ""), came=float(cp or 0), bill=str(bill or "").strip(), order_id=int(oid))
    return out


def _num(v):
    return int(round(v)) if abs(v - round(v)) < 1e-9 else v


def _qw(con, n, ps, item):
    try:
        return _ot()._qw(con, n, ps, item)
    except Exception:                                         # noqa: BLE001
        return "%s" % n


def reline(con, x, b, came_any):
    """One line of light_all's row, its state from the book (b). Notes from the raw columns are kept only where the state is unchanged."""
    packs = int(x.get("packs") or 0)
    ps = int(x.get("pack_size") or 1)
    st, cp = b["state"], b["came"]
    y = dict(x, book_why=b["why"])
    y.pop("gone", None)
    if st == "came" or (st in SETTLE and packs > 0 and cp >= packs):
        y.update(state="came", came=_num(cp) if cp > 0 else packs, short=0)
    elif st == "on_the_way":
        y.update(state="open", came=0, short=0)
    elif st == "still_to_come":
        if cp > 0:
            y.update(state="part", came=_num(cp), short=max(packs - int(cp), 0))
        else:
            y.update(state="open", came=0, short=0)
    elif st in SETTLE and came_any:
        y.update(state="short", came=_num(cp), short=(max(packs - int(cp), 0) or packs))
    else:
        y.update(state="settled", came=_num(cp), short=0, gone=b["why"] or st)
    if y["state"] != x.get("state"):
        y["notes"] = []
    y["short_text"] = _qw(con, y["short"], ps, x.get("item")) if y["short"] else ""
    return y


def rerow(con, s, B, now):
    """light_all's row with every booked line from the book and the row's fields worked out by light_all's own rule."""
    lines = s.get("lines") or []
    booked = [x for x in lines if int(x["id"]) in B]
    if not booked:
        return s                                              # an order the book does not hold: as it was
    came_any = any(B[int(x["id"])]["came"] > 0 or B[int(x["id"])]["state"] == "came" for x in booked)
    unbooked = len(booked) < len(lines)
    L = [reline(con, x, B[int(x["id"])], came_any) if int(x["id"]) in B else x for x in lines]
    marg_book = any(B[int(x["id"])]["bill"] or B[int(x["id"])]["why"].startswith("came from ") for x in booked
                    if B[int(x["id"])]["state"] == "came" or B[int(x["id"])]["came"] > 0)
    arrived = bool(came_any or (unbooked and s.get("arrived")))
    in_marg = bool(marg_book or s.get("in_marg"))             # the book reads bills of its look-back only (rule 10): an older Marg bill stands
    open_ = [x for x in L if x["state"] in ("open", "part")]
    shorts = [x for x in L if x["state"] == "short"]
    came = [x for x in L if x["state"] == "came"]
    due = s.get("due_at")
    late = bool(due and now > due and open_)
    if not arrived:
        key = "not_arrived"
    elif open_:
        key = "part"
    elif not in_marg and len(shorts) < len([x for x in L if not x.get("gone")]):
        key = "awaiting"
    elif shorts:
        key = "short"
    else:
        key = "complete"
    if L and all(x.get("gone") for x in L):
        key = "dropped"
    bills = sorted({B[int(x["id"])]["bill"] for x in booked if B[int(x["id"])]["bill"]} |
                   {str(x.get("bill") or "") for x in L if int(x["id"]) not in B and x.get("bill")})
    return dict(s, lines=L, arrived=arrived, in_marg=in_marg, bills=bills, n=len([x for x in L if not x.get("gone")]), came=len(came),
                open=len(open_), short=len(shorts), late=late, part=(key == "part"), key=key, complete=(key == "complete"),
                arrived_at=(s.get("arrived_at") if arrived else None), arrived_how=(s.get("arrived_how") if arrived else ""), book=KIT)


def rows(con, now, R):
    """light_all's rows re-read through the book. Raises on a stale or missing book (the caller keeps R as it was)."""
    fresh(con, now)
    B = book(con)
    return [rerow(con, s, B, now) for s in R]


def red_cands(con, en, qty):
    """The red box's candidates: the book's open lines, oldest first (order_s778.red_lines' shape; qty = order_s778._qty)."""
    pa = _ot()._pa()
    rf = con.row_factory
    con.row_factory = sqlite3.Row
    try:
        L = [dict(r) for r in con.execute("SELECT * FROM order_book_line WHERE state IN ('on_the_way','still_to_come') ORDER BY at, line_id")]
    finally:
        con.row_factory = rf
    out = []
    for l in L:
        ps = int(l.get("pack_size") or 1)
        packs = int(l.get("packs") or 0)
        left = max(packs - int(float(l.get("came_packs") or 0)), 0) or packs
        sn = str(l.get("sn") or "") or pa.supplier_key(l.get("vendor") or "")
        out.append(dict(kind="late", ref="%d:%d" % (int(l["order_id"]), int(l["line_id"])), sn=sn, vendor=l.get("vendor") or sn, item=l["item"],
                        packs=left, pack_size=ps, qty_text=qty(con, en, l["item"], left, ps), at=str(l.get("at") or l.get("day") or ""),
                        from_order=int(l["order_id"]), why=str(l.get("reason") or "")))
    return out


# ------------------------------------------------------------------ the staff's words for the book's reason (Roman Hindi)
_DM = r"(\d\d-\d\d)"
_HI = (
    (r"^came on bill (\S+) " + _DM + r"$", r"bill \1 \2 par aayi"),
    (r"^came -- reception's 'Maal aaya' " + _DM + r", no bill scanned yet$", r"reception ne \1 ko Maal aaya dabaya, bill scan abhi nahi"),
    (r"^(\d+(?:\.\d+)?) of (\d+) came \(on bill (\S+) " + _DM + r"\)$", r"\2 mein se \1 aayi (bill \3 \4)"),
    (r"^ordered again " + _DM + r" \(order (\d+)\)$", r"\1 ko dobara order hua (order \2)"),
    (r"^rest not supplied -- dropped " + _DM + r"$", r"baaki dealer ne nahi bheji -- \1 ko chhod di"),
    (r"^not supplied -- dropped " + _DM + r"$", r"dealer ne nahi bheji -- \1 ko chhod di"),
    (r"^rest due by " + _DM + r"(.*)$", r"baaki \1 tak aani hai\2"),
    (r"^ordered " + _DM + r" -- due by " + _DM + r"(.*)$", r"\1 ko order hua -- \2 tak aani hai\3"),
    (r"^did not come with the delivery of " + _DM + r" -- due by " + _DM + r"(.*)$", r"\1 ki delivery mein nahi aayi -- \2 tak aani hai\3"),
    (r"^dealer has none -- said " + _DM + r" by (.+)$", r"dealer ke paas nahi -- \1 ko \2 ne bataya"),
    (r"^dealer has none -- said " + _DM + r"$", r"dealer ke paas nahi -- \1 ko bataya"),
    (r"^you said stop$", r"doctor sahab ne band kiya"),
    (r"^last supplied by (.+)$", r"pichhli baar \1 ne di"),
    (r"^order cancelled$", r"order cancel hua"),
    (r"^never came -- your word " + _DM + r"$", r"nahi aayi -- doctor sahab ne \1 ko kaha"),
    (r"^not needed now\b.*$", r"abhi nahi chahiye"),
    (r"^came after the drop of " + _DM + r" -- (.*)$", r"\1 ke baad aayi -- \2"),
    (r"^came from (.+?) ?instead -- (.*)$", r"\1 se aayi -- \2"),
)


def why_hi(why):
    """The book's reason in the staff's Roman Hindi, piece by piece ('; '); a piece no rule fits stays as the book wrote it."""
    out = []
    for p in str(why or "").split("; "):
        p = p.strip()
        for pat, rep in _HI:
            if re.match(pat, p):
                p = re.sub(pat, rep, p).replace(" -- on bill ", " -- bill ")
                break
        out.append(p)
    return "; ".join(x for x in out if x)


def why_words(why, en):
    return str(why or "") if en else why_hi(why)
