#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_call.py -- S1483_LAB_PATIENT_CARD (NK Pathology, session 740, 19-Dec-2026; D1551): the call buttons. He and Dr Bhawna call Sukhveer and reception from the foot of their lab pages;
reception and the lab call Dr Bhawna from theirs. The phone's own dialler opens with the number filled in.

  /finance/lab/calls      the three numbers, typed by him once (finance settings lab.call.*). A button is there only when its number is. A number is written on no other page and in no log.
S1493 (his 16:43, 19-Dec): NK Pathology's WhatsApp beside them, for Dr Bhawna and him, on her home too. A link can open the chat with the lab, not ring by itself: the call is the phone sign at the
top of that chat. Its number is the lab's printed one (lab.phone.shown) unless another is typed on the same page (lab.call.whatsapp).
"""
import re

from flask import jsonify, request

import lab_bhawna_pages as B
import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_staff as LS

KIT = "S1483_LAB_PATIENT_CARD"
PAGE, DO = "/finance/lab/calls", "/finance/lab/calls/do"
WHO = (("sukhveer", "Sukhveer"), ("reception", "Reception"), ("bhawna", "Dr Bhawna"))
STAFF_PAGES = (W.R, W.R + "/reports", W.LAB, "/finance/lab/subah")
PHONE = ("<svg aria-hidden='true' style='flex:none' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'><path d='M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6"
         "A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z'/></svg>")


def number(k):
    n = re.sub(r"\D", "", "%s" % (LS.setting("lab.call." + k, "") or ""))[-10:]
    return n if len(n) == 10 else ""


CHAT = ("<svg aria-hidden='true' style='flex:none' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'><path d='M21 11.5a8.5 8.5 0 0 1-12.6 7.4L3 21l2.1-5.4A8.5 8.5 0 1 1 21 11.5z'/></svg>")
A_CSS = ("flex:1 1 auto;min-width:0;min-height:44px;border-radius:9px;border:1px solid #7FB394;color:%s;background:%s;display:flex;align-items:center;justify-content:center;gap:6px;padding:0 5px;font-size:clamp(13px,3.9vw,15px);font-weight:700;white-space:nowrap;text-decoration:none")


def wa_number():
    n = re.sub(r"\D", "", "%s" % (LS.setting("lab.call.whatsapp", "") or LS.setting("lab.phone.shown", "") or ""))[-10:]
    return n if re.fullmatch(r"[6-9]\d{9}", n) else ""


def wa():
    """The button to the lab's WhatsApp: the app itself on a phone, the web page elsewhere."""
    n = wa_number()
    return ("<a href='https://wa.me/91%s' target='_blank' rel='noopener' aria-label='WhatsApp NK Pathology' onclick=\"if(/Android|iPhone|iPad/i.test(navigator.userAgent)){location.href='whatsapp://send?phone=91%s';return false}\" style='%s'>%sWhatsApp</a>" % (
        n, n, A_CSS % ("#fff", "#1B5E38"), CHAT)) if n else ""


def home_bar():
    """For Dr Bhawna's home: the same row, on a phone always in reach."""
    return bar(("sukhveer", "reception"), True, wa())


def bar(keys, foot=False, more=""):
    """The row of call buttons; '' when no number is there."""
    xs = [(dict(WHO)[k], number(k)) for k in keys]
    b = "".join("<a href='tel:+91%s' aria-label='Call %s' style='%s'>%s%s</a>" % (n, LK.esc(t), A_CSS % ("#1B5E38", "#DDEFE4"), PHONE, LK.esc(t)) for t, n in xs if n) + more
    return "<div class='callbar' style='%sbackground:#fff;border-top:1px solid #A9BAB3;padding:7px 8px;display:flex;gap:8px'>%s</div>" % ("position:sticky;bottom:0;z-index:4;margin:0 auto;max-width:520px;" if foot else "margin:14px auto 0;max-width:640px;", b) if b else ""


def after(resp):
    """The bar at the foot: of his and Dr Bhawna's pages, and of reception's and the lab's."""
    try:
        p = request.path
        hers = p == B.BASE or p.startswith(B.BASE + "/")
        if not (hers or p in STAFF_PAGES) or resp.status_code != 200 or (resp.mimetype or "") != "text/html":
            return resp
        u = LS.user()
        if not u or (hers and not W.may_desk(u)):
            return resp
        h = bar(("sukhveer", "reception") if hers else ("bhawna",), hers, wa() if hers else "")
        t = resp.get_data(as_text=True)
        i = t.rfind("</main>") if hers else t.rfind("</body>")
        if h and i >= 0 and "class='callbar'" not in t:
            i += 7 if hers else 0
            resp.set_data(t[:i] + h + t[i:])
    except Exception:                                                      # noqa: BLE001 -- the page as it was
        pass
    return resp


def page():
    u = LS.user()
    if not LS.is_owner(u):
        return B.page("Call numbers", B.head("Call numbers"), B.none("This page is not for this login."), 403)
    box = "".join("<label class='lbl3'>%s<input class='bi' id='n_%s' inputmode='tel' autocomplete='off' maxlength='16' value='%s' placeholder='10-digit mobile' style='width:100%%;margin-top:3px'></label>" % (LK.esc(t), k, number(k)) for k, t in WHO)
    box += "<label class='lbl3'>NK Pathology WhatsApp<input class='bi' id='n_whatsapp' inputmode='tel' autocomplete='off' maxlength='16' value='%s' placeholder='10-digit mobile' style='width:100%%;margin-top:3px'></label>" % wa_number()
    js = "<script>function numsave(b){var v={};['sukhveer','reception','bhawna','whatsapp'].forEach(function(k){v[k]=document.getElementById('n_'+k).value});jpost({n:v},b,function(){alert('Saved.');location.reload()},'%s')}</script>" % DO
    r = B.page("Call numbers", B.head("Call numbers"), "<div class='cr' style='gap:12px'>%s<button type='button' class='kbt go' onclick='numsave(this)'>Save</button>"
               "<div class='sm3'>You and Dr Bhawna get buttons to call Sukhveer and reception, and one to the lab's WhatsApp: it opens the chat, and the phone sign at its top rings the lab. Reception and the lab get one to call Dr Bhawna. An empty box means no button.</div></div>" % box)
    r.set_data(r.get_data(as_text=True).replace("</body>", js + "</body>", 1))
    r.headers["Cache-Control"] = "no-store"
    return r


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict) or not isinstance(j.get("n"), dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LS.is_owner(u):
        return jsonify(ok=False, error="Only Dr Manoj can do this."), 403
    new = {}
    for k, t in WHO + ((("whatsapp", "NK Pathology WhatsApp"),) if "whatsapp" in j["n"] else ()):
        raw = re.sub(r"\D", "", "%s" % (j["n"].get(k) or ""))
        n = raw[-10:] if len(raw) in (10, 11, 12) else raw
        if raw and not re.fullmatch(r"[6-9]\d{9}", n):
            return jsonify(ok=False, error="%s: please write the 10-digit mobile number." % t), 400
        new[k] = n
    con = LS._fin()
    if con is None:
        return jsonify(ok=False, error="The settings could not be opened just now."), 503
    for k, n in new.items():                                               # not through lab_answer: a number is kept in one place only
        con.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ("lab.call." + k, n, "S1483 (NK Pathology)"))
    con.commit()
    return jsonify(ok=True)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_owner."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    import lab_owner as O                                                  # noqa: PLC0415
    if not any(x[1] == PAGE for x in O.TOOLS):
        O.TOOLS = O.TOOLS + (("Call numbers", PAGE, ""),)
    bp.add_url_rule(PAGE, "s1483_calls", page)
    bp.add_url_rule(DO, "s1483_calls_do", do, methods=["POST"])
    bp.after_request(after)
    assert J is not None
    return bp
