#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_slipnext.py -- S1685_LAB_NEXT_NK_SLIP (NK Pathology, session 798, 26-Dec-2026). NK PATHOLOGY'S FILE.

HIS WORD 21:21: "the reception NK book, which is used strictly in order: the next number build up, and leave all others for now."
(Read from his login 21:1x: Lab counter slips 8405-8407 on 25-Dec, 8408-8412 on 26-Dec, one after another.)

  THE FILL   reception's form (/finance/lab/r, the Lab / Centre tab, today, opened plain -- no link that fills the form itself) gets its
             empty 'Booking slip no.' box filled with the next number of NK's own counter book: the highest number of that book used so
             far (reception's live entries, Labmate's Req. No., the slips written cancelled -- the Slip books page's own count,
             lab_journey_web.book_stats) + 1, or the book's first number when none is used. Past the book's last number nothing is
             filled and the line says the book is full. The line beside it says it can be changed; tapping the box selects the
             number, so typing another replaces it. A centre's slip is typed over as before.
  NOT HERE   centres' books, DTH, the yesterday page, a form opened from a missed-entry button, a home booking, an 'on its way' arrival.

Switch: /root/labdata/_off/SLIPNEXT_OFF (the form exactly as before). lab_journey_web.py and Labmate are NOT changed; mounted by
lab_door.py (one MOUNTS line, after S1679). Reads lab.db only; writes nothing.
"""
import os
import re
import sys

import lab_journey as J
import lab_staff as LS

KIT = "S1685_LAB_NEXT_NK_SLIP"
OFF = os.path.join(J.LAB_HOME, "_off", "SLIPNEXT_OFF")
FAMILY = "Lab counter"
BOX = "<div><div class='lbl'>Booking slip no.</div><input class='in' id='slip' inputmode='numeric' style='width:100%' oninput='org()'>"
SAVE_RE = re.compile(r"\{a:'save',kind:'lab',day:'(\d{4}-\d{2}-\d{2})'")
JS = ("<script>/*s1685*/(function(){var s=document.getElementById('slip');if(!s||!s.dataset.next)return;"
      "s.addEventListener('focus',function(){if(s.value===s.dataset.next){try{s.select()}catch(e){}}});"
      "if(typeof org==='function'){try{org()}catch(e){}}})()</script>")


def off():
    return os.path.exists(OFF)


def _W():
    import lab_journey_web as W                                            # noqa: PLC0415
    return W


def next_slip(c):
    """(the next number of NK's counter book, None when its book is full) -- and the book as (first, last)."""
    for b in _W().book_stats(c):
        if b["family"] != FAMILY:
            continue
        first, last = int(b["first"]), int(b["last"])
        hi = None
        q = "SELECT slip_no FROM lab_sample WHERE cancelled_at IS NULL AND CAST(slip_no AS INTEGER) BETWEEN ? AND ?"
        a = [first, last]
        if b["since"]:
            q += " AND day>=?"
            a.append(b["since"])
        nums = [int(J.norm_num(r[0])) for r in c.execute(q, a) if (J.norm_num(r[0]) or "").isdigit()]
        if "req_no" in J.cols(c, "bills"):
            q2 = "SELECT req_no FROM bills WHERE cancelled=0 AND CAST(req_no AS INTEGER) BETWEEN ? AND ?"
            a2 = [first, last]
            if b["since"]:
                q2 += " AND bill_date>=?"
                a2.append(b["since"])
            nums += [int(J.norm_num(r[0])) for r in c.execute(q2, a2) if (J.norm_num(r[0]) or "").isdigit()]
        nums += [int(x) for x in b["cancel_list"]]
        hi = max(nums) if nums else None
        n = first if hi is None else hi + 1
        return (n if n <= last else None), (first, last)
    return None, None


def _html(r):
    try:
        if getattr(r, "mimetype", "") == "text/html" and getattr(r, "status_code", 200) == 200:
            return r.get_data(as_text=True)
    except Exception:                                                      # noqa: BLE001
        pass
    return None


def fill(h, c):
    """The page with the next NK slip in its empty box, or the page as it was."""
    if h.count(BOX) != 1:
        return h
    m = SAVE_RE.search(h)
    if m is None or m.group(1) != J.today():
        return h
    n, book = next_slip(c)
    if book is None:
        return h
    if n is None:
        new = BOX.replace("Booking slip no.</div>", "Booking slip no. <span class='hint'>NK की बुक %d–%d पूरी — नई बुक Slip books में लिखें</span></div>"
                          % book, 1)
        return h.replace(BOX, new, 1)
    new = BOX.replace("Booking slip no.</div>", "Booking slip no. <span class='hint'>NK की अगली स्लिप · बदल सकते हैं</span></div>", 1).replace(
        "id='slip' inputmode='numeric'", "id='slip' inputmode='numeric' value='%d' data-next='%d'" % (n, n), 1)
    h = h.replace(BOX, new, 1)
    return h.replace("</body>", JS + "</body>", 1) if "</body>" in h else h + JS


def _w_samples(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            from flask import request                                      # noqa: PLC0415
            if off() or request.args or not _W().may_rec(LS.user()):
                return r
            h = _html(r)
            if h is None or BOX not in h:
                return r
            c = J.con()
            try:
                r.set_data(fill(h, c))
            finally:
                c.close()
        except Exception as ex:                                            # noqa: BLE001 -- the page as it was, and said
            print("lab_slipnext: reception's page %s" % repr(ex)[:200], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


WRAPS = {}


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] == "s1282_samples" and not getattr(fn, "_s1685", False):
            vf[ep] = _w_samples(fn)
            vf[ep]._s1685 = True
            WRAPS["s1282_samples"] = True


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py after lab_labno (S1679)."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.record(_wrap)
    return bp
