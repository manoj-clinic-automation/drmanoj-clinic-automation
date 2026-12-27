#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthbook.py -- S1696_LAB_DTH_BOOK (NK Pathology, session 801, 27-Dec-2026). NK PATHOLOGY'S FILE.

HIS WORD 14:46: "One booking slip, book from 2501 to 2600 is kept at DTH lab. It is for those patients of the main lab which get their
sampling done at the DTH lab. So like any other collectors, this slip is filled and the payment is brought to the reception of the lab
here. This is missing from the flow."  14:51: the day statement and Dr Bhawna's money lines name the slip number too.

  THE BOOK      a slip family 'DTH lab' 2501-2600 (takers Sandeep, Surendra -- they carry the samples and the reports): the Slip books
                page counts it, reception's form says 'स्लिप 2501 -> DTH lab सही', a new DTH lab book can be registered there.
  THE DTH PAGE  /finance/lab/dth gains a tile 'NK मरीज़': the slip box filled with the book's next number (changeable), Cash / UPI /
                Balance, Urgent, Save. The entry is an 'on its way' one (lab_collect kind 'centre', place 'DTH lab', staff the DTH
                login) and joins the page's own 'भेजना है' list, sent with whoever carries it; हटाएँ while it is still there.
  RECEPTION     it shows under 'रास्ते में' like a centre's sample (who took it, who is bringing it, the money); 'आ गए -> Lab No.' fills
                the slip and the money; a 25xx slip typed on the plain form links to it by itself (lab_collect.auto_match).
  THE MONEY     the day statement tags each such patient 'DTH LAB · Slip N'; Dr Bhawna's 'Cash, UPI and balances' names it too.

Switch: /root/labdata/_off/DTHBOOK_OFF -- the pages exactly as before (the book itself stays known until the next restart).
lab_journey.py, lab_journey_web.py, lab_collect.py, lab_bhawna_pages.py and Labmate are NOT changed: re-bound at mount by lab_door.py
(one MOUNTS line). Writes only lab.db's lab_collect, as lab_collect's own taps do.
"""
import json
import os
import re
import sys

from flask import jsonify, request

import lab_journey as J
import lab_staff as LS

KIT = "S1696_LAB_DTH_BOOK"
OFF = os.path.join(J.LAB_HOME, "_off", "DTHBOOK_OFF")
FAMILY, FIRST, LAST, HINDI = "DTH lab", 2501, 2600, "DTH लैब"
TAKERS = ("Sandeep", "Surendra")
PLACE = FAMILY
TILE = "NK मरीज़"
OPD_F = ("<div><div class='lbl'>Booking slip no. <span class='hint'>DTH OPD 7700–7799</span></div><input "
         "class='in' id='ds' inputmode='numeric' style='width:100%'></div><div><div class='lbl'>Receipt no. "
         "(R-)</div><input class='in' id='dr' inputmode='numeric' style='width:100%'></div>")
OPD_ACT = "a:'dth_save',kind:'dth_opd',"
OPD_ARGS = "receipt:cv('dr'),ipd:cv('di'),"


def off():
    return os.path.exists(OFF)


def _LC():
    import lab_collect as LC                                               # noqa: PLC0415
    return LC


def _W():
    import lab_journey_web as W                                            # noqa: PLC0415
    return W


def esc(x):
    return LS.esc(x)


def is_ours(r):
    return bool(r) and r.get("kind") == "centre" and (r.get("place") or "") == PLACE


def in_book(slip, c):
    return (J.family_of(slip, J.books(c)) or ("",))[0] == FAMILY


def book_of(c):
    """(first, last, since) of the current DTH lab book: the registered one, else 2501-2600."""
    for b in J.books(c):
        if b["family"] == FAMILY:
            return b["first_no"], b["last_no"], b["since"]
    return FIRST, LAST, None


def next_slip(c):
    """The book's next number (None when it is full): the highest used anywhere -- reception's entries, the DTH page's own entries,
    Labmate's Req. No., the slips written cancelled -- plus one."""
    a, z, since = book_of(c)
    nums = []
    q = "SELECT slip_no FROM lab_sample WHERE cancelled_at IS NULL AND CAST(slip_no AS INTEGER) BETWEEN ? AND ?" + (" AND day>=?" if since else "")
    nums += [J.norm_num(r[0]) for r in c.execute(q, [a, z] + ([since] if since else []))]
    q = "SELECT slip_no FROM lab_collect WHERE state<>'cancelled' AND CAST(slip_no AS INTEGER) BETWEEN ? AND ?" + (" AND day>=?" if since else "")
    nums += [J.norm_num(r[0]) for r in c.execute(q, [a, z] + ([since] if since else []))]
    if "req_no" in J.cols(c, "bills"):
        q = "SELECT req_no FROM bills WHERE cancelled=0 AND CAST(req_no AS INTEGER) BETWEEN ? AND ?" + (" AND bill_date>=?" if since else "")
        nums += [J.norm_num(r[0]) for r in c.execute(q, [a, z] + ([since] if since else []))]
    nums += [J.norm_num(r[0]) for r in c.execute("SELECT slip_no FROM lab_slip_cancel")]
    used = [int(x) for x in nums if (x or "").isdigit() and a <= int(x) <= z]
    n = (max(used) + 1) if used else a
    return n if n <= z else None


# ------------------------------------------------------------------------------------------------ the DTH page
def _row(c, its, r):
    LC = _LC()
    left, right = LC._nk_line(c, its, r)
    d = LC.item_of(its, r)
    if right == "GIVE":
        right = LC._pill("rep", "रिपोर्ट आ रही")
    if r["state"] == "here":
        right = ("<label class='pk'><input type='checkbox' class='snd' value='%d' checked> %s</label> <button class='x' "
                 "onclick=\"arm(this,function(){cpost({a:'cancel',id:%d})})\">हटाएँ</button>"
                 % (r["id"], LC._pill("here", "भेजना है"), r["id"]))
    nm = (d or {}).get("name") or ""
    return ("<div class='cd' data-s1696='%d'><div class='row'><div class='f1'><div class='ln'><b>%s · Slip %s%s</b> · %s%s</div><div "
            "class='sm2 mu'>%s</div></div><div class='right'>%s</div></div></div>" % (
                r["id"], esc(TILE), esc(r["slip_no"] or ""), (" · " + esc(nm)) if nm else "", esc(LC.paid_words(r)),
                " <span class='urg'>URGENT</span>" if r["urgent"] else "", esc(left), right or ""))


def _form(c):
    LC = _LC()
    n = next_slip(c)
    a, z, _s = book_of(c)
    hint = ("%s की बुक %d–%d · अगली स्लिप · बदल सकते हैं" % (HINDI, a, z)) if n else ("%s की बुक %d–%d पूरी — नई बुक Slip books में लिखें" % (HINDI, a, z))
    return ("<div><div class='lbl'>Booking slip no. <span class='hint'>%s</span></div><input class='in' id='ds' inputmode='numeric' "
            "style='width:100%%'%s></div>%s" % (esc(hint), (" value='%d'" % n) if n else "", LC.pay_boxes("n")))


def page(h, c, nk):
    """The DTH page with the tile, (on the tile) its form, and this book's entries in the list and in 'भेजना है'."""
    LC = _LC()
    D = LC.DTH
    a = "?t=tpa'>TPA</a>"
    if h.count(a) != 1:
        return h
    h = h.replace(a, a + "<a class='%s' href='%s?t=nk' style='grid-column:1/-1'>%s</a>" % ("on" if nk else "", D, esc(TILE)), 1)
    if nk:
        if h.count(OPD_F) != 1 or h.count(OPD_ACT) != 1:
            return h
        h = h.replace("<a class='on' href='%s?t=opd'>" % D, "<a class='' href='%s?t=opd'>" % D, 1)
        h = h.replace(OPD_F, _form(c), 1).replace(OPD_ACT, "a:'dthbook_save',", 1).replace(OPD_ARGS, "cash:cv('nc'),upi:cv('nu'),bal:cv('nb'),", 1)
    t = J.today()
    its = LC.Items(c)
    mine = LC.rows(c, "kind='centre' AND place=? AND state<>'cancelled' AND day>=?", (PLACE, LC.since(LC.LOOK_DAYS - 1)))
    show = []
    for r in reversed(mine):
        d = LC.item_of(its, r)
        if r["day"] == t or r["state"] in LC.OPEN_PRE or (d is not None and LC.gave_ev(d) is None):
            show.append(r)
    if not show:
        return h
    cards = "".join(_row(c, its, r) for r in show)
    i = h.find("<section><h2>आज · ")
    if i < 0:
        return h
    e = h.find("</h2>", i) + len("</h2>")
    empty = "<div class='cd'>अभी कोई सैंपल नहीं।</div>"
    if h[e:e + len(empty)] == empty:
        h = h[:e] + cards + h[e + len(empty):]
    else:
        h = h[:e] + cards + h[e:]
    sent = len([r for r in show if r["sent_at"] and r["sent_at"][:10] == t])
    if sent:
        h = re.sub(r"<section><h2>आज · (\d+) सैंपल NK को भेजे", lambda m: "<section><h2>आज · %d सैंपल NK को भेजे" % (int(m.group(1)) + sent), h, count=1)
    here = len([r for r in show if r["state"] == "here"])
    if here:
        m = re.search(r"<b>भेजना है · (\d+)</b>", h)
        if m:
            h = h[:m.start()] + "<b>भेजना है · %d</b>" % (int(m.group(1)) + here) + h[m.end():]
        else:
            J_ = J
            carriers = list(J_.DTH_TAKERS) + [x for x in J_.OTHER_STAFF if x not in J_.DTH_TAKERS]
            batch = ("<div class='batch'><div class='ln'><b>भेजना है · %d</b> — कौन ले जा रहा?</div><div class='names'>"
                     "%s</div><select class='x' id='dco' onchange=\"pkc(this.value,null)\"><option value=''>और ▾"
                     "</option>%s</select><input type='hidden' id='dc'><div class='err' id='errb' style='display:none'>"
                     "</div><button class='big dark' onclick=\"sendb(this)\">भेजें →</button></div>" % (
                         here, "".join("<button class='bt2 cr' onclick=\"pkc('%s',this)\">%s</button>" % (esc(x), esc(x)) for x in J_.DTH_TAKERS),
                         "".join("<option>%s</option>" % esc(x) for x in carriers if x not in J_.DTH_TAKERS)))
            j = h.find("<section><h2>आज · ")
            k = h.rfind("<section class='ul'>", 0, j)                    # S1643's urine line sits just above the list: the batch above it
            j = k if k >= 0 and h.find("</section>", k) + len("</section>") == j else j
            h = h[:j] + batch + h[j:]
    return h


def _html(r):
    try:
        if getattr(r, "mimetype", "") == "text/html" and getattr(r, "status_code", 200) == 200:
            return r.get_data(as_text=True)
    except Exception:                                                      # noqa: BLE001
        pass
    return None


def _w_dth(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            LC = _LC()
            if off() or request.args.get("v") == "r" or not LC.may_dth(LS.user()):
                return r
            h = _html(r)
            if h is None:
                return r
            c = LC.con()
            try:
                r.set_data(page(h, c, request.args.get("t") == "nk"))
            finally:
                c.close()
        except Exception as ex:                                            # noqa: BLE001 -- the page as it was, and said
            print("lab_dthbook: the DTH page %s" % repr(ex)[:200], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


# ------------------------------------------------------------------------------------------------ the taps
def _save(c, u, j):
    LC = _LC()
    slip = J.norm_num(j.get("slip"))
    if not re.fullmatch(r"\d{3,6}", slip or ""):
        return LC._bad("स्लिप नं. लिखें")
    if not in_book(slip, c):
        a, z, _s = book_of(c)
        return LC._bad("%s की स्लिप %d–%d होती है" % (HINDI, a, z))
    t = J.today()
    w = LC.slip_taken(c, slip, t)
    if w:
        return LC._bad(w)
    cash, upi, bal = LC.money3(j)
    c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, cash, upi, balance, urgent, state, who, at)"
              " VALUES ('centre',?,?,?,?,?,?,?,?,'here',?,?)", (LC.acting(u, j) or u, PLACE, t, slip, cash or None, upi or None,
                                                                bal or None, 1 if j.get("urgent") else 0, u, J.stamp()))
    c.commit()
    return jsonify({"ok": True, "go": "%s?t=nk" % LC.DTH})


def _w_capi(fn):
    def w(*a, **k):
        try:
            if off():
                return fn(*a, **k)
            j = request.get_json(silent=True)
            act = j.get("a") if isinstance(j, dict) else None
            if act not in ("dthbook_save", "dth_send", "cancel"):
                return fn(*a, **k)
            LC = _LC()
            u = LS.user()
            if not LC.may_dth(u):
                return fn(*a, **k)
            c = LC.con()
            try:
                if act == "dthbook_save":
                    return _save(c, u, j)
                if act == "cancel":
                    r = LC.one(c, J.as_int(j.get("id")))
                    if not is_ours(r):
                        return fn(*a, **k)
                    if r["state"] != "here":
                        return LC._bad("ये अब हटाया नहीं जा सकता")
                    c.execute("UPDATE lab_collect SET state='cancelled', cancelled_at=?, cancelled_by=? WHERE id=? AND state='here'",
                              (J.stamp(), u, r["id"]))
                    c.commit()
                    return jsonify({"ok": True})
                to = re.sub(r"\s+", " ", str(j.get("to") or "")).strip()[:40]
                ids = [J.as_int(x) for x in (j.get("ids") or []) if J.as_int(x)]
                if not to or not ids:
                    return fn(*a, **k)
                st, n = J.stamp(), 0
                for rid in ids:
                    cur = c.execute("UPDATE lab_collect SET state='sent', sent_at=?, sent_with=? WHERE id=? AND state='here' AND kind='centre'"
                                    " AND place=?", (st, to, rid, PLACE))
                    n += cur.rowcount or 0
                c.commit()
            finally:
                c.close()
            out = fn(*a, **k)
            if n:
                resp, code = (out if isinstance(out, tuple) else (out, 200))[:2]
                body = resp.get_json(silent=True) or {}
                if body.get("ok"):
                    body["n"] = int(body.get("n") or 0) + n
                    return jsonify(body)
            return out
        except Exception as ex:                                            # noqa: BLE001
            print("lab_dthbook: tap %s" % repr(ex)[:200], file=sys.stderr)
            return fn(*a, **k)
    w.__name__ = getattr(fn, "__name__", "w")
    return w


# ------------------------------------------------------------------------------------------------ reception's 'रास्ते में'
def _w_pre(fn):
    def w(r, *a, **k):
        h = fn(r, *a, **k)
        try:
            if off() or not is_ours(r) or r.get("state") != "sent":
                return h
            LC = _LC()
            was = "लिया %s" % LC._when(r["at"])
            now = "%s · भेजा %s · %s ला रहा" % (was, LC._when(r["sent_at"]), r["sent_with"] or "")
            if esc(was) in h:
                h = h.replace(esc(was), esc(now), 1)
        except Exception:                                                  # noqa: BLE001
            pass
        return h
    w.__name__ = getattr(fn, "__name__", "w")
    return w


# ------------------------------------------------------------------------------------------------ the statement, Dr Bhawna's money
def slips_of_day(c, day):
    """{Lab No.: slip} and {Labmate key: slip} of the day's patients from this book."""
    by_no, by_key = {}, {}
    for no, sl in c.execute("SELECT lab_no, slip_no FROM lab_sample WHERE day=? AND cancelled_at IS NULL AND slip_no IS NOT NULL", (day,)):
        if in_book(sl, c):
            by_no[J.norm_num(no)] = J.norm_num(sl)
    if "req_no" in J.cols(c, "bills"):
        lo, hi = J.day_span(day)
        for src, ref, srl, rq in c.execute("SELECT source, refno, srlno, req_no FROM bills WHERE +source=? AND bill_date>=? AND bill_date<?"
                                           " AND cancelled=0 AND req_no IS NOT NULL", (J.MACHINE, lo, hi)):
            if in_book(rq, c):
                by_key[J.bkey(src, ref)] = J.norm_num(rq)
                by_no.setdefault(J.norm_num(srl), J.norm_num(rq))
    return by_no, by_key


def _w_stmt_data(fn):
    def w(c, d, *a, **k):
        D = fn(c, d, *a, **k)
        try:
            if off():
                return D
            by_no, by_key = slips_of_day(c, d)
            for r in D.get("rows") or ():
                s = r.get("sample") or {}
                sl = J.norm_num(s.get("slip_no")) if s.get("slip_no") and in_book(s.get("slip_no"), c) else None
                sl = sl or by_key.get(r.get("bkey")) or by_no.get(J.norm_num((r.get("b") or {}).get("srlno")))
                if sl:
                    r["dthlab"] = sl
        except Exception as ex:                                            # noqa: BLE001
            print("lab_dthbook: statement %s" % repr(ex)[:200], file=sys.stderr)
        return D
    w.__name__ = getattr(fn, "__name__", "w")
    return w


SUB = "<tr class='sub'><td></td><td colspan='9'>"


def _w_stmt_row(fn):
    def w(r, *a, **k):
        h = fn(r, *a, **k)
        try:
            sl = r.get("dthlab")
            if not sl or off() or h.count(SUB) != 1:
                return h
            tag = "<span class='tag'>DTH LAB</span> Slip %s" % esc(sl)
            h = h.replace(" · Slip %s" % esc(sl), "", 1)
            i = h.find(SUB) + len(SUB)
            rest = h[i:]
            h = h[:i] + tag + (" · " if not rest.startswith("</td>") else "") + rest
        except Exception:                                                  # noqa: BLE001
            pass
        return h
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_money(fn):
    """Dr Bhawna's 'Cash, UPI and balances' (and his): a patient of this book reads 'NAME · DTH lab · Slip N'."""
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            if off():
                return r
            h = _html(r)
            if h is None:
                return r
            import lab_bhawna_pages as BP                                  # noqa: PLC0415
            c = J.con()
            try:
                by_no, _k = slips_of_day(c, BP.day_asked())
            finally:
                c.close()
            for no, sl in by_no.items():
                m = re.search(r"<tr><th scope='row'>(?:<a href='[^']*'>)?%s\. [^<]*" % re.escape(esc(no)), h)
                if m:
                    h = h[:m.end()] + " <span class='s1696'>· DTH lab · Slip %s</span>" % esc(sl) + h[m.end():]
            r.set_data(h)
        except Exception as ex:                                            # noqa: BLE001
            print("lab_dthbook: money %s" % repr(ex)[:200], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


# ------------------------------------------------------------------------------------------------ the mount
WRAPS = {}


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        tail = ep.rsplit(".", 1)[-1]
        wr = {"s1306_dth": _w_dth, "s1304_api": _w_capi, "s1444_money": _w_money}.get(tail)
        if wr is not None and not getattr(fn, "_s1696", False):
            vf[ep] = wr(fn)
            vf[ep]._s1696 = True
            WRAPS[tail] = True


def add_family():
    if any(f[2] == FAMILY for f in J.FAMILIES):
        return
    J.FAMILIES = tuple(J.FAMILIES) + ((FIRST, LAST, FAMILY, HINDI, TAKERS),)
    W = _W()
    if FAMILY not in W.BOOK_PICK:
        W.BOOK_PICK = tuple(W.BOOK_PICK) + (FAMILY,)
    LR = sys.modules.get("lab_reception")
    if LR is not None and hasattr(LR, "BOOKS") and not any(b[3] == FAMILY for b in LR.BOOKS):
        LR.BOOKS = tuple(LR.BOOKS) + ((FIRST, LAST, HINDI, FAMILY),)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py after lab_collect (S1304)."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if off():
        return bp
    add_family()
    LC, W = _LC(), _W()
    if not getattr(LC._pre_card, "_s1696", False):
        LC._pre_card = _w_pre(LC._pre_card)
        LC._pre_card._s1696 = True
    if not getattr(W.statement_data, "_s1696", False):
        W.statement_data = _w_stmt_data(W.statement_data)
        W.statement_data._s1696 = True
    if not getattr(W._stmt_row, "_s1696", False):
        W._stmt_row = _w_stmt_row(W._stmt_row)
        W._stmt_row._s1696 = True
    bp.record(_wrap)
    return bp
