

# ================================================================ S1034 (S584, 01-Dec-2026): a refund day whose boxes were written NET
# A day saved with the register's own refund line ('Cash wapas diye', S999) is read GROSS: its boxes are what was taken, and a radd
# Docterz cancelled too is counted back on Docterz's side. On 30-Nov the staff wrote the boxes already net of the refund AND filled
# 'Cash wapas diye' -- the gross reading then showed Docterz Rs 600 more, "not explained", though the money matched to the rupee.
# Now: when the gross reading leaves Docterz more by EXACTLY the refund line, the refund line equals the desk's refunds, and the
# same day read NET balances to the paisa, the net reading is the day's answer, with one note saying so. Anything else (or any
# fault here): the gross reading, exactly as before. The net reading is check_day's own body with _s999_reg answering "net" for
# this thread only.
import threading as _s1034_threading

_S1034_TL = _s1034_threading.local()
_s1034_reg_before = _s999_reg
_s1034_check_before = check_day


def _s999_reg(con, d):                                   # noqa: F811 -- S1034
    if getattr(_S1034_TL, "net", False):
        return False, 0
    return _s1034_reg_before(con, d)


def check_day(con, d):                                   # noqa: F811 -- S1034
    out = _s1034_check_before(con, d)
    try:
        tp = out.get("top") or {}
        if out.get("state") != "checked" or not tp.get("gross"):
            return out
        g = -int(tp.get("left") or 0)
        w = int(tp.get("wapas") or 0)
        if w <= 0 or g != w or int(tp.get("desk") or 0) != w:   # the whole refund line counted twice, nothing else
            return out
        _S1034_TL.net = True
        try:
            alt = _s1034_check_before(con, d)
        finally:
            _S1034_TL.net = False
        at = alt.get("top") or {}
        if alt.get("state") != "checked" or int(at.get("left") or 0) != 0:
            return out
        alt["s999"] = out.get("s999")                    # the refund line against the desk: as the gross reading found it
        for _c in alt.get("cards", []):                  # second look: the day has its refund line -- no refund tap on a card
            if _c.get("kind") == "less":
                _c["s999"] = True
        alt["s1034_net"] = dict(wapas=w, gap=g)
        at["netread"] = w
        alt["notes"].insert(0, ("The register's boxes were written after the refund (the 'Cash wapas diye' %s was already "
                                "taken out of them) — read as a net day: matched, nothing counted back" % rs(w),
                                "Register ke khaane refund ke baad likhe gaye ('Cash wapas diye' ke %s pehle hi ghata diye gaye "
                                "the) — net din ki tarah padha: mil gaya, kuch wapas nahi gina" % rs(w)))
        return alt
    except Exception:                                    # noqa: BLE001 -- S1034: any fault, the gross reading as before
        _S1034_TL.net = False
        return out
