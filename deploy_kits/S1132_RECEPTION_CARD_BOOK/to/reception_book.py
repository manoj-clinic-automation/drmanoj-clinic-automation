"""S1132_RECEPTION_CARD_BOOK (06-Dec-2026, Sanjeevni session 630; plan v2 step 4 K4b-1, page 'reception'; board v2.1 screen 2, rule 9).

Reception's order screen ("आज के ऑर्डर", /finance/porders/s454/order) as ONE LINE PER DEALER, when setting book.pages names 'reception'
and Darpan's flow is live (order_d1053.live):
    Darpan ka OK · Thu 03-12-2026 13:30 ✓                      (or: Darpan ka OK baaki · WhatsApp band, call chalu)
    KEDAR — 6 दवा + 1 pending (30-11-2026)                     WhatsApp गया 12:52   /  अभी नहीं गया  /  WhatsApp लाइन में 12:50
    SEHGAL — 1 दवा  [call]   List dekho ▾  Call ho gaya        (a dealer with no Order-WhatsApp number, or withdrawn after the phone)
    [WhatsApp सब को भेजो]  [माल आया — bill साथ नहीं आया]
    पहले भेजा — माल नहीं आया · 2 ▾                              (earlier days' orders whose goods have not come; closed fold)
The cards are order_sheet.entries (the list the send-all sends); "+ N pending" is order_sheet.s1125_pending -- the same reader the dealer's
WhatsApp text uses, so the count is what goes in the message (only when book.pages names 'wa'). No message text on the screen (his 08:31).
Writers: none new -- "Call ho gaya" is the existing /api/s454/ordered (the call order), "WhatsApp सब को भेजो" the existing confirm screen,
"माल आया — bill साथ नहीं आया" the existing Maal aaya? screen. Off, not live, frozen, or any fault: the screen exactly as before this kit.
"""
import datetime as dt
import html
import json
import sqlite3
import sys
from urllib.parse import quote

KIT = "S1132_RECEPTION_CARD_BOOK"
PAGE = "reception"
WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
CSS = (".rbok{background:#e9f6ec;border:1px solid #9fd0ab;border-radius:12px;padding:10px 14px;font-weight:700;color:#1f6b35;font-size:16px;margin:6px 0}"
       ".rbwait{background:#fff6e0;border:2px solid #8a5a00;border-radius:12px;padding:10px 14px;font-weight:700;color:#6b4500;font-size:16px;margin:6px 0}"
       ".rbd{margin:8px 0}.rbd .a b{color:#8a5a00}.rbd .s.grn{color:#2f6b45;font-weight:700}.rbd .s.amb{color:#8a5a00;font-weight:700}"
       ".rbtag{display:inline-block;border:1px solid #c9c4b8;border-radius:8px;padding:0 7px;font-size:12.5px;color:#5b5b5b;margin-left:6px;font-weight:400}"
       ".rbd details{margin-top:4px}.rbd summary{display:inline-block;border:1px solid #c9c4b8;border-radius:9px;padding:6px 12px;cursor:pointer;"
       "font-size:14.5px;list-style:none}.rbd summary::-webkit-details-marker{display:none}.rbli{font-size:15px;padding:3px 0}"
       ".rbli.p{color:#5b5b5b}.rbnum a{font-weight:700}.rbold{margin:10px 0}.rbold summary{font-weight:700;color:#5b5b5b;cursor:pointer;padding:6px 0}"
       ".rbbtn{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}.rbbtn .big{flex:1 1 220px;margin:0}.rblnk{font-size:14px;margin:6px 0}"
       ".rblnk a{margin-right:14px}")


def log(where, e):
    print("S1132 %s: %r" % (where, e), file=sys.stderr)


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _os():
    import order_sheet                                         # noqa: PLC0415 -- beside this file
    return order_sheet


def _d53():
    import order_d1053                                         # noqa: PLC0415
    return order_d1053


def on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return PAGE in [p.strip().lower() for p in str((r[0] if r else "") or "").split(",")]
    except sqlite3.Error:
        return False


def applies(con):
    """On, Darpan's flow live, the order list not frozen."""
    if not on(con):
        return False
    try:
        import order_rules                                     # noqa: PLC0415
        if order_rules._frozen(con):
            return False
    except Exception as e:                                     # noqa: BLE001
        log("frozen", e)
        return False
    return bool(_d53().live(con))


def dmy(iso):
    s = str(iso or "")[:10]
    return "%s-%s-%s" % (s[8:10], s[5:7], s[0:4]) if len(s) == 10 and s[4] == "-" else s


def hm(iso):
    s = str(iso or "")
    return s[11:16] if len(s) >= 16 else ""


def day_text(iso):
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
        return "%s %s" % (WD[d.weekday()], d.strftime("%d-%m-%Y"))
    except ValueError:
        return dmy(iso)


def short(v):
    try:
        return str(_d53().short(v) or v).upper()
    except Exception:                                          # noqa: BLE001
        return str(v or "").upper()


def ok_by(by):
    b = str(by or "").strip().lower()
    if b in ("manoj", "owner", "doctor"):
        return "Doctor sahab"
    try:
        return _d53().who_name(by) or "Darpan"
    except Exception:                                          # noqa: BLE001
        return "Darpan"


def _pending(con, vendor, items):
    """[(day ISO, n items)] -- order_sheet.s1125_pending (the dealer's message's reader); [] when 'wa' is off or the book is not fresh."""
    OS = _os()
    try:
        if not OS._s1125_on(con):
            return []
        return [(day, len(its)) for day, its in OS.s1125_pending(con, vendor, [dict(item=i) for i in items])]
    except Exception as e:                                     # noqa: BLE001
        log("pending", e)
        return []


def _pending_items(con, vendor, items):
    OS = _os()
    try:
        if not OS._s1125_on(con):
            return []
        qw = OS.whole_units(con)
        return [(day, [(it, OS._s1125_qty(qw, it, left, ps)) for it, left, ps in its]) for day, its in OS.s1125_pending(con, vendor, [dict(item=i) for i in items])]
    except Exception as e:                                     # noqa: BLE001
        log("pending items", e)
        return []


def _today_orders(con, today):
    """Today's orders of this flow (made by call or WhatsApp), each with how it went."""
    out = []
    for o in con.execute("SELECT * FROM purchase_order WHERE order_src='s454' AND status IN ('sent','received') AND COALESCE(order_via,'')<>'paper' "
                         "AND substr(created_at,1,10)=? ORDER BY created_at, id", (today.isoformat(),)):
        o = dict(o)
        items = [r[0] for r in con.execute("SELECT item FROM purchase_order_line WHERE order_id=? ORDER BY id", (o["id"],))]
        m = None
        try:
            m = con.execute("SELECT status, sent_at, queued_at FROM supplier_msg WHERE kind='order' AND ref=? ORDER BY id DESC LIMIT 1", (o["id"],)).fetchone()
        except sqlite3.Error:
            m = None
        via = str(o.get("order_via") or "")
        at = hm(o["created_at"])
        if via.startswith("whatsapp") and m and m[0] == "sent":
            st, word = "grn", ("WhatsApp गया %s" % (hm(m[1]) or at)) + (" · call" if via == "whatsapp+call" else "")
        elif via.startswith("whatsapp"):
            st, word = "amb", "WhatsApp लाइन में %s" % (hm(m[2]) if m and m[2] else at)
        elif via == "scan":
            st, word = "grn", "Bill se order %s" % at
        else:
            st, word = "grn", "Call se order %s" % at
        out.append(dict(oid=int(o["id"]), sn=str(o.get("supplier_norm") or ""), vendor=o["vendor"], items=items, st=st, word=word))
    return out


def model(con):
    """What the screen draws: the OK line, one row per dealer (today's cards, then today's orders), the earlier un-arrived orders."""
    OS, D = _os(), _d53()
    today = OS.today()
    key, _ns = D.sheet_now(con)
    fr = D.final_row(con, key)
    locked = bool(D.locked(con))
    ok = None
    if fr and fr.get("by") != "install":
        ok = dict(by=ok_by(fr.get("by")), day=day_text(fr["at"]), at=hm(fr["at"]))
    es = OS.entries(con)
    try:
        _q, _nonum, call = OS.wa_plan(con)
        call_sn = {e["sn"] for e in call}
    except Exception as e:                                     # noqa: BLE001
        log("wa_plan", e)
        call_sn = set()
    rows = []
    for e in es:
        items = [l["item"] for l in e["lines"]]
        state = e.get("state") or "pending"
        if state == "in_line":
            kind, st, word = "line", "amb", "WhatsApp लाइन में"
            msg = ((e.get("draft") or {}).get("msg") or {})
            if msg.get("queued_at"):
                word += " " + hm(msg["queued_at"])
        elif e["sn"] in call_sn or not e.get("has_phone"):
            kind, st, word = "call", "", ""
        else:
            kind, st, word = "wa", "amb", "अभी नहीं गया"
        lst = []
        if kind == "call":
            for l in e["lines"]:
                try:
                    q = OS.qty_of(l, False, con=con)
                except Exception:                              # noqa: BLE001
                    q = str(l.get("qty") or "")
                lst.append((l["item"], q))
        rows.append(dict(sn=e["sn"], vendor=e["vendor"], short=short(e["vendor"]), n=len(items), pend=_pending(con, e["vendor"], items),
                         kind=kind, st=st, word=word, lst=lst, plist=(_pending_items(con, e["vendor"], items) if kind == "call" else []),
                         phone=e.get("phone"), wa=e.get("wa"), called=bool(e.get("called"))))
    for o in _today_orders(con, today):
        rows.append(dict(sn=o["sn"], vendor=o["vendor"], short=short(o["vendor"]), n=len(o["items"]), pend=_pending(con, o["vendor"], o["items"]),
                         kind="sent", st=o["st"], word=o["word"], lst=[], plist=[], phone=None, wa=None, called=False, oid=o["oid"]))
    older = []
    try:
        for s in D.sent_record(con):
            if str(s.get("day") or "") < today.isoformat():
                older.append(dict(short=short(s["vendor"]), n=len(s.get("items") or []), day=dmy(s["day"]), late=bool(s.get("late"))))
    except Exception as e:                                     # noqa: BLE001
        log("older", e)
    return dict(kit=KIT, day=today.isoformat(), ok=ok, locked=locked, rows=rows, older=older,
                n_send=sum(1 for r in rows if r["kind"] in ("wa", "call")), n_open=sum(1 for r in rows if r["kind"] != "sent"))


# ------------------------------------------------------------------ the screen (H = porders_s454, for its shell and words)
def _cnt(n, en):
    return ("%d medicine%s" % (n, "" if n == 1 else "s")) if en else ("%d दवा" % n)


def _pend_text(pend, en):
    if not pend:
        return ""
    n = sum(k for _d, k in pend)
    return " + <b>%d pending (%s)</b>" % (n, esc(", ".join(dmy(d) for d, _k in pend)))


def _word(r, en):
    if not en:
        return r["word"]
    w = r["word"]
    for a, b in (("अभी नहीं गया", "not sent yet"), ("WhatsApp गया", "WhatsApp sent"), ("WhatsApp लाइन में", "WhatsApp waiting for the phone"),
                 ("Call se order", "ordered by call"), ("Bill se order", "closed by the bill")):
        w = w.replace(a, b)
    return w


def row_html(H, r, en):
    P = H.P
    head = '<div class="a">%s — %s%s%s</div>' % (esc(r["short"]), esc(_cnt(r["n"], en)), _pend_text(r["pend"], en),
                                                 '<span class="rbtag">call</span>' if r["kind"] == "call" else "")
    if r["kind"] != "call":
        return '<div class="ln rbd" data-sn="%s" data-kind="%s"><div class="t">%s<div class="s %s">%s</div></div></div>' % (
            esc(r["sn"]), r["kind"], head, r["st"], esc(_word(r, en)))
    inner = []
    nt = H.nums_text(r.get("phone"), r.get("wa"), en)
    if r.get("phone"):
        inner.append('<div class="rbli rbnum"><a href="tel:%s">%s</a></div>' % (esc(H._tel(r["phone"])), esc(nt)))
    elif nt:
        inner.append('<div class="rbli rbnum">%s</div>' % esc(nt))
    for i, (it, q) in enumerate(r["lst"], 1):
        inner.append('<div class="rbli">%d. %s — %s</div>' % (i, esc(it), esc(q)))
    for day, its in r["plist"]:
        inner.append('<div class="rbli p"><b>Pichhle order (%s) ka baaki maal:</b></div>' % esc(dmy(day)))
        for it, q in its:
            inner.append('<div class="rbli p">• %s — %s</div>' % (esc(it), esc(q)))
    fold = '<details class="rblist"><summary>%s</summary>%s</details>' % ("See the list ▾" if en else "List dekho ▾", "".join(inner))
    btn = ('<button class="g" onclick="s454(\'%s/api/s454/ordered\',{sn:%s})">%s</button>' % (P, esc(json.dumps(r["sn"])), "Call done" if en else "Call ho gaya"))
    called = ('<div class="s amb">%s</div>' % esc("Called — order not marked" if en else "Call kiya — order baaki")) if r.get("called") else ""
    return '<div class="ln rbd" data-sn="%s" data-kind="call"><div class="t">%s%s%s</div><div class="two">%s</div></div>' % (esc(r["sn"]), head, called, fold, btn)


def body_html(H, con, en, m):
    """The screen's body (after the shell's message box): S778's flash and S941's returns as before, then this screen."""
    P, OS = H.P, H.OS
    h = ["<style>%s</style>" % CSS]
    try:
        from flask import request                              # noqa: PLC0415
        S = H._s778()
        h.append("<style>%s</style>%s" % (S.CSS, S.ok_html(en, request.args)))
    except Exception as e:                                     # noqa: BLE001
        log("s778 flash", e)
    try:
        h.append(H._d541().returns_html(con, en) or "")
    except Exception as e:                                     # noqa: BLE001
        log("returns", e)
    if m["ok"]:
        t = ("%s's OK · %s %s ✓" if en else "%s ka OK · %s %s ✓") % (m["ok"]["by"], m["ok"]["day"], m["ok"]["at"])
        h.append('<div class="rbok" id="s1132ok">%s</div>' % esc(t))
    elif m["locked"]:
        h.append('<div class="rbwait" id="s1132wait">%s</div>' % esc("Darpan's OK not yet · WhatsApp locked, calls open" if en else
                                                                    "Darpan ka OK baaki · WhatsApp band, call chalu"))
    nwait = H._s605_waiting(con)
    if nwait:
        h.append('<div class="ok" id="waunlock"><div class="t">%s</div></div>' % esc(H.L(en, "wa_unlock", nwait)))
    for r in m["rows"]:
        h.append(row_html(H, r, en))
    btn = []
    waoff = ""
    if any(r["kind"] == "wa" for r in m["rows"]):
        word = "WhatsApp all" if en else "WhatsApp सब को भेजो"
        alive, why = OS.phone_state(con)
        if m["locked"]:
            btn.append('<button class="big" id="waall" disabled>%s</button>' % esc(word + (" (locked)" if en else " (band)")))
        elif alive:
            btn.append('<a class="big" id="waall" href="%s/s454/order/whatsapp">%s</a>' % (P, esc(word)))
        else:
            btn.append('<button class="big" id="waall" disabled>%s</button>' % esc(word))
            waoff = '<div class="mut" id="waoff">%s</div>' % esc(H._s702_waoff(con, en, why))
    if m["older"] or any(r["kind"] == "sent" for r in m["rows"]):
        btn.append('<a class="big out" id="s1132maal" href="%s/s454/maal">%s</a>' % (P, esc("Goods came — no bill with them" if en else "माल आया — bill साथ नहीं आया")))
    if btn:
        h.append('<div class="rbbtn">%s</div>' % "".join(btn))
    h.append(waoff)
    if m["older"]:
        ol = "".join('<div class="ln rbd"><div class="t"><div class="a">%s — %s</div><div class="s %s">%s %s%s</div></div></div>'
                     % (esc(o["short"]), esc(_cnt(o["n"], en)), "amb" if o["late"] else "", esc("sent" if en else "भेजा"), esc(o["day"]),
                        " · Late" if o["late"] else "") for o in m["older"])
        h.append('<details class="rbold" id="s1132old"><summary>%s · %d ▾</summary>%s</details>'
                 % (esc("Sent earlier — goods not come" if en else "पहले भेजा — माल नहीं आया"), len(m["older"]), ol))
    try:
        oo = OS.open_order(con)
        if m["n_open"] or oo.get("count"):
            fq = H._fresh_q(con)
            h.append('<div class="rblnk"><a id="print" href="%s" data-fresh="1" target="_blank">%s</a><a id="margpdf" href="%s" data-fresh="1" target="_blank">%s</a></div>%s'
                     % (esc(P + "/s454/sheet.pdf?" + fq), esc(H.L(en, "print")), esc(P + "/s454/marg.pdf?" + fq), esc(H.L(en, "margpdf")), H.FRESH_JS))
    except Exception as e:                                     # noqa: BLE001
        log("print links", e)
    if not m["rows"] and not m["older"]:
        h.append('<div class="ok"><div class="t">%s</div></div>' % esc(H.L(en, "done")))
    return "".join(h)


def page(H, u, con, login):
    """The whole screen through porders_s454's shell (its CSS, its s454() and the shared login's who-script); None when it does not apply."""
    if not applies(con):
        return None
    en = bool(u.get("_en"))
    m = model(con)
    return H.shell(con, u, "Today's orders" if en else "आज के ऑर्डर", body_html(H, con, en, m), back=H.P, login=login)
