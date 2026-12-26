#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_labno.py -- S1679_LAB_NO_FROM_LABMATE (NK Pathology, session 790, 26-Dec-2026, his 18:40). NK PATHOLOGY'S FILE.

WHAT HAPPENED, 26-Dec (read from his login 18:35): Ranjit took a Dr Bhatia sample (slip 7532, Rs 700 UPI) at 12:57. Labmate gave that
patient Lab No. 9 at 15:06 (its Req. No. box left empty). At 16:16 reception saved slip 7532 with the form's own 'last + 1' -- Lab No. 11.
So Labmate's No. 9 read 'not entered at reception' and reception's No. 11 'Labmate में अभी नहीं', while Labmate stood at No. 10. The
server already knew Ranjit's entry was Labmate's No. 9 (lab_collect.bill_links) -- the form never used it.

HIS WORD 18:40: "Should the form fill in the Lab No. that Labmate already gave a collected sample, and warn when a different number is
typed? YES".

  THE FILL   reception's form asks, as the slip or the IPD is typed (and at once when the page opens with them filled), which Labmate bill
             of that day this patient already is: the collector's entry joined to a bill, a bill whose Req. No. is the slip, a DTH indoor
             bill of the IPD -- only bills no live reception entry claims. One bill: its Lab No. goes in the box (unless reception has
             typed a Lab No. itself) with a line saying so; two or more (an IPD's second sample): their numbers are named.
             The same line says when the slip is already on another live entry ('पहले Lab No. 11 हटाएँ').
  THE ASK    a Save whose Lab No. is not one of those bills' is answered once 'Labmate में ये मरीज़ Lab No. 9 है ...' (the page's own
             warning box); a second press saves it as typed (the house rule of the page's other warnings), and lab_event 'labno_other'
             records that it was saved against Labmate's number.

  THE REFUSAL SEEN   his 18:43: reception tapped 'हटाएँ' then 'पक्का हटाएँ?' on Lab No. 11 and nothing happened, even after a refresh.
             The Save door refused it (lab_journey.cancel_sample: another login's entry, or past 24 hours) and the page wrote the words into
             the error box at the TOP of the page, beside the form -- out of sight of the card. On reception's page every button's refusal
             is now also written under the button itself.

  GET  /finance/lab/labno?day=&kind=&slip=&ipd=&pe=     {ok, lab: [..], words, slip_on}   reception's logins only; reads lab.db only.

Switch: /root/labdata/_off/LABNO_OFF (the form and the Save exactly as before). lab_journey_web.py, lab_collect.py, lab_journey.py and
Labmate are NOT changed; mounted by lab_door.py (one MOUNTS line, after S1666). No doctor check built here (D1659).
"""
import json
import os
import re
import sys

import lab_journey as J
import lab_staff as LS

KIT = "S1679_LAB_NO_FROM_LABMATE"
OFF = os.path.join(J.LAB_HOME, "_off", "LABNO_OFF")
DOOR = "/finance/lab/labno"
SAVE_RE = re.compile(r"\{a:'save',(?:pe:(\d+),)?kind:'([a-z_]+)',day:'(\d{4}-\d{2}-\d{2})'")


def off():
    return os.path.exists(OFF)


def esc(s):
    return ("%s" % ("" if s is None else s)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(
        "'", "&#39;").replace('"', "&quot;")


def _W():
    import lab_journey_web as W                                            # noqa: PLC0415
    return W


def _LC():
    import lab_collect as LC                                               # noqa: PLC0415
    return LC


def _row_bills(c, r):
    """The Labmate bill a collector's entry is: the one lab_collect joined it to, else -- a centre's slip Labmate did not carry in Req.
    No -- the one unclaimed self-paying bill of its centre and amount (lab_collect.by_referrer, the joiner's own rule), else none."""
    if r.get("bkey"):
        return {r["bkey"]}
    if r.get("kind") != "centre" or not J.has(c, "bills"):
        return set()
    import datetime as dt                                                  # noqa: PLC0415
    hi = (dt.date.fromisoformat(r["day"]) + dt.timedelta(days=2)).isoformat() + " 99"
    found = _LC().by_referrer(c, r, hi, J.cols(c, "bills"))
    return {J.bkey(found[0][0], found[0][1])} if len(found) == 1 else set()


def _claimed(c):
    """Bill keys a live reception entry already holds."""
    if not (J.has(c, "lab_match") and J.has(c, "lab_sample")):
        return set()
    return set(r[0] for r in c.execute("SELECT m.bkey FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE s.cancelled_at IS NULL"
                                       " AND m.bkey IS NOT NULL"))


def expected(c, day, kind, slip=None, ipd=None, pe=None):
    """Labmate's bills of `day` this entry already is, that no live reception entry claims: [{lab_no, bkey}] in Lab No. order."""
    if kind not in J.KINDS or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day or ""):
        return []
    slip, ipd = J.norm_num(slip) or "", J.norm_num(ipd) or ""
    bills = {}
    for k, bl in J.day_bills(c, day).items():
        for b in bl:
            if not J.is_test_bill(b):
                bills[b["key"]] = (k, b)
    if not bills:
        return []
    keys = set()
    indoor = kind in J.DTH_INDOOR
    rows = []
    if J.has(c, "lab_collect"):
        LC = _LC()
        if pe:
            rows += LC.rows(c, "id=? AND cancelled_at IS NULL", (J.as_int(pe),))
        if slip and not indoor:                                            # a bill a live entry already holds is taken out below
            rows += LC.rows(c, "slip_no=? AND cancelled_at IS NULL AND kind<>'home' AND day>=date(?, '-2 day')", (slip, day))
        if ipd and indoor:
            rows += LC.rows(c, "ipd_no=? AND cancelled_at IS NULL AND day>=date(?, '-2 day')", (ipd, day))
        for r in rows:
            keys |= _row_bills(c, r)
    if slip and not indoor:
        keys |= set(k for k, (_n, b) in bills.items() if (b.get("req") or "") == slip)
    if ipd and indoor:
        keys |= set(k for k, (_n, b) in bills.items() if (J.norm_num(b.get("ipd_no")) or J.ipd_of(b.get("oth_refno")) or "") == ipd)
    keys = (keys & set(bills)) - _claimed(c)
    out = [{"lab_no": bills[k][0], "bkey": k} for k in keys]
    out.sort(key=lambda x: J.as_int(x["lab_no"]) or 0)
    return out


def slip_on(c, day, slip, lab):
    """The Lab No. of a live entry (the last 60 days) that already holds this slip, other than `lab` -- or ''."""
    slip = J.norm_num(slip) or ""
    if not slip or not J.has(c, "lab_sample"):
        return ""
    r = c.execute("SELECT lab_no, day FROM lab_sample WHERE slip_no=? AND cancelled_at IS NULL AND day>=date(?, '-60 day') ORDER BY id DESC",
                  (slip, day)).fetchone()
    if r and "%s" % r[0] != "%s" % (lab or ""):
        return "%s" % r[0] if r[1] == day else "%s (%s)" % (r[0], J.dm(r[1]))
    return ""


def words(ex, so):
    if not ex and not so:
        return ""
    w = []
    if len(ex) == 1:
        w.append("Labmate में ये मरीज़ Lab No. %s है — वही भर दिया।" % ex[0]["lab_no"])
    elif ex:
        w.append("Labmate में इसके Lab No. %s हैं — सही वाला लिखें।" % ", ".join("%s" % x["lab_no"] for x in ex))
    if so:
        w.append("ये स्लिप अभी Lab No. %s पर लिखी है — पहले उसे हटाएँ।" % so)
    return " ".join(w)


# ---------------------------------------------------------------------------------------------------- the door
def door():
    from flask import jsonify, request                                     # noqa: PLC0415
    u = LS.user()
    if off() or not _W().may_rec(u):
        return jsonify({"ok": False}), 403
    a = request.args
    c = J.con()
    try:
        day, kind = a.get("day") or J.today(), a.get("kind") or ""
        ex = expected(c, day, kind, a.get("slip"), a.get("ipd"), a.get("pe"))
        so = slip_on(c, day, a.get("slip"), "") if kind in ("lab", "dth_opd") else ""
        return jsonify({"ok": True, "lab": [x["lab_no"] for x in ex], "slip_on": so, "words": words(ex, so)})
    finally:
        c.close()


JS = r"""<script>/*s1679*/(function(){var P=%s,typed=0;
function el(i){return document.getElementById(i)}
function line(){var e=el('s1679');if(!e){var l=el('lab');if(!l||!l.parentNode)return null;e=document.createElement('div');e.id='s1679';
e.className='sm2';e.style.cssText='color:#0B5F5F;font-weight:700;padding:4px 0';l.parentNode.appendChild(e)}return e}
function ask(){var s=el('slip'),i=el('ipd');var q='?day='+P.day+'&kind='+P.kind+(P.pe?'&pe='+P.pe:'')+(s&&s.value?'&slip='+encodeURIComponent(s.value):'')+
(i&&i.value?'&ipd='+encodeURIComponent(i.value):'');if(!P.pe&&!(s&&s.value)&&!(i&&i.value)){var e0=el('s1679');if(e0)e0.textContent='';return}
fetch('%s'+q,{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){if(!j||!j.ok)return;var e=line();if(!e)return;
var l=el('lab');if(j.lab&&j.lab.length==1&&l&&!typed){l.value=j.lab[0]}e.textContent=j.words||''}).catch(function(){})}
var l=el('lab');if(l){l.addEventListener('input',function(){typed=1})}
['slip','ipd'].forEach(function(i){var x=el(i);if(x){x.addEventListener('change',ask);x.addEventListener('blur',ask)}});ask()})()</script>"""


NEAR = r"""<script>/*s1679b*/(function(){if(typeof window.jpost!=='function')return;
function near(el,m){if(!el||!el.parentNode)return;var f=el.closest?el.closest('.cd'):null;if(f&&f.querySelector('#err'))return;
var d=el.parentNode.querySelector('.s1679e');if(!d){d=document.createElement('div');d.className='err s1679e';d.style.cssText='display:block;flex:1 1 100%%;margin-top:6px';
el.parentNode.insertBefore(d,el.nextSibling)}d.textContent=m}
window.jpost=function(body,el,cb){if(el){el.disabled=true;}
fetch('%s',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json()}).then(function(j){
if(j.ok){if(cb){cb(j)}else if(j.go){location.href=j.go}else{location.reload()}}
else if(j.warn){var w=document.getElementById('warn');if(w){w.style.display='block';w.textContent=j.warn;}window._confirm=1;near(el,j.warn);if(el){el.disabled=false;el.textContent='Save दोबारा';}}
else{var m=j.error||'नहीं हुआ';var e=document.getElementById('err');if(e){e.style.display='block';e.textContent=m;}near(el,m);if(el){el.disabled=false;}}})
.catch(function(){near(el,'नेट नहीं है — फिर से कीजिए');if(el){el.disabled=false;}});}})()</script>"""


# ---------------------------------------------------------------------------------------------------- the page and the Save
def _html(r):
    try:
        if getattr(r, "mimetype", "") == "text/html" and getattr(r, "status_code", 200) == 200:
            return r.get_data(as_text=True)
    except Exception:                                                      # noqa: BLE001
        pass
    return None


def _w_samples(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            if off() or not _W().may_rec(LS.user()):
                return r
            h = _html(r)
            m = SAVE_RE.search(h or "")
            if h is None or m is None or "id='lab'" not in h:
                return r
            P = {"day": m.group(3), "kind": m.group(2), "pe": int(m.group(1)) if m.group(1) else None}
            js = JS % (json.dumps(P), DOOR) + NEAR % _W().API
            r.set_data(h.replace("</body>", js + "</body>", 1) if "</body>" in h else h + js)
        except Exception as ex:                                            # noqa: BLE001 -- the page as it was, and said
            print("lab_labno: reception's page %s" % repr(ex)[:200], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_api(fn):
    def w(*a, **k):
        from flask import jsonify, request                                 # noqa: PLC0415
        j = request.get_json(silent=True)
        if off() or not isinstance(j, dict) or j.get("a") != "save" or j.get("bk"):
            return fn(*a, **k)
        ex, lab = [], J.norm_num(j.get("lab")) or ""
        try:
            c = J.con()
            try:
                ex = expected(c, str(j.get("day") or ""), str(j.get("kind") or ""), j.get("slip"), j.get("ipd"), j.get("pe"))
            finally:
                c.close()
        except Exception as e:                                             # noqa: BLE001 -- the Save as ever
            print("lab_labno: the check %s" % repr(e)[:160], file=sys.stderr)
            ex = []
        other = bool(ex) and lab not in ["%s" % x["lab_no"] for x in ex]
        if other and not j.get("confirm"):
            nos = ", ".join("%s" % x["lab_no"] for x in ex)
            return jsonify({"ok": False, "warn": "Labmate में ये मरीज़ Lab No. %s है, %s नहीं। Lab No. %s लिखकर Save करें — या %s ही सही है "
                            "तो Save फिर दबाएँ।" % (nos, lab or "—", ex[0]["lab_no"] if len(ex) == 1 else nos, lab or "—")})
        resp = fn(*a, **k)
        if other:
            try:
                rr = resp[0] if isinstance(resp, tuple) else resp
                d = rr.get_json(silent=True) if hasattr(rr, "get_json") else None
                if d and d.get("ok") and d.get("id"):
                    c = J.con()
                    try:
                        J.add_event(c, "labno_other", LS.user(), int(d["id"]), value=json.dumps(
                            {"typed": lab, "labmate": [x["lab_no"] for x in ex]}, ensure_ascii=False))
                        c.commit()
                    finally:
                        c.close()
            except Exception as e:                                         # noqa: BLE001
                print("lab_labno: the record %s" % repr(e)[:160], file=sys.stderr)
        return resp
    w.__name__ = getattr(fn, "__name__", "w")
    return w


WRAPS = {}


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        tail = ep.rsplit(".", 1)[-1]
        w = {"s1282_samples": _w_samples, "s1282_api": _w_api}.get(tail)
        if w is not None and not getattr(fn, "_s1679", False):
            vf[ep] = w(fn)
            vf[ep]._s1679 = True
            WRAPS[tail] = True


def _hold(old):
    """lab_collect.centre_hold (S1619) keeps a centre's slip saved on reception's form as 'on its way' when Labmate has no bill of that
    slip. When Labmate already HAS this patient's bill (the slip's collector entry joined to it, or its centre and amount), the entry is
    that bill's: saved as ever, not held (26-Dec: Lab No. 9 of slip 7532 would have been held)."""
    def hold(j, u):
        try:
            if not off() and str(j.get("kind") or "") == "lab" and not j.get("pe") and not j.get("bk"):
                c = J.con()
                try:
                    if expected(c, str(j.get("day") or ""), "lab", j.get("slip")):
                        return None
                finally:
                    c.close()
        except Exception as ex:                                            # noqa: BLE001 -- the rule as before
            print("lab_labno: the hold %s" % repr(ex)[:160], file=sys.stderr)
        return old(j, u)
    hold._s1679 = True
    return hold


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py after lab_missed_tap (S1666)."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    LC = _LC()
    if hasattr(LC, "centre_hold") and not getattr(LC.centre_hold, "_s1679", False):
        LC.centre_hold = _hold(LC.centre_hold)
    bp.add_url_rule(DOOR, "s1679_labno", door)
    bp.record(_wrap)
    return bp
