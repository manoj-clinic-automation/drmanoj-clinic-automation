#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_journey_web.py -- the pages of install 1 of the NK lab journey (NK Pathology, session 692, 13-Dec-2026).
NK PATHOLOGY'S FILE. Three kits, one install (A-D265), drawn from the owner's mock-up v6 (46e4jNkwzZgwp2d2vVcKPW):

  S1282_LAB_JOURNEY_RECEPTION  /finance/lab/r            Samples: Lab / Centre | DTH (OPD . IPD paid . Ayushman . TPA),
                                                          Lab No. suggested, the slip's origin on screen, cash + UPI +
                                                          balance, Urgent with an indicative time; every row the report's
                                                          status; "सही करें"
                               /finance/lab/r/reports    Reports: hand-over by name, balance rules, staff accounts
                               /finance/lab/r/books      Slip books: first number -> the app names the book; find a slip
  S1283_LAB_JOURNEY_LAB        /finance/lab/pending      the lab's list by due time; छपी नहीं / छपी ✓; OK / Not OK;
                                                          the report tab: "रिसेप्शन को दी" (+ PS)
  S1284_LAB_JOURNEY_DESK       /finance/lab/desk         Dr Bhawna's desk & alerts, the timeline, sign (optional)
                               /finance/lab/desk/ps      the pre-signed sheets: in hand, Issue at 20, spoilt to approve
                               /finance/lab/check        the owner's check (replaces /finance/lab/slips)
                               POST /finance/lab/j/api   every tap (JSON only)

THE SWITCH: the finance setting lab.journey.on. While it is not 1 only the owner opens these pages (a preview) and the
old pages stand exactly as before. While it is 1: /finance/lab/aaya -> /finance/lab/r, /finance/lab/slips ->
/finance/lab/check, and the Lab tile's /finance/lab/subah sends a reception login to /finance/lab/r and Dr Bhawna to
the desk, and shows the lab staff the tab bar (सुबह की लिस्ट · पेंडिंग · रिपोर्ट · डिस्चार्ज).
Logins: reception = lab.reception.logins (default shivani,alisha,shavez); the lab = lab.staff.logins while lab.staff.on
= 1 (lab_staff.is_staff); the desk = lab.desk.logins (default lab.masters.logins, else bhawna); the owner always.
Staff screens Hindi with English field names; patient names as Labmate has them (English); the owner's and Dr
Bhawna's pages English. All data through lab_journey.py; Labmate never written.
"""
import datetime as dt
import json
import os
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_look as LK                                                     # noqa: E402 -- S1408: the one look
import lab_staff as LS                                                     # noqa: E402

KIT = "S1282_S1283_S1284_LAB_JOURNEY_PAGES"   # + S1334 the balance ledger pages + S1336 the backlog page (at the end)
R = "/finance/lab/r"
LAB = "/finance/lab/pending"
DESK = "/finance/lab/desk"
CHECK = "/finance/lab/check"
API = "/finance/lab/j/api"
URGENT_CHIPS = (("CBC", 2), ("LFT", 3), ("KFT", 3), ("Lipid", 3), ("HbA1c", 3), ("TSH", 4), ("Culture", 48))


# ------------------------------------------------------------------------------------------------- mounting
def attach(bp, fin_db_getter):
    """Called by lab_door.py at import time, after lab_staff / lab_reception have put their routes on bp."""
    if LS._fin_db is None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(R, "s1282_samples", samples_page)
    bp.add_url_rule(R + "/reports", "s1282_reports", reports_page)
    bp.add_url_rule(R + "/books", "s1282_books", books_page)
    bp.add_url_rule(LAB, "s1283_pending", lab_page)
    bp.add_url_rule(DESK, "s1284_desk", desk_page)
    bp.add_url_rule(DESK + "/ps", "s1284_ps", ps_page)
    bp.add_url_rule(CHECK, "s1284_check", check_page)
    bp.add_url_rule(API, "s1282_api", api, methods=["POST"])
    bp.record(_wrap_old)
    return bp


def _wrap_old(state):
    """While lab.journey.on = 1: the old reception and check pages lead to the new ones; the morning list gains the tab
    bar. While it is not 1 they are exactly as before."""
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        tail = ep.rsplit(".", 1)[-1]
        if tail == "s1208_aaya":
            vf[ep] = _redirect_when_on(fn, R)
        elif tail == "s1208_slips":
            vf[ep] = _redirect_when_on(fn, CHECK)
        elif tail == "s1198_subah":
            vf[ep] = _subah_when_on(fn)


def _redirect_when_on(fn, to):
    def w(*a, **k):
        if on():
            return Response("", 302, {"Location": to})
        return fn(*a, **k)
    w.__name__ = getattr(fn, "__name__", "w")
    return w


OLD_AAYA_BTN = ("<section><a class='big dark' href='/finance/lab/aaya'>सैंपल आया — स्लिप नं. + लैब नं. ›</a>"
                "</section>")


def _subah_when_on(fn):
    def w(*a, **k):
        if not on() or request.args.get("batch"):
            return fn(*a, **k)
        u = LS.user()
        if not LS.is_owner(u) and not LS.is_staff(u):
            if u in rec_logins():
                return Response("", 302, {"Location": R})
            if u in desk_logins():
                return Response("", 302, {"Location": DESK})
        r = fn(*a, **k)
        try:
            if r.status_code == 200 and LS.is_staff(u):
                h = r.get_data(as_text=True).replace(OLD_AAYA_BTN, "", 1)
                h = h.replace("<div class='bd'>", lab_tabs("subah") + "<div class='bd'>", 1)
                h = h.replace("</style>", CSS + "</style>", 1)
                r.set_data(h)
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


# ---------------------------------------------------------------------------------------------------- who may
def on():
    return str(LS.setting("lab.journey.on", "0")).strip() == "1"


def _set(key, default):
    v = LS.setting(key, "") or default
    return set(w.strip().lower() for w in (v or "").split(",") if w.strip())


def rec_logins():
    return _set("lab.reception.logins", "shivani,alisha,shavez")


def desk_logins():
    return _set("lab.desk.logins", LS.setting("lab.masters.logins", "") or "bhawna")


def may_rec(u):
    return LS.is_owner(u) or (on() and bool(u) and u in rec_logins())


def may_lab(u):
    return LS.is_owner(u) or (on() and LS.is_staff(u))


def may_desk(u):
    return LS.is_owner(u) or (on() and bool(u) and u in desk_logins())


def display(u):
    return LS.who_name(u)


# ------------------------------------------------------------------------------------------------------ shell
CSS = (".tabs{display:flex;gap:4px;padding:8px 10px 0;background:#f4f6f8}.tabs a,.tabs span{flex:1;text-align:center;"
       "padding:9px 4px;border-radius:9px 9px 0 0;background:#e3e8ec;text-decoration:none;color:#1b2430;font-weight:600;"
       "font-size:14px}.tabs a.on{background:#0B5F5F;color:#fff}.tabs span.off{color:#9aa5ae;background:#eef1f3}"
       ".seg{display:flex;gap:6px}.seg a{flex:1;text-align:center;padding:9px;border-radius:9px;border:2px solid #0B5F5F;"
       "color:#0B5F5F;text-decoration:none;font-weight:700}.seg a.on{background:#0B5F5F;color:#fff}"
       ".tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.tiles a{text-align:center;padding:10px 2px;"
       "border-radius:9px;border:1px solid #c9d2da;background:#fff;text-decoration:none;color:#1b2430;font-weight:600;"
       "font-size:14px}.tiles a.on{border:2px solid #0B5F5F;background:#e8f3f3;color:#0B5F5F}"
       ".lbl{font-size:13px;color:#56636f;font-weight:600}.hint{font-size:12px;color:#56636f}"
       ".org{font-size:13px;color:#0B5F5F;font-weight:600;min-height:18px}.org.bad{color:#a12626}"
       ".chip{border-radius:10px;padding:2px 8px;font-size:13px;font-weight:700;display:inline-block;white-space:nowrap}"
       ".c-lab{background:#f1ece4;color:#7a5a2e}.c-late{background:#fdeeee;color:#a12626}.c-printed{background:#fff4dc;"
       "color:#8a5a00}.c-at_rec{background:#e6eefb;color:#1d4f91}.c-given{background:#e3f2ec;color:#1f6b45}"
       ".red{background:#d64545;color:#fff}.grn{background:#2e8b57;color:#fff}.amb{background:#fff4dc;color:#8a5a00}"
       ".urg{background:#d64545;color:#fff;border-radius:6px;padding:0 6px;font-size:12px;font-weight:700}"
       ".edge{border-left:5px solid #d64545}.edge2{border-left:5px solid #b7791f}.okedge{border-left:5px solid #2e8b57}"
       ".warn{background:#fff4dc;border:1px solid #e7c98a;color:#8a5a00;border-radius:8px;padding:8px;font-size:14px}"
       ".x{height:34px;border:1px solid #c9d2da;background:#fff;border-radius:8px;padding:0 10px;font-size:13px;"
       "cursor:pointer}.sm2{font-size:12px}.right{margin-left:auto;text-align:right}.late{color:#a12626;font-weight:700}"
       ".pay{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px}.pay input{width:100%}"
       ".names{display:flex;flex-wrap:wrap;gap:6px}.names button{min-width:80px}")
JS = r"""
function jpost(body,el,cb){if(el){el.disabled=true;}
 fetch('%API%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
  body:JSON.stringify(body)}).then(function(r){return r.json()}).then(function(j){
  if(j.ok){if(cb){cb(j)}else if(j.go){location.href=j.go}else{location.reload()}}
  else if(j.warn){var w=document.getElementById('warn');if(w){w.style.display='block';w.textContent=j.warn;}
   window._confirm=1;if(el){el.disabled=false;el.textContent='Save दोबारा';}}
  else{var e=document.getElementById('err');if(e){e.style.display='block';e.textContent=j.error||'नहीं हुआ';}
   else{alert(j.error||'नहीं हुआ');}if(el){el.disabled=false;}}})
 .catch(function(){alert('नेट नहीं है — फिर से कीजिए');if(el){el.disabled=false;}});}
function v(id){var e=document.getElementById(id);return e?e.value.trim():''}
function show(id,on){var e=document.getElementById(id);if(e){e.style.display=on?'block':'none';}}
"""


def shell(title, body, code=200, lang="hi"):
    r = LS.shell(title, body, code, lang)
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1)
               .replace("</script>", JS.replace("%API%", API) + "</script>", 1))
    return r


def closed(title):
    return shell("NK Pathology", LS.header(title) + "<div class='bd'><div class='err'>ये पेज अभी आपके लिए चालू नहीं है।"
                 "</div></div>", 403)


def broken(title, ex):
    return shell("NK Pathology", LS.header(title) + "<div class='bd'><div class='err'>लैब का डेटा अभी नहीं मिला (%s)"
                 "</div></div>" % LS.esc(type(ex).__name__), 503)


def preview_note(u):
    if on() or not LS.is_owner(u):
        return ""
    return ("<div class='warn'>Preview — the journey is OFF (finance setting lab.journey.on). Staff still see the old "
            "pages; only you see this one.</div>")


def esc(x):
    return LS.esc(x)


def _days():
    t = J.today()
    return t, (dt.date.fromisoformat(t) - dt.timedelta(days=1)).isoformat()


# ================================================================================================ S1282 reception
def rec_tabs(active, n_rep=None):
    a = [("samples", R, "Samples"), ("reports", R + "/reports", "Reports%s" % ((" %d" % n_rep) if n_rep else "")),
         ("books", R + "/books", "Slip books")]
    return ("<div class='tabs'>%s<span class='off' title='next step'>Estimate</span></div>"
            % "".join("<a class='%s' href='%s'>%s</a>" % ("on" if k == active else "", h, w) for k, h, w in a))


def rec_head(u, sub_day=None, title=""):
    d = J.now()
    return LS.header(title or "Reception", "%s · %s" % (J.dm(sub_day or d.date().isoformat()), esc(display(u)))) + LK.banner()


def _origin_line(d):
    s = d["sample"]
    if not s:
        return "%s" % esc(d["origin"])
    if s["kind"] in J.DTH_INDOOR:
        return "%s" % J.KIND_EN[s["kind"]]
    return esc(d["origin"])


def _row_rec(d, c=None):
    s, st = d["sample"], d["status"]
    num = "Labmate में अभी नहीं" if s and not d["bill"] else ("Slip %s" % s["slip_no"]) if s and s["slip_no"] else (("IPD %s" % s["ipd_no"]) if s and s["ipd_no"] else
                                                                 "रिसेप्शन पर नहीं लिखा")
    if s and s.get("receipt_no"):
        num += " · R-%s" % s["receipt_no"]
    pay = ""
    if s and s["kind"] == "lab":
        pay = " + ".join("%s %s" % (J.inr(s[k]), n) for k, n in (("cash", "Cash"), ("upi", "UPI"), ("balance", "Balance"))
                         if s[k])
    third = " · ".join(x for x in (_origin_line(d) if d["origin"] != "Lab" else "", esc(num), esc(pay),
                                esc(LK.doc((d["bill"] or {}).get("refby"))), esc(st[2]) if st[2] else "") if x)
    below = ""
    if d["state"] == "differs" and s:
        fid = "fx%d" % s["id"]
        field = "ipd" if s["kind"] in J.DTH_INDOOR else "slip"
        below = ("<div class='warn sm2' style='flex:1 1 100%%'>%s</div>%s<span id='%s' style='display:none;flex:1'><span "
                 "class='row'><input class='in' id='%si' inputmode='numeric' placeholder='%s'>%s</span></span>" % (
                     esc(d["finding"]), LK.btn("सही करें", "show('%s',1)" % fid), fid, fid,
                     "IPD no." if field == "ipd" else "Slip no.",
                     LK.btn("Save", "jpost({a:'correct',id:%d,%s:v('%si')},this)" % (s["id"], field, fid), "go")))
    if s and st[0] in ("lab", "late") and d["state"] in ("waiting",):
        below += LK.btn("हटाएँ", "if(this.dataset.s!=='1'){this.dataset.s='1';this.textContent='पक्का हटाएँ?';return;}"
                        "jpost({a:'cancel',id:%d},this)" % s["id"])
    tone = {"late": "R", "printed": "A", "at_rec": "B", "given": "G", "out": "B"}.get(st[0], "N")
    h = LK.row(d["name"], LK.strip_of(d), "\x00", "r" if st[0] == "late" else "",
               (LK.chip("URGENT", "R") if d["urgent"] else "") + LK.chip(st[1], tone) + (pay_chip(c, d) if c is not None else ""), below=below)
    return h.replace("\x00", third)


def _rec_list(c, day, dth_only=False):
    its = [d for d in J.items(c, day) if d["sid"] or d["state"] == "no_entry"]
    if dth_only:
        its = [d for d in its if d["sample"] and d["sample"]["kind"] != "lab"]
    its.sort(key=lambda d: -(J.as_int(d["lab_no"]) or 0))
    return its


def samples_page():
    u = LS.user()
    if not may_rec(u):
        return closed("Reception — Lab")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Reception — Lab", ex)
    try:
        t, y = _days()
        day = y if request.args.get("din") == "kal" else t
        k = "dth" if request.args.get("k") == "dth" else "lab"
        sub = request.args.get("t") if request.args.get("t") in ("opd", "ipd", "ayushman", "tpa") else "opd"
        last = J.last_lab_no(c, day)
        with_us = _with_us(c)
        n_rep = len(_to_give(c, with_us))
        old = [d for d in with_us if d["day"] != day and (k == "lab" or is_dth(d))]
        seg = ("<div class='seg'><a class='%s' href='%s%s'>Lab / Centre</a><a class='%s' href='%s?k=dth%s'>DTH</a></div>"
               % ("on" if k == "lab" else "", R, "?din=kal" if day == y else "", "on" if k == "dth" else "", R,
                  "&din=kal" if day == y else ""))
        labno = ("<div><div class='lbl'>Lab No. <span class='hint'>पिछला %d · बदल सकते हैं</span></div><input class='in' "
                 "id='lab' inputmode='numeric' value='%d' style='width:100%%'></div>" % (last, last + 1))
        urg = ("<label class='row' style='font-size:15px'><input type='checkbox' id='urg' style='width:22px;height:22px' "
               "onchange=\"show('ut',this.checked)\"> <b>Urgent</b></label><div id='ut' style='display:none'><div "
               "class='names'>%s</div><div class='org' id='uo'></div></div>"
               % "".join("<button class='bt2' data-h='%s' onclick=\"this.classList.toggle('on');urgT()\">%s</button>"
                         % (h, n) for n, h in URGENT_CHIPS))
        if k == "lab":
            form = ("%s<div><div class='lbl'>Booking slip no.</div><input class='in' id='slip' inputmode='numeric' "
                    "style='width:100%%' oninput='org()'><div class='org' id='og'></div></div><div class='pay'><div>"
                    "<div class='lbl'>Cash ₹</div><input class='in' id='cash' inputmode='numeric' oninput='tot()'></div>"
                    "<div><div class='lbl'>UPI ₹</div><input class='in' id='upi' inputmode='numeric' oninput='tot()'>"
                    "</div><div><div class='lbl'>Balance ₹</div><input class='in' id='bal' inputmode='numeric' "
                    "oninput='tot()'></div></div><div class='org' id='tt'></div>%s" % (labno, urg))
            body = "{a:'save',kind:'lab',day:'%s',lab:v('lab'),slip:v('slip'),cash:v('cash'),upi:v('upi'),balance:v('bal')" % day
        else:
            tiles = "".join("<a class='%s' href='%s?k=dth&t=%s%s'>%s</a>" % (
                "on" if sub == x else "", R, x, "&din=kal" if day == y else "", w) for x, w in (
                ("opd", "OPD"), ("ipd", "IPD paid"), ("ayushman", "Ayushman"), ("tpa", "TPA")))
            if sub == "opd":
                form = ("<div class='tiles'>%s</div>%s<div><div class='lbl'>Booking slip no. <span class='hint'>DTH OPD "
                        "(7700–7799)</span></div><input class='in' id='slip' inputmode='numeric' style='width:100%%' "
                        "oninput='org()'><div class='org' id='og'></div></div><div><div class='lbl'>Receipt no. (R-)"
                        "</div><input class='in' id='rc' inputmode='numeric' style='width:100%%'></div>%s"
                        % (tiles, labno, urg))
                body = "{a:'save',kind:'dth_opd',day:'%s',lab:v('lab'),slip:v('slip'),receipt:v('rc')" % day
            else:
                form = ("<div class='tiles'>%s</div>%s<div><div class='lbl'>IPD no.</div><input class='in' id='ipd' "
                        "inputmode='numeric' style='width:100%%'></div><div><div class='lbl'>Booking slip no. <span "
                        "class='hint'>सिर्फ़ OPD में</span></div><input class='in' disabled style='width:100%%;"
                        "background:#eef1f3'></div>%s" % (tiles, labno, urg))
                body = "{a:'save',kind:'dth_%s',day:'%s',lab:v('lab'),ipd:v('ipd')" % (sub, day)
        body += (",urgent:(document.getElementById('urg')||{}).checked?1:0,tests:urgN(),confirm:window._confirm||0}")
        books_js = json.dumps([[a, z, en] for a, z, en, _hi, _t in J.FAMILIES] +
                              [[b["first_no"], b["last_no"], b["family"]] for b in J.books(c)], ensure_ascii=False)
        script = ("<script>var BK=%s;function org(){var n=parseInt(v('slip'),10),o=document.getElementById('og');"
                  "if(!o)return;if(!n){o.textContent='';return;}var f=null;for(var i=BK.length-1;i>=0;i--){if(n>=BK[i][0]"
                  "&&n<=BK[i][1]){f=BK[i];break;}}o.className='org'+(f?'':' bad');o.textContent=f?('स्लिप '+n+' → '+f[2]+"
                  "' ('+f[0]+'–'+f[1]+') सही ✓'):'ये नंबर किसी स्लिप बुक में नहीं';}function tot(){var s=0;['cash','upi',"
                  "'bal'].forEach(function(i){s+=parseFloat(v(i)||0)||0});var t=document.getElementById('tt');if(t)"
                  "{t.textContent=s?('= ₹'+s.toLocaleString('en-IN')):'';}}function urgN(){var o=[];var b=document."
                  "querySelectorAll('#ut .on');for(var i=0;i<b.length;i++){o.push(b[i].textContent)}return o.join(', ')}"
                  "function urgT(){var h=0;var b=document.querySelectorAll('#ut .on');for(var i=0;i<b.length;i++){h="
                  "Math.max(h,parseFloat(b[i].getAttribute('data-h')))}var o=document.getElementById('uo');if(!h){"
                  "o.textContent='';return;}var m=Math.round(h*60/2);var d=new Date(Date.now()+m*60000);var hh=('0'+"
                  "d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);o.textContent='~'+(m>=60?(Math.floor(m/60)"
                  "+' घं '+(m%%60?m%%60+' मि':'')):(m+' मि'))+' → '+hh+' बताएँ (+30 मि रखें)';}</script>"
                  % books_js)
        card = ("<section><div class='cd'>%s%s<div class='warn' id='warn' style='display:none'></div><div class='err' "
                "id='err' style='display:none'></div><button class='big dark' onclick=\"jpost(%s,this)\">Save</button>"
                "</div></section>" % (seg, form, body))
        its = _rec_list(c, day, dth_only=(k == "dth"))
        ttl = ("DTH %s · %d सैंपल — रिपोर्ट कहाँ है" if k == "dth" else "%s · %d — रिपोर्ट कहाँ है") % (
            "आज" if day == t else "कल", len(its))
        rows = LK.box([_row_rec(d, c) for d in its]) if its else "<div class='cd'>अभी कोई एंट्री नहीं।</div>"
        carry = strip = ""
        if old:                                                            # S1418: never out of sight till it is given
            strip = ("<a class='kal' style='margin-bottom:8px' href='#pichhle'><span>पुरानी रिपोर्ट — रिसेप्शन पर %d · अभी नहीं आईं %d"
                     "</span><span>देखें</span></a>" % (len([d for d in old if _here(d)]), len([d for d in old if not _here(d)])))
            carry = ("<div id='pichhle'>%s<div class='msg'><a href='%s/reports#purani'>रिपोर्ट देनी है? Reports खोलें ›</a></div></div>"
                     % (LK.sec("पुरानी रिपोर्ट · %d" % len(old), LK.box([_old_row(d, c) for d in old]), "am"), R))
        other = ("<div class='msg'><a href='%s%s'>%s ›</a></div>" % (
            R, "" if day == y else "?din=kal", "आज की एंट्री" if day == y else "कल की एंट्री"))
        return shell("Reception — NK Pathology", rec_head(u, day) + rec_tabs("samples", n_rep) +
                     "<div class='bd'>%s%s%s%s<section><h2>%s</h2>%s</section>%s</div>%s" % (
                         preview_note(u), strip, card, carry, ttl, rows, other, script))
    finally:
        c.close()


WITH_US_DAYS = 60


def _with_us(c):
    """S1418 (his 16:14, 16-Dec): EVERY report of an earlier day that reception has not handed over -- ready, still in the
    lab, or at Agilus -- the oldest first, as the paper register carries them to the top of the new day. Since the journey
    began, WITH_US_DAYS at most; an older one the backlog page marked 'not given' too."""
    import lab_bhawna as LB                                                # noqa: PLC0415
    t = J.today()
    since = max(LS.setting("lab.journey.since", "") or t, (dt.date.fromisoformat(t) - dt.timedelta(days=WITH_US_DAYS)).isoformat())
    gone_s, gone_b, out, again = set(), set(), [], {}
    for sid, bk in c.execute("SELECT DISTINCT sample_id, bkey FROM lab_event WHERE kind IN ('kept','in_lab','out_back','made') OR (kind="
                             "'srl_sent' AND value IS NOT NULL) OR kind='part_left'").fetchall():
        x = J.item_of(c, sid, bk) if (sid or bk) else None
        if x and not x["over"] and (x["back"] or x["part"] or x["made"] or (x["proc"] and x["proc"]["new"])) and (x["day"] or t) < t:
            again[(x["sid"], x["bkey"])] = x                               # S1421: 'still with us' stands above an earlier 'given'
    out += list(again.values())
    for sid, bk in c.execute("SELECT DISTINCT sample_id, bkey FROM lab_event WHERE kind='handed_over'"):
        gone_s.add(sid)
        gone_b.add(bk)
    d = dt.date.fromisoformat(since)
    while d.isoformat() < t:
        day = d.isoformat()
        m, mine = LB._matched_ro(c, day), set()
        for s in J.samples(c, day=day):
            st, col, fin, b = m.get(s["id"]) or ("waiting", "grey", "Labmate entry pending", None)
            if b:
                mine.add(b["key"])
            if s["id"] not in gone_s and not (b and b["key"] in gone_b):
                if (s["id"], b["key"] if b else None) not in again:
                    out.append(J._item(c, s, b, st, col, fin))
        for bl in J.day_bills(c, day).values():
            out += [J._item(c, None, b, "no_entry", "amber", "Not entered at reception") for b in bl
                    if b["key"] not in mine and b["key"] not in gone_b and (None, b["key"]) not in again]
        d += dt.timedelta(days=1)
    return sorted((x for x in out if not x["over"]), key=lambda x: (x["day"] or "", J.as_int(x["lab_no"]) or 0))


def _find_day(c, day, no):
    """Every sample / bill of one past day that carries this lab number, READ ONLY."""
    import lab_bhawna as LB                                                # noqa: PLC0415
    m, mine, out, want = LB._matched_ro(c, day), set(), [], J.norm_num(no)
    for s in J.samples(c, day=day):
        st, col, fin, b = m.get(s["id"]) or ("waiting", "grey", "Labmate entry pending", None)
        if b:
            mine.add(b["key"])
        if want and want in (J.norm_num(s["lab_no"]), J.norm_num((b or {}).get("srlno"))):
            out.append(J._item(c, s, b, st, col, fin))
    for bl in J.day_bills(c, day).values():
        out += [J._item(c, None, b, "no_entry", "amber", "Not entered at reception") for b in bl
                if b["key"] not in mine and want and J.norm_num(b.get("srlno")) == want]
    return out


def find_section(c):
    """S1421 (his 17:24, 16-Dec): a report that lies with us but is not on the list -- found by its day and lab number."""
    day, no = (request.args.get("fd") or "")[:10], (request.args.get("fl") or "").strip()[:8]
    t = J.today()
    rows, msg = [], ""
    if day or no:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) or day > t or not J.norm_num(no):
            msg = "तारीख और Lab No. दोनों भरें"
        else:
            for d in _find_day(c, day, no):
                o = d["over"]
                if not o and (d["back"] or d["part"] or d["proc"] or (d["day"] or "") >= J.backlog_cut()):
                    chip, col, line = _place(d)
                    rows.append(LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (LK.tests(d), "लिस्ट में है", line) if x), "",
                                       LK.chip(chip, col), "", _place_form(d, LS.user())))
                    continue
                said = "दी गई नहीं लिखी" if not o else ("पुरानी — दी हुई मानी गई" if d["backlog_given"] else "दी ✓ · %s · %s" % (
                    json.loads(o["value"] or "{}").get("to") or "", LK.when(J.parse_t(o["at"]))))
                rows.append(LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (LK.tests(d), said) if x), "a", "", "",
                                   LK.btn("रिसेप्शन पर है", "jpost({a:'still',sid:%s,bk:%s},this)" % (
                                       json.dumps(d["sid"]), json.dumps(d["bkey"])), "go") + _place_form(d, LS.user()).replace(
                                           ">कहाँ है · कब तक<", ">अभी बन रही है<").replace(">रिपोर्ट आ गई<", " style='display:none'><", 1)))
            msg = "" if rows else "इस तारीख में Lab No. %s नहीं मिला" % esc(no)
    form = ("<form method='get' action='%s/reports#dhoondo' class='row' style='gap:8px'><input class='in' type='date' name='fd' "
            "aria-label='तारीख' value='%s' max='%s' style='flex:2'><input class='in' name='fl' aria-label='Lab No.' inputmode='numeric' "
            "placeholder='Lab No.' value='%s' style='flex:1'><button class='bt2'>खोजें</button></form>" % (R, esc(day), t, esc(no)))
    return ("<div id='dhoondo'></div>" + LK.sec("रिपोर्ट हमारे पास है या बन रही है, पर लिस्ट में नहीं", "<div class='cd'>%s%s</div>%s" % (
        form, "<div class='ks' style='margin-top:8px'>%s</div>" % msg if msg else "", LK.box(rows) if rows else ""), "bl",
        "तारीख और Lab No. से खोजें"))


def _ready(x):
    """At the counter, to be given: it came back or is printed / handed by the lab -- and was not given, whole or this part."""
    return bool(not x["over"] and (x["back"] or x["made"] or ((x["printed"] or x["handed"] or x["rec"]) and not x["part"])))


def _here(x):
    """In reception's hands: the lab handed it, or reception marked it received -- theirs till it is given (his 17:50)."""
    return bool(not x["over"] and not x["made"] and (x["back"] or ((x["handed"] or x["rec"]) and not x["part"])))


def _making(x):
    """Still being made, here or outside (a part of it may be given or printed already)."""
    return bool(not x["over"] and not x["back"] and not x["made"] and ((x["proc"] and (x["proc"]["new"] or not x["printed"])) or x["part"] or
                                                     not (x["printed"] or x["handed"] or x["rec"])))


def in_process(c, old=None):
    """Every report somebody marked as being made (an outside lab, or ours with a day) and every part still to come."""
    x = [d for d in (_with_us(c) if old is None else old) + J.items(c, J.today()) if _making(d) and (d["proc"] or d["part"])]
    return sorted(x, key=lambda d: (not J.overdue(d), J.expected(d) or "9", d["day"] or ""))


def _place(d, en=False):
    """(the chip: where it is, its colour, the line: when it comes)."""
    p, x = d["proc"], J.expected(d)
    lab = p["lab"] if p else ""
    day_s = J.dm(x) if x else ""
    if _here(d):
        return ("At reception" if en else "रिसेप्शन पर"), "G", ""
    if d["made"]:
        return ("Ready, in the lab" if en else "तैयार — लैब से लेनी है"), "A", ""
    if not _making(d):
        return ("Printed, in the lab" if en else "छपी — लैब से लेनी है"), "A", ""
    gs = J.out_groups(d)                                                   # S1425: by test, when two places have a part of it
    labs = ", ".join(sorted(set(g["lab"] for g in gs if g["lab"]))) or lab
    chip = (("At %s" % labs) if en else "%s में" % labs) if lab else ("%s · दिन %d" % (J.away_labs(d), LK.day_n(d)) if J.goes_out(d) and not en else (
        ("With you" if en else "Dr Bhawna के पास · दिन %d" % LK.day_n(d)) if d["doc"] and (d["part"] or not d["printed"]) else
        "In our lab" if en else "लैब में · दिन %d" % LK.day_n(d)))
    late = J.overdue(d)
    if not x:
        when = "no day fixed" if en else "रिपोर्ट की तारीख तय नहीं"
    elif late:
        when = ("was expected %s — ask" % day_s) if en else "रिपोर्ट %s को आनी थी — पूछें" % day_s
    else:
        when = ("expected %s" % day_s) if en else "रिपोर्ट %s तक" % day_s
    bits = [when]
    if p and p.get("sent") and lab:
        bits.insert(0, ("sent %s" if en else "%s को भेजा") % J.dm(p["sent"]))
    if len(gs) > 1:
        bits = ["%s: %s%s" % (", ".join(_sn(x) for x in g["names"]) or ("the rest" if en else "बाकी"), g["lab"] or ("our lab" if en else "हमारी लैब"),
                              "" if not g["due"] else (" by %s" if en else " · %s तक") % J.dm(g["due"])) for g in gs]
    elif gs and gs[0]["names"]:
        bits.insert(0, ", ".join(_sn(x) for x in gs[0]["names"]))
    elif d["part"] and d["left"]:
        bits.insert(0, ", ".join(_sn(t[1]) for t in d["tests"] if t[0] in d["left"]))
    if d["part"]:
        bits.append("the rest given" if en else "बाकी रिपोर्ट दे दी")
    elif d["printed"] and J.slow_tests(d)[1]:
        bits.append("the rest printed" if en else "बाकी छप गई")
    return chip, "R" if late else ("B" if lab or J.goes_out(d) else "A"), " · ".join(bits)


def _due_guess(d):
    """The day the form opens with: the test's own time, else two days; never a day gone by."""
    t = dt.date.fromisoformat(J.today())
    x = J.expected(d)
    if x and x > t.isoformat():
        return x
    return (t + dt.timedelta(days=1 if x else 2)).isoformat()


def _sn(n):
    """A test's name short enough for a chip: 'URINE CULTURE AND SENSITIVITY REPORT' -> 'URINE CULTURE'."""
    n = re.sub(r"(?i)\s+(AND|&)\s+(ANTIBIOTIC\s+)?SENSITIVITY.*$|\s+REPORT$|\s*\((QUANTITATIVE|QUALITATIVE)\)", "", n or "").strip()
    n = re.sub(r"\s+", " ", n)
    return n if len(n) <= 26 else n[:25].rstrip() + "…"


def _test_ticks(d, i, en):
    """Which test? -- only when the bill has more than one: the slow and outside ones first (those not placed yet ticked), the rest folded."""
    ts = d["tests"]
    if len(ts) < 2:
        return ""
    first = [t for t in ts if J.is_slow(t) or t[0] in d["left"] or t[0] in d["outs"]]
    open_ = [t[0] for t in first if t[0] not in d["outs"] and (not d["left"] or t[0] in d["left"])]
    gs = [g for g in J.out_groups(d) if g["codes"]]
    on_ = open_ or (gs[0]["codes"] if gs else [])

    def tick(t):
        return ("<label class='row ks' style='gap:6px;min-height:36px'><input type='checkbox' class='%st' value='%s'%s "
                "style='width:22px;height:22px;flex:none'>%s</label>" % (i, esc(t[0]), " checked" if t[0] in on_ else "", esc(t[1])))
    rest = [t for t in ts if t not in first]
    h = "".join(tick(t) for t in first)
    if not first:
        h = "".join(tick(t) for t in rest)
    elif rest:
        h += "<details class='bx'><summary>%s</summary>%s</details>" % ("Other tests" if en else "और टेस्ट", "".join(tick(t) for t in rest))
    return "<div class='lbl'>%s</div>%s" % ("Which test" if en else "कौन सा टेस्ट", h)


def _place_form(d, u, side="rec"):
    """The one form -- which test, where it is and by what day it comes -- and the one button of whoever looks (his 18:11): Agilus's
    reports and Dr Bhawna's own (FNAC, PAP, biopsy) get ready in the lab, then go to reception; MDC and any other lab send the
    paper straight to reception, so the lab's page has no button for them. Two places at once: a button for each (S1425).
    side: 'rec' . 'lab' . 'desk' (English)."""
    i, en = "pl" + _safe(d), side == "desk"
    labs = J.out_labs()
    gs = J.out_groups(d)
    if not gs:
        gs = [{"lab": (d["proc"] or {}).get("lab") or "", "codes": [], "names": []}]
    lab = gs[0]["lab"]
    if any(t[0] not in d["outs"] for t in d["tests"] if J.is_slow(t)) and d["outs"] and "" not in d["outs"]:
        lab = ""                                                           # another test of it is to be placed now
    for x in gs:
        if x["lab"] and x["lab"] not in labs:
            labs.append(x["lab"])
    if not lab and not d["proc"]:                                          # S1427: the form opens on the lab the ticked test goes to
        ts = [t for t in d["tests"] if t[0] not in d["outs"] and (not d["left"] or t[0] in d["left"])]
        go_to = sorted(set(J.away_lab(t[1]) for t in ts if t[3]))
        if len(go_to) == 1 and all(t[3] for t in ts if J.is_slow(t)) and go_to[0] in labs:
            lab = go_to[0]
    opts = "".join("<option value='%s'%s>%s</option>" % (esc(v), " selected" if v == lab else "", esc(n)) for v, n in
                   [("", "In our lab" if en else "हमारी लैब में")] + [(x, ("At %s" if en else "%s में") % x) for x in labs] +
                   [("दूसरी लैब", "Another lab" if en else "दूसरी लैब में")])
    done, by = "", {}
    for g in gs:                                                           # one button for each lab, whatever the days
        by.setdefault(g["lab"], {"lab": g["lab"], "codes": []})["codes"] += g["codes"]
    many = len(by) > 1
    for g in by.values():
        tt = ",tests:%s" % json.dumps(g["codes"]) if g["codes"] and (many or not d["part"]) else ""   # this test's paper, not the whole
        if side == "rec":
            done += LK.btn(("%s रिपोर्ट आ गई" % (g["lab"] or "लैब की")) if many else "रिपोर्ट आ गई", "jpost({a:'back',%s%s},this)" % (_tid(d), tt), "gn")
        elif not g["lab"] or g["lab"].lower() == "agilus":
            done += LK.btn(("%s report ready" % (g["lab"] or "Our lab's") if many else "Report ready") if en else (
                "Agilus रिपोर्ट छप गई" if g["lab"] else "रिपोर्ट तैयार"), "jpost({a:'made',%s%s},this)" % (_tid(d), tt), "gn")
    ticks = _test_ticks(d, i, en)
    go = ("var t=[].slice.call(document.querySelectorAll('.%st:checked')).map(function(x){return x.value});if(!t.length){alert('%s');return}"
          % (i, "Which test?" if en else "कौन सा टेस्ट?")) if ticks else ""
    return ("%s%s<div id='%s' style='display:none;flex:1 1 100%%'>%s<div class='row' style='gap:6px'><select class='kbt' id='%sl' "
            "aria-label='%s' style='flex:1'>%s</select><input class='in' type='date' id='%sd' aria-label='%s' value='%s' min='%s' "
            "style='flex:1'>%s</div></div>" % (
                LK.btn("Expected day" if en else "कहाँ है · कब तक",
                       "var e=document.getElementById('%s');e.style.display=e.style.display==='none'?'block':'none'" % i), done, i, ticks, i,
                "Where" if en else "कहाँ है", opts, i, "By" if en else "कब तक", _due_guess(d), J.today(),
                LK.btn("Save", "%sjpost({a:'place',%s,lab:v('%sl'),due:v('%sd')%s},this)" % (go, _tid(d), i, i, ",tests:t" if ticks else ""), "go")))


def doc_open(c, old=None):
    """Dr Bhawna's own reports still to be written -- FNAC, PAP smear, biopsy -- the oldest first."""
    have, out = set(), []
    for d in (_with_us(c) if old is None else old) + J.items(c, J.today()):
        if J.doc_waits(d) and (d["sid"], d["bkey"]) not in have:
            have.add((d["sid"], d["bkey"]))
            out.append(d)
    return sorted(out, key=lambda d: (not J.overdue(d), d["day"] or "", J.as_int(d["lab_no"]) or 0))


def pay_chip(c, d):
    """S1461 (his 13:11, 18-Dec-2026): paid or not, on every card reception gives a report from: 'Paid ₹160' . 'Balance ₹300' . 'DTH' . 'पैसा नहीं लिखा'; '' when nobody knows.
    The balance ledger's word first, then reception's own entry. Never on the lab staff's pages."""
    if is_dth(d):
        return LK.chip("DTH", "B")
    s = d["sample"]
    own = float((s or {}).get("balance") or 0) if s and s["kind"] == "lab" and not J.paid_at_giving(d["events"]) else 0.0
    try:
        r = J.bal_of(c, d["bkey"]) if d.get("bkey") else None
    except Exception:                                                      # noqa: BLE001
        return ""
    if r and r["state"] == "open" and r["due"] > J.BAL_MIN:
        return LK.chip("Balance %s" % J.inr(r["due"]), "R")
    if r and r["state"] == "letgo":
        return LK.chip("बैलेंस नहीं लेना", "N")
    if own > J.BAL_MIN:
        return LK.chip("Balance %s" % J.inr(own), "R")
    if r:
        return LK.chip("Paid %s" % J.inr(r["net"]) if r["net"] else "Paid", "G")
    if s and s["kind"] == "lab":
        got = float(s["cash"] or 0) + float(s["upi"] or 0)
        return LK.chip("Paid %s" % J.inr(got), "G") if got else LK.chip("पैसा नहीं लिखा", "A")
    return ""


def _making_row(d, u, side="rec", c=None):
    """One report still being made: where it is, when it comes, 'आ गई'."""
    chip, col, line = _place(d)
    return LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (LK.tests(d), line) if x), "r" if col == "R" else "",
                  (LK.chip("URGENT", "R") if d["urgent"] else "") + LK.chip(chip, col) + (pay_chip(c, d) if c is not None and side == "rec" else ""), below=_place_form(d, u, side))


def _to_give(c, old=None):
    """Reception's inventory: every report received there and not yet given -- every earlier day's, then today's."""
    old = _with_us(c) if old is None else old
    return [x for x in old if _here(x)] + [x for x in J.items(c, J.today()) if _here(x)]


def _old_row(d, c=None):
    """An earlier day's report still with us, on the Samples page."""
    chip, col, line = _place(d)
    tag = LK.chip(chip, col) + (pay_chip(c, d) if c is not None else "")
    return LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (LK.tests(d), line) if x), "r" if col == "R" else "", tag=(LK.chip("URGENT", "R") if d["urgent"] else "") + tag)


def is_dth(d):
    """A report that goes back to DTH (an Ayushman / TPA / DTH patient), by the entry's kind or Labmate's company."""
    if d["sample"]:
        return d["sample"]["kind"] != "lab"
    co = ("%s" % ((d["bill"] or {}).get("company") or "")).upper()
    return (d["origin"] or "").upper().startswith(("DTH", "IPD", "AYUSHMAN", "TPA")) or "DTH" in co or "AYUSH" in co or \
        "CASHLESS" in co


def _takers(d):
    s = d["sample"]
    if is_dth(d):
        return J.DTH_TAKERS
    f = J.family_of(s["slip_no"]) if s and s["slip_no"] else J.family_of((d["bill"] or {}).get("req"))
    return (f[2] if f else ()) or ("मरीज़",)


def _give_card(d, i, con=None, old=False):
    """One report to hand over, compact (S1408: S1282's card and S1334's balance in one): the name buttons and 'दी ✓'."""
    s = d["sample"]
    tk = list(_takers(d))
    g = "g%d" % i
    r = None
    if d.get("bkey"):
        try:
            c = con or J.con()
            try:
                r = J.bal_of(c, d["bkey"])
            finally:
                if con is None:
                    c.close()
        except Exception:                                                  # noqa: BLE001
            r = None
    owes = bool(r and r["state"] == "open" and r["due"] > J.BAL_MIN)
    bal = 0 if owes else ((s or {}).get("balance") or 0)        # an open Labmate balance has its own block below
    fam = (J.family_of(s["slip_no"]) or ("Lab counter",))[0] if s and s["slip_no"] else "Lab counter"
    counter = bool(s and s["kind"] == "lab" and fam == "Lab counter")
    one = len(tk) == 1
    names = "".join("<button type='button' class='kbt%s' data-g='%s' data-v='%s' onclick=\"pk(this,'%s')\">%s</button>" % (
        " on" if one else "", g, esc(n), g, esc(n)) for n in tk[:2])
    rest = tk[2:] + [n for n in J.OTHER_STAFF if n not in tk] + (["मरीज़"] if "मरीज़" not in tk else [])
    sel = ("<select class='kbt' id='%so' aria-label='और' onchange=\"pko(this,'%s')\"><option value=''>%s ▾</option>%s</select>"
           % (g, g, "Staff" if one else "और", "".join("<option>%s</option>" % esc(n) for n in rest)))
    extra, need_bal, tag = "", False, ""
    if owes:
        tag = LK.chip("Balance %s" % J.inr(r["due"]), "R")
        if r["release"]:
            x = r["release"]
            extra = ("<div class='bnote'>Balance %s — बैलेंस पर दे सकते हैं: %s के कहने पर (%s %s)</div>" % (
                J.inr(r["due"]), esc(dict(J.BAL_DOCS).get(x["doc"], x["doc"])), esc(display(x["who"])),
                esc(LK.t12(x["at"]))))
        else:
            extra = _bal_block(r, g)
    elif bal and s and s["kind"] == "lab" and not J.paid_at_giving(d["events"]):
        tag = LK.chip("Balance %s" % J.inr(bal), "R")
        if counter:
            need_bal = True
            extra = ("<div class='ku' style='align-items:center'><span class='ks'>Balance</span>%s</div>" % "".join(
                "<button type='button' class='kbt' data-g='%sb' data-v='%s' onclick=\"pk(this,'%sb')\">%s</button>" % (g, x, g, w)
                for x, w in (("cash", "Cash"), ("upi", "UPI"), ("not_taken", "नहीं लिया"))))
        else:
            extra = ("<div class='kl a' id='%sm'>Balance %s → <span id='%sn'>staff</span> के खाते में (%s) — जब तक वह "
                     "रिसेप्शन पर जमा न करे।</div>" % (g, J.inr(bal), g, esc(fam)))
    line = " · ".join(x for x in ("Lab No. %s" % d["lab_no"], J.dm(d["day"]),
                                  ("IPD %s" % s["ipd_no"]) if s and s["ipd_no"] else
                                  (d["origin"] if not counter and d["origin"] != "Lab" else "")) if x)
    c2 = con or J.con()
    try:
        paid = pay_chip(c2, d)
        left, sure = J.still_to_come(c2, d)                                # S1425: what stays on the list by itself when this is given
    finally:
        if con is None:
            c2.close()
    slow, quick = J.slow_tests(d)
    ask = "" if sure or d["back"] or d["made"] or not ((slow and quick) or (d["proc"] and d["proc"]["new"])) else (
        ", ".join(x[:30] for x in slow[:2]) or "बाकी")                     # Labmate's results of this bill are not here: ask, as before
    give = LK.btn("दी ✓", "give(this,'%s',%s,%s,%s,%s)" % (g, json.dumps(d["sid"]), json.dumps(d["bkey"]),
                                                             "1" if need_bal else "0", json.dumps(ask, ensure_ascii=False)), "go")
    gs, stay = J.out_groups(d), []
    for x in gs:
        if x["names"]:
            stay.append(LK.chip("%s · %s%s" % (", ".join(_sn(y) for y in x["names"]), ("%s में" % x["lab"]) if x["lab"] else "लैब में",
                                                " · %s तक" % J.dm(x["due"]) if x["due"] else ""), "R" if x["due"] and x["due"] < J.today() else "B"))
    if d["proc"] and d["proc"]["new"] and not stay:                        # the rest of it is still outside
        x = J.expected(d)
        stay.append(LK.chip("%s · %s%s" % (", ".join(_sn(y) for y in slow[:1]) or "बाकी", ("%s में" % d["proc"]["lab"]) if d["proc"]["lab"] else
                                            "लैब में", " · %s तक" % J.dm(x) if x else ""), "R" if J.overdue(d) else "B"))
    elif left:
        stay += [LK.chip("%s · लैब में" % _sn(n), "A") for k, n in left if k not in d["outs"]]
    stay = ("<div class='ks' style='display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:6px 0 2px'>अभी बाकी %s</div>" % "".join(stay)) if stay else ""
    if old:                                                                # the one list of older reports: where each one is
        tag = LK.chip(*_place(d)[:2]) + (tag if not (d["back"] or (d["proc"] and d["proc"]["new"])) or owes or bal else "")
    if "Balance " not in tag:                                              # S1461: what is owed already stands there
        tag += paid
    rest = [t[0] for t in d["tests"] if t[0] not in [k for k, _n in left]] if left else []   # S1425: the rest came, not the test awaited
    got = "" if _here(d) else LK.btn("रिपोर्ट आ गई", "jpost({a:'back',%s%s},this)" % (_tid(d), ",tests:%s" % json.dumps(rest) if rest else ""), "gn")
    return LK.row(d["name"], line, LK.tests(d), tag=tag)[:-len("</div>")] + "%s%s<div class='ku'>%s</div></div>" % (stay, extra, got + names + sel + give)


def reports_page():
    u = LS.user()
    if not may_rec(u):
        return closed("Reception — Lab")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Reception — Lab", ex)
    try:
        t = J.today()
        old = _with_us(c)
        give = _to_give(c, old)
        given = c.execute("SELECT COUNT(DISTINCT IFNULL(bkey, sample_id)) FROM lab_event WHERE kind='handed_over' AND at>=? AND"
                          " at<?", J.day_span(t)).fetchone()[0]
        al = J.alerts(c, "reception", day=t)
        parts = [preview_note(u)]
        rows, late = [], {}
        for a in al:
            x = J.item_of(c, a["sample_id"], a["bkey"]) if (a["sample_id"] or a["bkey"]) else None
            if x and "|late|" in (a["akey"] or ""):
                late[(x["sid"], x["bkey"])] = a["id"]                      # the row itself says 'late', with its 'seen'
            else:
                rows.append(LK.row(a["text"], "", right=LK.btn("देखा", "jpost({a:'seen',id:%d},this)" % a["id"])))
        day = J.items(c, t)
        here = [d for d in day if _here(d)]
        mine = [d for d in here if not is_dth(d)]
        dth = [d for d in here if is_dth(d)]
        away = sorted((d for d in day if not d["over"] and not _here(d)), key=lambda d: (
            not d["late_min"], not _ready(d), d["due"] or J.now().replace(hour=23, minute=59)))
        n_old = len([d for d in old if _here(d)])
        parts.append("<div class='ksg' id='ginti'><div><b>%d</b><span><u>रिसेप्शन पर</u>देनी है</span></div><div><b>%d</b><span>"
                     "<u>अभी नहीं आईं</u>लैब / बाहर</span></div></div>" % (len(here) + n_old, len(away) + len(old) - n_old))
        if rows:
            parts.append(LK.sec("लैब का संदेश · %d" % len(rows), LK.box(rows, "r"), "rd"))
        if mine:
            parts.append(LK.sec("आज की · मरीज़ / सेंटर · %d" % len(mine), LK.box([_give_card(d, k, c) for k, d in enumerate(mine)])))
        if dth:
            parts.append(LK.sec("आज की · DTH / आयुष्मान · %d" % len(dth), LK.box(
                [_give_card(d, len(mine) + k, c) for k, d in enumerate(dth)]), "bl"))
        if not here:
            parts.append("<div class='cd'>आज की कोई रिपोर्ट देनी नहीं।</div>")
        k0 = len(here)
        if away:
            out = []
            for k, d in enumerate(away):
                if _ready(d):
                    out.append(_give_card(d, k0 + k, c, old=True))
                elif d["proc"] or d["part"]:
                    out.append(_making_row(d, u, c=c))
                else:
                    see = late.get((d["sid"], d["bkey"]))
                    out.append(LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (LK.tests(d), ("देने का समय %s" % LK.promised(d))
                                                                                    if d["due"] else "") if x),
                                      "r" if d["late_min"] else "", (LK.chip("लैब में · देर %s" % J.dur_hi(d["late_min"]), "R") if d["late_min"]
                                      else LK.chip("लैब में", "A")) + pay_chip(c, d), right=LK.btn("देखा", "jpost({a:'seen',id:%d},this)" % see) if see else "",
                                      below=_place_form(d, u) if J.slow_tests(d)[0] or not d["tests"] else ""))
            parts.append(LK.sec("आज की · अभी रिसेप्शन पर नहीं · %d" % len(away), LK.box(out), "am"))
            k0 += len(away)
        # his 17:50: the older ones are ONE list, for any patient who asks -- each marked: at reception, or where it is and till when
        if old:
            parts.append("<div id='purani'></div>" + LK.sec("पुरानी रिपोर्ट · %d" % len(old), LK.box(
                [_give_card(d, k0 + k, c, old=True) if _ready(d) else _making_row(d, u, c=c) for k, d in enumerate(old)]), "",
                "रिसेप्शन पर %d · अभी नहीं आईं %d" % (n_old, len(old) - n_old)))
        parts.append(find_section(c))
        parts.append("<div class='msg'>आज दीं: %d</div>" % given)
        parts.append(staff_section(c))
        script = ("<script>function pk(el,g){var b=document.querySelectorAll('[data-g=\"'+g+'\"]');for(var i=0;i<b.length;"
                  "i++){b[i].classList.remove('on')}el.classList.add('on');var s=document.getElementById(g+'o');if(s&&"
                  "g.slice(-1)!=='b'){s.value=''}var n=document.getElementById(g+'n');if(n&&g.slice(-1)!=='b'){"
                  "n.textContent=el.getAttribute('data-v')}}function pko(s,g){var b=document.querySelectorAll('[data-g=\"'"
                  "+g+'\"]');for(var i=0;i<b.length;i++){b[i].classList.remove('on')}var n=document.getElementById(g+'n');"
                  "if(n&&s.value){n.textContent=s.value}}function who(g){var e=document.querySelector('[data-g=\"'+g+'\"]."
                  "on');if(e)return e.getAttribute('data-v');var s=document.getElementById(g+'o');return s?s.value:''}"
                  "function give(el,g,sid,bk,nb,slow){var to=who(g);if(!to){alert('किसे दी?');return;}var b=nb?who(g+'b'):'';"
                  "if(nb&&!b){alert('Balance: Cash / UPI / नहीं लिया?');return;}var part=0;"
                  "if(slow&&!el.dataset.sl){ask2(slow+' की रिपोर्ट भी दे दी?','हाँ, पूरी दी',function(){el.dataset.sl='1';give(el,g,sid,bk,nb,slow)},'नहीं, वो अभी बाकी है',function(){el.dataset.sl='2';give(el,g,sid,bk,nb,slow)});return}if(slow){part=el.dataset.sl==='2'?1:0;delete el.dataset.sl}"
                  "jpost({a:'handover',sid:sid,bk:bk,to:to,bal:b,part:part,what:part?slow:''},el)}</script>")
        return shell("Reports — NK Pathology", rec_head(u, title="रिपोर्ट") + rec_tabs("reports", len(give)) +
                     "<div class='bd'>%s</div>%s" % ("".join(parts), script))
    finally:
        c.close()


def book_stats(c):
    """Per family: the current book (registered, else the family's numbers), used / cancelled / left, numbers below
    the highest used that no entry carries."""
    bs = J.books(c)
    canc = set(r[0] for r in c.execute("SELECT slip_no FROM lab_slip_cancel"))
    out = []
    for a, z, en, hi, _tk in J.FAMILIES:
        reg = [b for b in bs if b["family"] == en]
        first, last, since = (reg[0]["first_no"], reg[0]["last_no"], reg[0]["since"]) if reg else (a, z, None)
        used = set()
        q = "SELECT slip_no FROM lab_sample WHERE cancelled_at IS NULL AND CAST(slip_no AS INTEGER) BETWEEN ? AND ?"
        args = [first, last]
        if since:
            q += " AND day>=?"
            args.append(since)
        used |= set(J.norm_num(r[0]) for r in c.execute(q, args))
        if "req_no" in J.cols(c, "bills"):
            q2 = "SELECT req_no FROM bills WHERE cancelled=0 AND CAST(req_no AS INTEGER) BETWEEN ? AND ?"
            a2 = [first, last]
            if since:
                q2 += " AND bill_date>=?"
                a2.append(since)
            used |= set(J.norm_num(r[0]) for r in c.execute(q2, a2))
        used.discard("")
        nums = sorted(int(x) for x in used if x.isdigit())
        cn = [x for x in canc if x.isdigit() and first <= int(x) <= last]
        gaps = [n for n in range(nums[0], nums[-1]) if str(n) not in used and str(n) not in canc] if nums else []
        out.append({"family": en, "first": first, "last": last, "since": since, "used": len(nums), "cancelled": len(cn),
                    "left": max(0, last - first + 1 - len(nums) - len(cn)), "gaps": gaps, "admission": en in J.ADMISSION_BOOKS,
                    "cancel_list": sorted(cn)})
    return out


def books_page():
    u = LS.user()
    if not may_rec(u):
        return closed("Reception — Lab")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Reception — Lab", ex)
    try:
        st = book_stats(c)
        cards = []
        for b in st:
            if b["admission"]:
                continue
            cards.append("<div class='cd'><div class='ln'><b>%s · %d–%d</b> <span class='mu'>%s</span></div><div "
                         "class='sm2'>लगीं %d · कैंसल %d · बची %d%s</div>%s</div>" % (
                             esc(b["family"]), b["first"], b["last"], ("%s से" % J.dm(b["since"])) if b["since"] else "",
                             b["used"], b["cancelled"], b["left"],
                             (" · <b style='color:#a12626'>%d नंबर किसी एंट्री में नहीं</b>" % len(b["gaps"])) if b["gaps"]
                             else "", ("<div class='sm2 mu'>%s</div>" % esc(" · ".join(str(x) for x in b["gaps"][:12])))
                             if b["gaps"] else ""))
        adm = " · ".join("%s %d–%d · लगीं %d" % (b["family"].split()[0], b["first"], b["last"], b["used"])
                         for b in st if b["admission"])
        q = J.norm_num(request.args.get("q") or "")
        found = ""
        if q:
            r1 = c.execute("SELECT day, lab_no, kind FROM lab_sample WHERE slip_no=? AND cancelled_at IS NULL ORDER BY"
                           " day DESC LIMIT 3", (q,)).fetchall()
            r2 = c.execute("SELECT substr(bill_date,1,10), srlno FROM bills WHERE req_no=? AND cancelled=0 ORDER BY 1 DESC"
                           " LIMIT 3", (q,)).fetchall() if "req_no" in J.cols(c, "bills") else []
            r3 = c.execute("SELECT at FROM lab_slip_cancel WHERE slip_no=?", (q,)).fetchone()
            lines = ["रिसेप्शन: %s · Lab No. %s" % (J.dm(d), n) for d, n, _k in r1] + \
                    ["Labmate: %s · Lab No. %s" % (J.dm(d), n) for d, n in r2] + (["कैंसल %s" % J.dm(r3[0])] if r3 else [])
            fam = J.family_of(q, J.books(c))
            found = ("<div class='cd'><div class='ln'><b>स्लिप %s</b> <span class='mu'>· %s</span></div><div class='sm2'>"
                     "%s</div>%s</div>" % (esc(q), esc(fam[0] if fam else "किसी बुक में नहीं"),
                                           esc(" · ".join(lines) or "किसी एंट्री में नहीं"),
                                           "" if (r1 or r2 or r3) else
                                           "<div class='row'><button class='x' onclick=\"jpost({a:'slip_cancel',slip:'%s'},"
                                           "this)\">कैंसल थी — लिख दें</button></div>" % esc(q)))
        find = ("<form class='row' method='get' action='%s/books'><input class='in' name='q' inputmode='numeric' "
                "placeholder='पर्ची ढूँढें' value='%s'><button class='bt' type='submit'>ढूँढें</button></form>%s"
                % (R, esc(q), found))
        new = ("<div class='cd'><div class='ln'><b>नई बुक आई?</b></div><div class='row'><input class='in' id='nb' "
               "inputmode='numeric' placeholder='बुक का पहला नंबर'><button class='bt' onclick=\"jpost({a:'book_add',"
               "first:v('nb')},this)\">Save</button></div><div class='sm2 mu'>किसकी बुक है, ऐप खुद बता देगा</div>"
               "<div class='err' id='err' style='display:none'></div></div>")
        return shell("Slip books — NK Pathology", rec_head(u) + rec_tabs("books") + "<div class='bd'>%s<section>%s"
                     "</section><section>%s%s</section>%s</div>" % (
                         preview_note(u), find, "".join(cards),
                         ("<div class='cd sm2'><b>Admission books</b> डिस्चार्ज पर · %s</div>" % esc(adm)) if adm else "",
                         new))
    finally:
        c.close()


# ================================================================================================ S1283 the lab
def lab_tabs(active, n_pend=None, n_rep=None):
    a = [("subah", "/finance/lab/subah", "सुबह की लिस्ट"),
         ("pending", LAB, "पेंडिंग%s" % ((" %d" % n_pend) if n_pend else "")),
         ("rep", LAB + "?tab=rep", "रिपोर्ट%s" % ((" %d" % n_rep) if n_rep else "")),
         ("dis", "/finance/lab/subah/discharge", "डिस्चार्ज")]
    return LK.banner() + "<div class='tabs'>%s</div>" % "".join("<a class='%s' href='%s'>%s</a>" % (
        "on" if k == active else "", h, w) for k, h, w in a)


def _carried(c):
    """Samples older than yesterday still not printed (Dr Bhawna's own rule: 3 days, a long test 30) -- S1408: the lab's
    page and her desk carry them as her home does."""
    import lab_bhawna as LB                                                # noqa: PLC0415
    _t, y = _days()
    try:
        return [d for d in LB.carried_items(c, J.today()) if (d["day"] or "") < y]
    except Exception:                                                      # noqa: BLE001
        return []


def _lab_items(c):
    t, y = _days()
    since = LS.setting("lab.journey.since", "") or y
    out = []
    for d in (y, t):
        if d < since and not LS.is_owner(LS.user()):
            continue
        out.extend(J.items(c, d))
    return out


def _tid(d):
    return "sid:%s,bk:%s" % (json.dumps(d["sid"]), json.dumps(d["bkey"]))


def _row_lab(d, rep=False):
    s = d["sample"]
    third, tone, tag, right, below = LK.tests(d), "", "", "", ""
    if d["urgent"]:
        tag = LK.chip("URGENT", "R")
    if s and s["kind"] in J.DTH_INDOOR:
        third = " · ".join(x for x in ("IPD %s" % s["ipd_no"], third) if x)
    if rep:
        below = ("<label class='row ks' style='flex:1'><input type='checkbox' id='ps%s' style='width:22px;height:22px'> PS"
                 "</label>%s" % (_safe(d), LK.btn("रिसेप्शन को दी", "jpost({a:'tap',k:'lab_handed',%s,v:document."
                                                  "getElementById('ps%s').checked?'ps':''},this)" % (_tid(d), _safe(d)), "go")))
    elif d["printed"]:
        if d["ok_ev"] and d["ok_ev"]["kind"] == "lab_notok":
            tag += LK.chip("Not OK", "R")
        if d["proc"] and d["proc"]["new"]:                                 # S1425: the rest is printed, this part is outside
            tag += LK.chip(*_place(d)[:2])
        right = (LK.btn("Not OK", "jpost({a:'tap',k:'lab_notok',%s},this)" % _tid(d), "rd") +
                 LK.btn("OK", "jpost({a:'tap',k:'lab_ok',%s},this)" % _tid(d), "gn"))
    else:
        if d["proc"]:
            chip, col, line = _place(d)
            third += " · %s" % line
            tone, tag = "r" if col == "R" else "b", tag + LK.chip(chip, col)
        elif d["no_test"]:
            third += " · Labmate में चुनें: FNAC · PAP · HISTOPATHOLOGY · CULTURE"
        elif d["doc"]:
            chip, col, line = _place(d)
            third += " · %s" % line
            tone, tag = "b", tag + LK.chip(chip, "B")
        elif d["late_min"]:
            third += " · देने का समय %s" % LK.promised(d)
            tone, tag = "r", tag + LK.chip("%s देर" % J.dur_hi(d["late_min"]), "R")
        elif d["variable"] or d["hours"] > 24:
            third += " · दिन %d" % LK.day_n(d)
            tone = "b"
        elif d["due"]:
            third += " · देने का समय %s" % LK.promised(d)
            tag += LK.chip("30 मिनट में", "A") if d["soon"] else ""
        if d["proc"] or d["sent_out"] or d["variable"] or d["hours"] >= 24 or d["no_test"]:
            below = _place_form(d, LS.user(), "lab")
    return LK.row(d["name"], LK.strip_of(d), third[3:] if third.startswith(" · ") else third, tone, tag, right, below)


def _safe(d):
    return ("s%s" % d["sid"]) if d["sid"] else ("b%s" % abs(hash(d["bkey"])))


def lab_page():
    u = LS.user()
    if not may_lab(u):
        return closed("लैब")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("लैब", ex)
    try:
        its = _carried(c) + _lab_items(c)
        pend = [d for d in its if not d["lab_ok"] and not d["handed"] and not d["over"] and not d["back"] and not d["part"] and
                not d["made"]]
        old = _with_us(c)
        rep = [d for d in its if d["lab_ok"] and not d["handed"] and not d["over"] and not d["back"] and not d["part"] and not d["made"]]
        rep += [d for d in old + J.items(c, J.today()) if d["made"]]       # S1422: ready outside Labmate -- to reception like the rest
        have = set((d["sid"], d["bkey"]) for d in pend)
        more = [d for d in in_process(c, old) if (d["sid"], d["bkey"]) not in have]       # S1421: older, or a part still to come
        ps = J.ps_state(c, "lab")
        head = LS.header("लैब", "%s · %s" % (J.dm(J.today()), esc(display(u))),
                         right="<span class='pill'>PS %d</span>" % ps["in_hand"])
        if request.args.get("tab") == "rep":
            body = LK.sec("रिपोर्ट · %d" % len(rep), LK.box([_row_lab(d, True) for d in rep]) if rep
                          else "<div class='cd'>अभी कुछ नहीं।</div>", "gn")
            body += ("<section><div class='cd'><div class='row'><input class='in' id='psn' placeholder='PS खराब — क्यों?'>"
                     "<button class='bt2' onclick=\"jpost({a:'ps',k:'spoilt',place:'lab',note:v('psn')},this)\">PS खराब"
                     "</button></div></div></section>")
            return shell("लैब — NK Pathology", head + lab_tabs("rep", len(pend) + len(more), len(rep)) + "<div class='bd'>%s%s</div>"
                         % (preview_note(u), body))

        def kind(d):
            if d["printed"]:
                return "check"
            if d["sent_out"] or d["srl_sent"] or (d["proc"] and d["proc"]["new"]):        # S1291 (F-2150): the flag or the tap only
                return "out"
            if d["no_test"]:
                return "notest"
            if d["late_min"]:
                return "late"
            return "long" if (d["variable"] or d["hours"] > 24) else "lab"
        by = {}
        for d in pend:
            by.setdefault(kind(d), []).append(d)
        by.get("late", []).sort(key=lambda d: -d["late_min"])
        by.get("lab", []).sort(key=lambda d: (d["due"] or J.now()))
        parts = [preview_note(u)]
        for k, ttl, cls, tone in (("late", "देर हो गई", "rd", "r"), ("notest", "Labmate में टेस्ट लिखिए", "am", "a"),
                                  ("lab", "लैब में", "", ""), ("long", "लंबे टेस्ट", "bl", "b"),
                                  ("check", "छपी, चेक करें", "gn", ""), ("out", "बाहर भेजी / बाकी रिपोर्ट", "bl", "")):
            if k == "out" and (more or by.get(k)):
                both = sorted([(d, 0) for d in by.get(k, [])] + [(d, 1) for d in more],
                              key=lambda z: (not J.overdue(z[0]), J.expected(z[0]) or "9", z[0]["day"] or ""))
                parts.append(LK.sec("%s · %d" % (ttl, len(both)), LK.box([_making_row(d, u, "lab") for d, _m in both], tone), cls,
                                    "कहाँ है, कब तक आएगी"))
            elif by.get(k):
                parts.append(LK.sec("%s · %d" % (ttl, len(by[k])), LK.box([_row_lab(d) for d in by[k]], tone), cls))
        if not pend and not more:
            parts.append("<div class='cd'>अभी कुछ पेंडिंग नहीं।</div>")
        return shell("लैब — NK Pathology", head + lab_tabs("pending", len(pend) + len(more), len(rep)) + "<div class='bd'>%s</div>"
                     % "".join(parts))
    finally:
        c.close()


# ================================================================================================ S1284 the desk
def desk_tabs(active):
    return "<div class='tabs'>%s</div>" % "".join("<a class='%s' href='%s'>%s</a>" % (
        "on" if k == active else "", h, w) for k, h, w in (("desk", DESK, "Desk"), ("ps", DESK + "/ps", "PS")))


def _timeline_html(d):
    s = d["sample"]
    head = "%s · %s" % (d["origin"], ", ".join(x[1] for x in d["tests"]) or "tests not in yet")
    if s:
        head += " · %s" % (("slip %s" % s["slip_no"]) if s["slip_no"] else ("IPD %s" % s["ipd_no"]))
        if s.get("receipt_no"):
            head += " · R-%s" % s["receipt_no"]
    rows = "".join("<div class='tl'><span>%s</span><span style='flex:1;margin-left:8px'>%s</span></div>" % (
        LK.when(t) or "—", esc(w)) for t, w in J.timeline(d))
    return "<div class='kl'>%s</div>%s" % (esc(head), rows)


def desk_page():
    u = LS.user()
    if not may_desk(u):
        return closed("Lab desk")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Lab desk", ex)
    try:
        import lab_alerts as LA                                            # noqa: PLC0415
        its = [d for d in _carried(c) + _lab_items(c) if d["sid"] or d["bill"]]
        old = _with_us(c)
        docs = doc_open(c, old)
        own = set((d["sid"], d["bkey"]) for d in docs)
        outs = [d for d in in_process(c, old) if (d["sid"], d["bkey"]) not in own]
        mine = own | set((d["sid"], d["bkey"]) for d in outs)
        wait = [d for d in its if not d["printed"] and not d["over"] and not d["handed"] and not d["back"] and not d["made"] and
                (d["sid"], d["bkey"]) not in mine]
        rank = {"late": 0, "notest": 1, "lab": 2, "long": 3, "out": 4}
        wait.sort(key=lambda d: (rank[desk_kind(d)], -(d["late_min"] or 0), d["day"] or ""))
        days, have = [], set()                                             # S1423: every day's, as reception's own list has them
        for d in old + J.items(c, J.today()):
            if _ready(d) and (d["sid"], d["bkey"]) not in have:
                have.add((d["sid"], d["bkey"]))
                days.append(d)
        here = [d for d in days if _here(d)]
        prt = [d for d in days if not _here(d) and (d["sid"], d["bkey"]) not in mine]

        def stood(d):
            return LK.tap_open(LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (
                LK.tests(d), ("printed %s" % LK.when(d["first_print"])) if d["first_print"] else "") if x)), _timeline_html(d))
        al_ = LA.alert_list(c, u, owner=LS.is_owner(u))
        n_cr = len([a for a in al_ if a["kind"] == "critical"])
        ttl = " · ".join(x for x in (("Critical values · %d" % n_cr) if n_cr else "", ("Alerts · %d" % (len(al_) - n_cr)) if
                                     len(al_) > n_cr else "") if x)
        al = "<a class='kal' href='%s'><span>%s</span><span>Open</span></a>" % (LA.PAGE_ALERTS, ttl) if ttl else ""
        sign = [d for d in its if d["lab_ok"] and not d["signed"] and not d["over"]]
        sug = LK.sugar_tiles(sugar_counts())

        def two(d):
            return (LK.btn("Back", "jpost({a:'tap',k:'sign_back',%s},this)" % _tid(d)) +
                    LK.btn("Signed", "jpost({a:'tap',k:'signed',%s},this)" % _tid(d), "go"))
        body = "".join((
            preview_note(u), al,
            LK.sec("Your reports to write — FNAC, PAP, biopsy · %d" % len(docs), LK.box([_doc_row(d, u) for d in docs]), "am")
            if docs else "",
            LK.sec("Sugar tests", sug, "bl") if sug else "",
            LK.sec("Not printed yet · %d" % len(wait), LK.box([LK.tap_open(desk_row(d), _timeline_html(d)) for d in wait])
                   if wait else "<div class='knone'>None.</div>"),
            LK.sec("Outside, or a part still to come · %d" % len(outs), LK.box([LK.tap_open(_out_row(d), _timeline_html(d)) for d in outs]),
                   "bl") if outs else "",
            LK.fold("Printed, still in the lab · %d" % len(prt), LK.box([stood(d) for d in prt])) if prt else "",
            LK.fold("At reception, to be given · %d" % len(here), LK.box([stood(d) for d in here])) if here else "",
            LK.sec("To sign · %d" % len(sign), LK.box([LK.row(d["name"], LK.strip_of(d), LK.tests(d), right=two(d))
                                                       for d in sign]) if sign else "<div class='knone'>None.</div>", "gr",
                   "(optional)"),
            LK.foot()))
        return shell("Lab desk — NK Pathology", LS.header("Lab desk", "%s · %s" % (J.dm(J.today()), esc(display(u))))
                     + desk_tabs("desk") + "<div class='bd'>%s</div>" % body, lang="en")
    finally:
        c.close()


def _doc_row(d, u):
    """One report Dr Bhawna writes herself, outside Labmate: 'Report ready' sends it to the lab's hand-over list."""
    x = J.expected(d)
    line = ", ".join(d["doc"]) + " · %s" % (LK.doc((d["bill"] or {}).get("refby")) or "—")
    when = "no day given yet" if not x else ("was expected %s" if J.overdue(d) else "expected %s") % J.dm(x)
    return LK.row(d["name"], LK.strip_of(d), "%s · %s%s" % (line, when, " · the other tests are given" if d["part"] else ""),
                  "r" if J.overdue(d) else "", (LK.chip("URGENT", "R") if d["urgent"] else "") + LK.chip("Day %d" % LK.day_n(d), "B"),
                  below=_place_form(d, u, "desk"))


def _out_row(d):
    """One report outside / still to come, on Dr Bhawna's desk: where it is and the day it is expected."""
    chip, col, line = _place(d, en=True)
    return LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (LK.tests(d), line) if x), "r" if col == "R" else "b",
                  (LK.chip("URGENT", "R") if d["urgent"] else "") + LK.chip(chip, col))


def desk_kind(d):
    if d["srl_sent"] or J.goes_out(d):
        return "out"
    if d["no_test"]:
        return "notest"
    if d["late_min"]:
        return "late"
    return "long" if (d["variable"] or d["hours"] > 24) else "lab"


def desk_row(d):
    """One sample not printed yet, on Dr Bhawna's desk."""
    k, t = desk_kind(d), LK.tests(d)
    tag = LK.chip("URGENT", "R") if d["urgent"] else ""
    if k == "late":
        return LK.row(d["name"], LK.strip_of(d), "%s · promised %s" % (t, LK.promised(d)), "r",
                      tag + LK.chip("%s late" % late_s(d["late_min"]), "R"))
    if k == "notest":
        return LK.row(d["name"], LK.strip_of(d), t, "", tag + LK.chip("Test not entered", "A"))
    if k == "out":
        return LK.row(d["name"], LK.strip_of(d), "%s · %s" % (t, (
            "sent to %s %s" % ((d["proc"] or {}).get("lab") or "Agilus", LK.when(J.parse_t(d["srl_sent"]["at"])))) if d["srl_sent"] else
            "goes to %s" % J.away_labs(d)), "b",
            tag + LK.chip("Day %d" % LK.day_n(d), "B"))
    if k == "long":
        return LK.row(d["name"], LK.strip_of(d), "%s · %s" % (t, "no fixed time" if not d["due"] else "promised %s" %
                                                             LK.promised(d)), "b", tag + LK.chip("Day %d" % LK.day_n(d), "B"))
    return LK.row(d["name"], LK.strip_of(d), " · ".join(x for x in (t, ("promised %s" % LK.promised(d)) if d["due"] else "") if x),
                  "", tag)


def late_s(m):
    """'25 min' . '2 h' . '3 days' -- one short number."""
    return "%d min" % m if m < 60 else ("%d h" % (m // 60) if m < 48 * 60 else "%d days" % (m // 1440))


def ps_page():
    u = LS.user()
    if not may_desk(u):
        return closed("Lab desk")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Lab desk", ex)
    try:
        cards = []
        for place, nm in (("lab", "PSNK"), ("dth", "PSDTH")):
            p = J.ps_state(c, place)
            li = p["last_issue"]
            issue = ""
            if p["issue_due"]:
                issue = ("<div class='row'><input class='in' id='q%s' inputmode='numeric' value='50' style='max-width:90px'>"
                         "<button class='bt' onclick=\"jpost({a:'ps',k:'issue',place:'%s',qty:v('q%s')},this)\">Issue"
                         "</button></div>" % (place, place, place))
            cards.append("<div class='cd%s'><div class='ln'><b>%s · %s</b></div><div class='sm2'>%d used today%s%s"
                         "</div>%s</div>" % (" edge2" if p["issue_due"] else "", nm, ("in hand %d" % p["in_hand"]) if li or p["in_hand"] >= 0
                                             else "PS given not entered yet", p["used_today"],
                                             (" · last issue %s (%d)" % (J.dm(li[0]), li[1])) if li else
                                             " · no issue yet", (" · issue due — %d left" % p["in_hand"] if li else " · type how many are in hand and the %d already used, then Issue" % -p["in_hand"]
                                              if p["in_hand"] < 0 else "") if p["issue_due"] else "", issue))
        sp = J.ps_spoilt_open(c)
        sph = "".join("<div class='cd'><div class='ln'><b>1 PS spoilt · %s</b></div><div class='sm2'>marked by %s %s · %s"
                      "</div><div class='row'><button class='bt2' onclick=\"jpost({a:'ps',k:'reject',ref:%d},this)\">Not"
                      "</button><button class='bt' onclick=\"jpost({a:'ps',k:'approve',ref:%d},this)\">Approve</button>"
                      "</div></div>" % ("PSNK" if x["place"] == "lab" else "PSDTH", esc(x["who"]), x["at"][11:16],
                                        esc(x["note"] or "—"), x["id"], x["id"]) for x in sp)
        used = J.ps_used_today(c)
        uh = "".join("<div class='tl'><span>%s</span><span style='flex:1;margin-left:8px'>%s</span><span>%s · %s</span>"
                     "</div>" % (x["at"][11:16], esc(_who_sample(c, x)), "PSNK" if x["place"] == "lab" else "PSDTH",
                                 esc(x["who"] or "")) for x in used)
        m = {pl: J.ps_state(c, pl)["month"] for pl in ("lab", "dth")}
        mh = ("Used %d · PSNK %d · PSDTH %d · spoilt %d &nbsp; Issued %d" % (
            m["lab"]["used"] + m["dth"]["used"], m["lab"]["used"], m["dth"]["used"],
            m["lab"]["spoilt"] + m["dth"]["spoilt"], m["lab"]["issue"] + m["dth"]["issue"]))
        body = ("%s<section>%s<div class='sm2 mu'>The Issue button appears when 20 PS remain.</div></section>"
                "<section><h2 class='am'>Spoilt — to approve · %d</h2>%s</section><section><h2>Every PS used · today</h2>"
                "<div class='cd'>%s</div></section><section><h2 class='gr'>This month</h2><div class='cd sm2'>%s</div>"
                "<div class='sm2 mu'>A count that does not match the paper left on hand is shown here, never to staff as "
                "blame.</div></section>" % (preview_note(u), "".join(cards), len(sp),
                                            sph or "<div class='cd'>None.</div>", uh or "None yet.", mh))
        return shell("PS — NK Pathology", LS.header("PS", "%s · %s" % (J.dm(J.today()), esc(display(u)))) + desk_tabs("ps") +
                     "<div class='bd'>%s</div>" % body, lang="en")
    finally:
        c.close()


def _who_sample(c, x):
    if x["sample_id"]:
        s = J.sample(c, x["sample_id"])
        return "Lab No. %s" % s["lab_no"] if s else "—"
    if x["bkey"]:
        r = c.execute("SELECT srlno, name FROM bills WHERE source||'|'||refno=?", (x["bkey"],)).fetchone()
        return "Lab No. %s · %s" % (r[0], r[1]) if r else "—"
    return "—"


# --------------------------------------------------------------------------------------- his check page (English)
CHECK_CSS = ("body{font-family:system-ui,sans-serif;margin:0;background:#f4f6f8;color:#1b2430}.w{max-width:1100px;"
             "margin:0 auto;padding:14px}h1{font-size:20px;color:#0B5F5F;margin:4px 0}table{border-collapse:collapse;"
             "width:100%;background:#fff;font-size:14px}td,th{border:1px solid #e3e8ec;padding:5px 8px;text-align:left;"
             "vertical-align:top}th{background:#e8f3f3}.red td{background:#fdeeee}.amber td{background:#fff4dc}"
             ".green td{background:#eef8f2}.grey td{background:#f6f7f8}.mu{color:#56636f;font-size:13px}"
             ".tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:10px 0}.tile{background:#fff;"
             "border:1px solid #e3e8ec;border-radius:10px;padding:10px}.tile b{font-size:26px;display:block}"
             ".k{display:inline-block;padding:1px 8px;border-radius:8px;font-size:12px;margin-right:6px}"
             ".warn{background:#fff4dc;border:1px solid #e7c98a;border-radius:8px;padding:8px;margin:8px 0}"
             "a{color:#0B5F5F}.nav a{margin-right:10px}")


def check_page():
    u = LS.user()
    if not LS.is_owner(u):
        return Response("Not for this login.", status=403, mimetype="text/plain")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return Response("lab.db not readable (%s)" % type(ex).__name__, status=503, mimetype="text/plain")
    try:
        t = J.today()
        day = request.args.get("d") or t
        if not LS.ISO_RE.match(day) or day > t:
            day = t
        tiles, rows, seq = J.day_check(c, day)
        bulk = dict(tiles["bulk"])
        if "dthpc" not in bulk:                                           # S1408: the DTH laptop has its own copy
            nd = _sugar_n(day, DTH_DB)
            if nd:
                bulk["dthpc"] = nd
        bt = sum(bulk.values())
        bw = " · ".join("%s %d" % ("DTH laptop" if k == "dthpc" else "lab PC" if k == "labpc" else k, v)
                        for k, v in sorted(bulk.items()))
        tl = "".join("<tr class='%s'><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                     "<td>%s</td></tr>" % (r["color"], esc(r["lab_no"]), r["machine"], esc(r["name"] or "—"),
                                           esc(r["kind"]), esc(r["req"] or "empty"), esc(r["ref"] or "—"), esc(r["rec"]),
                                           esc(r["finding"])) for r in rows)
        al = J.alerts(c, "owner", day=day)
        alh = "".join("<li>%s · %s</li>" % (esc(a["at"][11:16]), esc(a["text"])) for a in al)
        nav = " ".join("<a href='%s?d=%s'>%s</a>" % (CHECK, d, J.dm(d)) for d in (
            (dt.date.fromisoformat(t) - dt.timedelta(days=i)).isoformat() for i in range(0, 8)))
        warn = "" if on() else ("<div class='warn'>Preview — the journey is OFF (finance setting lab.journey.on). "
                                "Reception still uses the old page; the old <a href='/finance/lab/slips'>Slips page</a> "
                                "stands until you switch.</div>")
        html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-"
                "width,initial-scale=1'><title>Your check — NK Pathology</title><style>%s</style></head><body><div "
                "class='w'><h1>Your check — today's slips vs Labmate · %s</h1>%s<div class='nav mu'>%s</div><div class='mu'>"
                "<span class='k' style='background:#fdeeee'>wrong entry</span><span class='k' style='background:#fff4dc'>"
                "to look at</span><span class='k' style='background:#eef8f2'>matched</span> read %s</div>"
                "<div class='tiles'><div class='tile'><b>%d</b>patients today (lab PC)</div><div class='tile'><b>%d</b>"
                "Ayushman sugar tests today, typed straight into Labmate (%s) — not on this list</div><div class='tile'>"
                "<b>%d</b>entered at reception · %d matched to Labmate</div><div class='tile'><b>%d</b>for you to look at"
                "</div></div>%s<table><tr><th>Lab No.</th><th>Machine</th><th>Name</th><th>Kind</th><th>Req. No "
                "(Labmate)</th><th>Ref. No</th><th>Reception entry</th><th>Finding</th></tr>%s</table>%s<p class='mu'>Not "
                "on this list, by rule: the Ayushman sugar tests typed straight into Labmate (%d, both machines) · DTH "
                "indoor cases with no slip · DTH dues · a camp.</p></div></body></html>" % (
                    CHECK_CSS, J.dm(day), warn, nav, J.now().strftime("%H:%M"), tiles["patients"], bt, esc(bw or "none"),
                    tiles["entered"], tiles["matched"], tiles["look"],
                    ("<div class='warn'><b>On your list</b><ul>%s</ul></div>" % alh) if alh else "",
                    tl or "<tr><td colspan=8>No patients yet.</td></tr>",
                    ("<p class='mu'>%s</p>" % esc(" · ".join(seq))) if seq else "", bt))
        return Response(html, mimetype="text/html", headers={"Cache-Control": "no-store"})
    finally:
        c.close()


# ============================================================================================================ api
def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def _codes(j):
    """The tests ticked on the form (S1425); nothing = the whole bill."""
    t = j.get("tests")
    return [str(x)[:12] for x in t[:40]] if isinstance(t, list) else None


def api():
    u = LS.user()
    if not (may_rec(u) or may_lab(u) or may_desk(u)):
        return _bad("चालू नहीं", 403)
    j = request.get_json(silent=True)
    if not isinstance(j, dict):
        return _bad("JSON only", 415)
    a = str(j.get("a") or "")
    owner = LS.is_owner(u)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return _bad("लैब का डेटा अभी नहीं मिला", 503)
    try:
        if a in ("save", "correct", "cancel", "handover", "still", "staff_paid", "book_add", "slip_cancel") and not may_rec(u):
            return _bad("ये आपके लिए नहीं", 403)
        if a == "save":
            sid, warn = J.save_sample(c, u, str(j.get("day") or ""), str(j.get("kind") or ""), j.get("lab"),
                                      slip=j.get("slip"), ipd=j.get("ipd"), receipt=j.get("receipt"), cash=j.get("cash"),
                                      upi=j.get("upi"), balance=j.get("balance"), urgent=bool(j.get("urgent")),
                                      tests_hint=str(j.get("tests") or "")[:120], confirm=bool(j.get("confirm")))
            if sid is None:
                return jsonify({"ok": False, "warn": warn})
            return jsonify({"ok": True, "id": sid, "warn": warn})
        if a == "correct":
            J.correct_sample(c, int(j.get("id")), u, slip=j.get("slip"), ipd=j.get("ipd"), receipt=j.get("receipt"),
                             owner=owner)
            return jsonify({"ok": True})
        if a == "cancel":
            J.cancel_sample(c, int(j.get("id")), u, owner=owner)
            return jsonify({"ok": True})
        if a == "tap":
            k = str(j.get("k") or "")
            allowed = {"lab_ok": may_lab, "lab_notok": may_lab, "lab_handed": may_lab, "srl_sent": may_lab,
                       "rec_received": may_rec, "signed": may_desk, "sign_back": may_desk}
            if k not in allowed or not allowed[k](u):
                return _bad("ये आपके लिए नहीं", 403)
            sid = j.get("sid")
            J.lab_tap(c, u, k, int(sid) if sid else None, (str(j.get("bk")) if j.get("bk") else None),
                      value=("ps" if j.get("v") == "ps" else None))
            return jsonify({"ok": True})
        if a == "handover":
            sid = j.get("sid")
            x = J.hand_over(c, u, int(sid) if sid else None, str(j.get("to") or "")[:40], time_hm=(j.get("time") or None),
                            bal_how=(j.get("bal") or None), bk=(str(j.get("bk")) if j.get("bk") else None)) or {}
            if x.get("left"):                                              # S1425: the server kept it on the list itself
                return jsonify({"ok": True, "left": x["left"]})
            if j.get("part"):
                J.part_left(c, u, int(sid) if sid else None, (str(j.get("bk")) if j.get("bk") else None), str(j.get("what") or "")[:60])
            return jsonify({"ok": True})
        if a == "made":                                                    # S1422: ready in our lab -- the lab or Dr Bhawna
            if not (may_lab(u) or may_desk(u)):
                return _bad("ये आपके लिए नहीं", 403)
            J.set_made(c, u, J.as_int(j.get("sid")), (str(j.get("bk")) if j.get("bk") else None), tests=_codes(j))
            return jsonify({"ok": True})
        if a == "test_is":                                                 # S1469: a test booked under another's name -- he or Dr Bhawna
            if not may_desk(u):
                return _bad("Not for this login", 403)
            import lab_one_exam as X                                       # noqa: PLC0415
            X.set_fix(J, c, u, J.as_int(j.get("sid")), (str(j.get("bk")) if j.get("bk") else None), str(j.get("code") or "")[:12], str(j.get("to") or "").strip()[:80])
            return jsonify({"ok": True})
        if a in ("place", "back"):                                         # S1421: reception, the lab and Dr Bhawna alike
            if not (may_rec(u) or may_lab(u) or may_desk(u)):
                return _bad("ये आपके लिए नहीं", 403)
            sid, bk = J.as_int(j.get("sid")), (str(j.get("bk")) if j.get("bk") else None)
            if a == "back":
                J.set_back(c, u, sid, bk, tests=_codes(j))
            else:
                J.set_place(c, u, sid, bk, str(j.get("lab") or ""), j.get("due"), tests=_codes(j))
            return jsonify({"ok": True})
        if a == "still":                                                   # S1421: the report is still with us
            sid = j.get("sid")
            J.report_kept(c, u, int(sid) if sid else None, (str(j.get("bk")) if j.get("bk") else None))
            return jsonify({"ok": True})
        if a == "staff_paid":                                              # S1418: one patient's money, never a sum alone
            paid, left = J.staff_paid(c, u, str(j.get("staff") or "")[:40], J.as_int(j.get("sid")), j.get("cash"), j.get("upi"))
            return jsonify({"ok": True, "paid": paid, "left": left})
        if a == "book_add":
            n = J.as_int(j.get("first"))
            fam = J.family_of(n) if n else None
            if not fam or fam[0] in J.ADMISSION_BOOKS:
                return _bad("ये नंबर किसी स्लिप बुक में नहीं")
            c.execute("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (?,?,?,?,?,?)",
                      (n, n + 99, fam[0], J.today(), u, J.stamp()))
            c.commit()
            return jsonify({"ok": True, "said": "%s · %d–%d" % (fam[0], n, n + 99)})
        if a == "slip_cancel":
            s = J.norm_num(j.get("slip"))
            if not s or not s.isdigit():
                return _bad("स्लिप नं. सही नहीं")
            c.execute("INSERT OR IGNORE INTO lab_slip_cancel (slip_no, who, at, note) VALUES (?,?,?,?)",
                      (s, u, J.stamp(), str(j.get("note") or "")[:80]))
            c.commit()
            return jsonify({"ok": True})
        if a == "ps":
            k = str(j.get("k") or "")
            if k == "spoilt" and not may_lab(u):
                return _bad("ये आपके लिए नहीं", 403)
            if k in ("issue", "approve", "reject") and not may_desk(u):
                return _bad("Not for this login", 403)
            J.ps_do(c, u, k, place=j.get("place"), qty=j.get("qty"), note=j.get("note"),
                    ref_id=(int(j.get("ref")) if j.get("ref") else None))
            return jsonify({"ok": True})
        if a == "seen":
            aid = int(j.get("id"))
            r = c.execute("SELECT to_whom FROM lab_alert WHERE id=?", (aid,)).fetchone()
            if not r:
                return _bad("not found")
            if not (owner or (r[0] == "reception" and may_rec(u)) or (r[0] == "bhawna" and may_desk(u))):
                return _bad("Not for this login", 403)
            J.alert_seen(c, aid, u)
            return jsonify({"ok": True})
        return _bad("unknown act")
    except (ValueError, TypeError) as ex:
        return _bad(str(ex) or "नहीं हुआ")
    finally:
        c.close()


# =====================================================================================================================
# S1297_LAB_ESTIMATE (kit 6 part a, NK Pathology, session 698, 14-Dec-2026) -- the Estimate tab on /finance/lab/r,
# + S1298 (same session): "often together" leaves out a report's sub-lines (a code under another code on the bill);
# short names keep "ESR (WGN)" whole. + S1299 (his 00:39): the discount also as any typed % or a rupee amount off
# (never more than the tests and MKA sets carry; never on an NK package); the sub-line rule ignores Labmate's unpriced
# group header.
# drawn from his mock-up V6_Estimate and his rulings of 13-Dec (20:13 the order: his MKA sets, then "often together",
# a search, then the packages; 20:17 the accordion, Fasting 10-12 h, the report time, WHEN now . tomorrow 7-9 . a date
# . home collection; 20:23 a discount only on single tests and the MKA sets, never on an NK package).
#   GET /finance/lab/r/estimate   reception (same logins as Samples) and the owner; prices from
#                                  lab_masters_page.estimate_rates() (decided rows . agreed rows . one-source rows
#                                  labelled . the MKA sets with a rate . the NK packages); report time from
#                                  lab_journey.hours_of (the masters page's agreed times, the keys card, Labmate's days);
#                                  "often together" = the commonest 2-4 item sets on the last 90 days' bills.
#   Print A5 (HP) prints the estimate alone. Nothing is saved: the page writes nothing (booking is part b).
# Everything above is unchanged; rec_tabs and attach are re-bound so the tab is a link and the route is mounted.
# =====================================================================================================================
import re as _re                                                          # noqa: E402

KIT_S1297 = "S1297_LAB_ESTIMATE"
EST = R + "/estimate"
DISCOUNTS = (0, 10, 20, 30)
OFTEN_DAYS = 90
FAST_RX = _re.compile(r"FASTING|\bLIPID|\bBSF\b|\bFBS\b|BLOOD SUGAR F|GLUCOSE.{0,12}F(?:ASTING)?\b|INSULIN.{0,12}F|HOMA")
PKG_GROUPS = (("Full body", ("MAIN WELLNESS",), ()), ("Fever", ("FEVER PANELS",), ()),
              ("Diabetic", ("DIABETIC CARE PANELS",), ("DIABET",)), ("Thyroid", ("THYROID PANELS",), ("THYROID",)))
OTHER_GROUP = "और पैकेज"
_OFTEN = {"sig": None, "out": []}

_rec_tabs_s1282 = rec_tabs


def rec_tabs(active, n_rep=None):
    a = [("samples", R, "Samples"), ("reports", R + "/reports", "Reports%s" % ((" %d" % n_rep) if n_rep else "")),
         ("books", R + "/books", "Slip books"), ("estimate", EST, "Estimate")]
    return "<div class='tabs'>%s</div>" % "".join("<a class='%s' href='%s'>%s</a>" % ("on" if k == active else "", h, w)
                                                    for k, h, w in a)


_attach_s1282 = attach


def attach(bp, fin_db_getter):
    _attach_s1282(bp, fin_db_getter)
    bp.add_url_rule(EST, "s1297_estimate", estimate_page)
    return bp


def _mp():
    import lab_masters_page as MP                                          # beside this file (lab_door mounts it too)
    return MP


def _is_code(s):
    return bool(_re.match(r"^G\d\d(S\d\d(T\d\d)?)?$", (s or "").strip()))


def often_together(c, codes_ok, days=OFTEN_DAYS, top=6):
    """[(codes tuple, bills)] -- the commonest sets of 2-4 priced items billed together in the last `days` days
    (cancelled bills and the Ayushman sugar bulk left out; a profile's members are not counted beside it)."""
    if not (J.has(c, "bill_tests") and J.has(c, "bills")):
        return []
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=days)).isoformat()
    sig = (since, c.execute("SELECT COUNT(*), MAX(rowid) FROM bill_tests").fetchone(), len(codes_ok))
    if _OFTEN["sig"] == sig:
        return _OFTEN["out"]
    J.test_master(c)
    members = J._TM["members"]
    per = {}
    for src, ref, srl, code in c.execute(
            "SELECT bt.source, bt.refno, b.srlno, bt.code FROM bill_tests bt JOIN bills b ON b.source = bt.source AND "
            "b.refno = bt.refno WHERE b.bill_date >= ? AND b.cancelled = 0", (since,)):
        if J.is_bulk(srl):
            continue
        per.setdefault((src, ref), set()).add(code)
    cnt = {}
    for codes in per.values():
        inside = set()
        for x in codes:
            if x.startswith("G00"):
                inside |= set(members.get(x) or [])
        keep = sorted(x for x in codes if x in codes_ok and x not in inside and
                      not any(x.startswith(p) for p in inside if _re.match(r"^G\d\dS\d\d$", p or "")) and
                      not any(y != x and x.startswith(y) and (y in codes_ok or len(y) == 6) for y in codes))
        # S1298/S1299: a report's sub-line is not an item -- a code under a PRICED code on the bill, or under a subgroup
        # billed whole; Labmate's unpriced group header (G01) on every bill does not count
        if 2 <= len(keep) <= 4:
            k = tuple(keep)
            cnt[k] = cnt.get(k, 0) + 1
    out = sorted(((k, n) for k, n in cnt.items() if n >= 2), key=lambda x: (-x[1], len(x[0]), x[0]))[:top]
    _OFTEN.update(sig=sig, out=out)
    return out


def est_model(c):
    """The Estimate screen's data: items [{i, n, r, k, f, h, s, t, mrp, g, why}] and the often-together sets."""
    MP = _mp()
    est = MP.estimate_rates(c)
    names, days = J.test_master(c)
    members = J._TM["members"]
    agreed, srl = J.tat_rules(c)
    by_name = {}
    for code, nm in names.items():
        by_name.setdefault(J.norm_name(nm), code)
    webf = {}
    for w in ((MP.sources().get("website") or {}).get("rows") or []):
        webf[MP.norm(w.get("key") or w.get("name"))] = str(w.get("fasting") or "").strip().lower() in ("yes", "y", "1")

    def nm_of(t):
        return names.get(t.strip(), t) if _is_code(t) else t

    def fast(n):
        v = webf.get(MP.norm(n))
        return v if v is not None else bool(FAST_RX.search((n or "").upper()))

    def hrs(n):
        code = by_name.get(J.norm_name(n))
        h = J.hours_of(n, days.get(code) if code else None, agreed)
        if code and code.startswith("G00") and h == J.DEFAULT_HOURS and members.get(code):
            h = max([J.hours_of(names.get(m) or m, days.get(m), agreed) for m in members[code]] + [h])
        return h

    items = []
    for e in est:
        k = e["kind"]
        rate = MP.num(e.get("rate"))
        if not rate:
            continue
        it = {"i": len(items), "n": e["name"], "r": rate, "k": k, "c": e["code"], "why": e.get("how") or ""}
        if k in ("test", "profile"):
            lmn = names.get(e["code"]) or e["name"]
            it["h"] = hrs(lmn)
            if e["code"].startswith("G00") and members.get(e["code"]) and it["h"] == J.DEFAULT_HOURS:
                it["h"] = max([J.hours_of(names.get(m) or m, days.get(m), agreed) for m in members[e["code"]]] + [it["h"]])
            it["f"] = bool(e.get("fasting")) or fast(lmn) or fast(e["name"])
            it["s"] = J.norm_name(lmn) in srl
            it["t"] = []
        else:
            ts = [nm_of(str(t)) for t in (e.get("tests") or []) if str(t).strip()]
            it["t"] = ts
            it["h"] = max([hrs(t) for t in ts] or [J.DEFAULT_HOURS])
            it["f"] = any(fast(t) for t in ts) or bool(FAST_RX.search(e["name"].upper()))
            it["s"] = any(J.norm_name(t) in srl for t in ts)
            if k == "package":
                it["mrp"] = MP.num(e.get("mrp")) or 0
                it["tt"] = e.get("tests_text") or ""
                sec, cat = (e.get("section") or "").upper(), (e.get("category") or "").upper()
                g = OTHER_GROUP
                for gn, secs, cats in PKG_GROUPS:
                    if sec in secs or any(x in cat for x in cats):
                        g = gn
                        break
                it["g"] = g
        items.append(it)
    by_code = dict((x["c"], x["i"]) for x in items if x["k"] in ("test", "profile"))
    often = [([by_code[x] for x in combo], n) for combo, n in often_together(c, set(by_code))]
    return items, often


EST_CSS = (".est .names button{min-width:0}.est .bt2.off{opacity:.45}.hit{display:flex;gap:8px;align-items:center;"
           "padding:8px 4px;border-bottom:1px solid #eef1f3;cursor:pointer}.hit:hover{background:#f4f8f8}"
           ".line{display:flex;gap:8px;align-items:center;padding:6px 0;border-bottom:1px solid #eef1f3}"
           ".tag{font-size:11px;border-radius:6px;padding:1px 6px;background:#e8f3f3;color:#0B5F5F;font-weight:700}"
           ".tag.p{background:#efe8f7;color:#5b3d8a}.pk{border:1px solid #c9d2da;border-radius:10px;padding:8px;margin:6px 0;"
           "background:#fff}.strike{text-decoration:line-through;color:#8a9098}.save{color:#1f6b45;font-weight:700}"
           "details.grp>summary{font-weight:700;padding:8px 0;cursor:pointer}.tot{font-size:20px;font-weight:800}"
           "#slip{display:none}@page{size:A5;margin:8mm}@media print{body *{visibility:hidden!important}"
           "#slip,#slip *{visibility:visible!important}#slip{display:block!important;position:absolute;left:0;top:0;"
           "width:100%;font-family:system-ui,sans-serif;color:#000}#slip table{width:100%;border-collapse:collapse}"
           "#slip td{padding:3px 0;border-bottom:1px solid #ccc;font-size:13px}#slip .r{text-align:right}}")

EST_JS = r"""
var CART=[],DISC=0,DAMT=0,WHEN='now';
function inr(x){return '₹'+Math.round(x).toLocaleString('en-IN')}
function hrs(h){if(h>=24){var d=Math.round(h/24);return '~'+d+' दिन';}return '~'+Math.max(1,Math.round(h))+' घं';}
function add(i){if(CART.indexOf(i)<0){CART.push(i);}draw();}
function addMany(a){a.forEach(function(i){if(CART.indexOf(i)<0)CART.push(i)});draw();}
function rm(i){CART=CART.filter(function(x){return x!==i});draw();}
function dOff(){var b=document.querySelectorAll('#dsc button');for(var k=0;k<b.length;k++){b[k].classList.remove('on')}}
function disc(p,el){DISC=p;DAMT=0;dOff();if(el){el.classList.add('on')}var a=document.getElementById('dp'),b=document.getElementById('da');
 if(a){a.value=''}if(b){b.value=''}draw();}
function discP(){var x=parseFloat(v('dp'));dOff();DAMT=0;var b=document.getElementById('da');if(b){b.value=''}
 DISC=(x>0&&x<=100)?x:0;draw();}
function discA(){var x=parseFloat(v('da'));dOff();DISC=0;var a=document.getElementById('dp');if(a){a.value=''}
 DAMT=(x>0)?x:0;draw();}
function dLabel(){return DAMT?('₹'+Math.round(DAMT).toLocaleString('en-IN')):(DISC+'%');}
function when(w,el){WHEN=w;var b=document.querySelectorAll('#wh button');for(var k=0;k<b.length;k++){b[k].classList.remove('on')}
 if(el){el.classList.add('on')}show('wd',w==='date');show('wa',w==='home');draw();}
var HI=[['बुखार','fever'],['शुगर','sugar'],['थायरॉइड','thyroid'],['थायराइड','thyroid'],['लिवर','liver'],['किडनी','kidney'],['विटामिन','vitamin'],['हड्डी','bone'],['खून','blood'],['पेशाब','urine'],['यूरिन','urine'],['डेंगू','dengue'],['मलेरिया','malaria']];
function nq(s){s=String(s||'').toLowerCase().replace(/\./g,'');HI.forEach(function(x){s=s.split(x[0]).join(' '+x[1]+' ')});return s.replace(/[^a-z0-9+\u0900-\u097f]+/g,' ').trim()}
function nm(x){return (x.d||x.n).replace(/ for (DTH|walk-ins?)/i,'')}
function putin(i){add(i);var q=document.getElementById('q');q.value='';find();document.getElementById('cart').scrollIntoView({block:'nearest'})}
function find(){var q=nq(v('q')),ws=q.split(' '),o=document.getElementById('hits'),h='',L=[];
 if(!q){o.innerHTML='';return;}var ok=function(st){return IT.filter(function(x){if(x.h2)return false;x.q=x.q||' '+nq((x.d||'')+' '+x.n+' '+(x.w||'')+' '+x.c)+' ';return ws.every(function(w){return x.q.indexOf((st?' ':'')+w)>=0})})};
 L=ok(1);if(!L.length){L=ok(0)}if(ws.length>1&&!L.some(function(x){return x.k!=='package'})){var all=ws.filter(function(w){return w.length>2});L=L.concat(IT.filter(function(x){return !x.h2&&x.k!=='package'&&all.some(function(w){return (' '+nq((x.d||'')+' '+x.n)+' '+nq(x.w||'').split(' ').slice(0,12).join(' ')).indexOf(' '+w)>=0})}))}var rk=function(x){var a=' '+nq(x.d||x.n)+' ';return a.indexOf(' '+q+' ')===0?0:a.indexOf(' '+q)===0?1:ws.every(function(w){return a.indexOf(' '+w)>=0})?2:x.k==='package'?4:3};
 L.map(function(x,i){return [rk(x),i,x]}).sort(function(a,b){return a[0]-b[0]||a[1]-b[1]}).slice(0,14).forEach(function(y){var x=y[2];{h+="<div class='hit' onclick='putin("+x.i+")'><span class='f1'>"+esc(x.d||x.n)+
  (x.k==='package'?" <span class='tag p'>पैकेज</span>":(x.k==='mka'?" <span class='tag'>MKA</span>":""))+
  (x.s?" <span class='hint'>बाहर जाता है</span>":"")+"</span><b>"+inr(x.r)+"</b></div>";}});
 o.innerHTML=h||"<div class='hint'>नहीं मिला — नाम का कोई हिस्सा लिखें</div>";}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function calc(){var sub=0,dsb=0,f=false,h=0,hn='',srl=false;CART.forEach(function(i){var x=IT[i];sub+=x.r;
 if(x.k!=='package'){dsb+=x.r;}if(x.f){f=true;}if(x.h>h){h=x.h;hn=x.d||x.n;}if(x.s){srl=true;}});
 var d=DAMT?Math.min(Math.round(DAMT),dsb):Math.round(dsb*DISC/100);return {sub:sub,d:d,amt:sub-d,f:f,h:h,hn:hn,srl:srl};}
function tmrw(){var d=new Date(Date.now()+86400000);return ('0'+d.getDate()).slice(-2)+'-'+('0'+(d.getMonth()+1)).slice(-2);}
function whenText(){if(WHEN==='now'){var d=new Date();return 'अभी · '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);}
 if(WHEN==='tom'){return 'कल सुबह · '+tmrw()+' · 7–9 बजे';}
 if(WHEN==='date'){var t=v('wdt');return 'तारीख़ · '+(t?t.split('-').reverse().join('-'):'—');}
 return 'Home collection · '+(v('wad')||'Address —')+(v('wtm')?(' · '+v('wtm')):'');}
function draw(){var o=document.getElementById('cart'),c=calc();
 if(!CART.length){o.innerHTML="<div class='hint'>ऊपर टेस्ट खोजें, या नीचे से सेट / पैकेज चुनें।</div>";show('after',0);return;}
 show('after',1);var h='';CART.forEach(function(i){var x=IT[i];h+="<div class='line'><span class='f1'>"+esc(x.d||x.n)+
  (x.k==='package'?" <span class='tag p'>NK पैकेज · no discount</span>":(x.k==='mka'?" <span class='tag'>MKA सेट</span>":""))+
  (x.t&&x.t.length&&x.k!=='package'?"<div class='hint'>"+esc(x.t.join(' · '))+"</div>":"")+"</span><b>"+inr(x.r)+
  "</b><button class='x' onclick='rm("+i+")'>✕</button></div>";});
 h+="<div class='line'><span class='f1'>Total</span><b>"+inr(c.sub)+"</b></div>";
 if(c.d){h+="<div class='line'><span class='f1'>Discount "+dLabel()+" <span class='hint'>(सिर्फ़ टेस्ट और MKA सेट पर)</span></span><b>−"+inr(c.d)+"</b></div>";}
 h+="<div class='line'><span class='f1'><b>Amount</b></span><span class='tot'>"+inr(c.amt)+"</span></div>";o.innerHTML=h;
 document.getElementById('fx').innerHTML=c.f?"<b>Fasting ज़रूरी</b> — 10–12 घं खाली पेट":"Fasting ज़रूरी नहीं";
 document.getElementById('rp').innerHTML="<b>रिपोर्ट</b> "+hrs(c.h)+" में"+(c.hn?" <span class='hint'>(सबसे लंबा: "+esc(c.hn)+")</span>":"")+
  (c.srl?" <span class='hint'>· बाहर जाने वाला टेस्ट शामिल</span>":"");
 var nw=document.getElementById('nw'),d=new Date();if(WHEN==='now'&&c.f){nw.style.display='block';nw.textContent='अभी '+
  ('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)+' — fasting वाले टेस्ट 10–12 घं खाली पेट; कल सुबह 7–9 बेहतर';}
 else{nw.style.display='none';}
 var t=document.getElementById('wt1');if(t){t.textContent='कल सुबह · '+tmrw()+' · 7–9';}}
function slip(){var c=calc(),d=new Date(),r='';CART.forEach(function(i){var x=IT[i];r+="<tr><td>"+esc(nm(x))+(x.t&&x.t.length?
 "<div style='font-size:11px;color:#444'>"+esc((x.tt||x.t.join(' · ')))+"</div>":"")+"</td><td class='r'>"+inr(x.r)+"</td></tr>";});
 r+="<tr><td>Total</td><td class='r'>"+inr(c.sub)+"</td></tr>"+(c.d?"<tr><td>Discount "+dLabel()+"</td><td class='r'>−"+inr(c.d)+
 "</td></tr>":"")+"<tr><td><b>Amount</b></td><td class='r'><b>"+inr(c.amt)+"</b></td></tr>";
 document.getElementById('slip').innerHTML="<div style='font-size:18px;font-weight:800'>NK Pathology</div><div>Estimate · अनुमान · "+
  ('0'+d.getDate()).slice(-2)+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+d.getFullYear()+"</div><table>"+r+"</table><p>"+
  (c.f?"Fasting: 10–12 घंटे खाली पेट आएँ":"Fasting ज़रूरी नहीं")+"<br>Report: "+hrs(c.h)+" में<br>Sample: "+esc(whenText())+
  "</p><div style='font-size:11px'>यह अनुमान है — बिल लैब में बनेगा।</div>";window.print();}
"""


def _pkg_card(x):
    save = ""
    if x.get("mrp") and x["mrp"] > x["r"]:
        save = ("<span class='strike'>%s</span> <b>%s</b> <span class='save'>%d%% बचत</span>"
                % (J.inr(x["mrp"]), J.inr(x["r"]), int(round((x["mrp"] - x["r"]) * 100.0 / x["mrp"]))))
    else:
        save = "<b>%s</b>" % J.inr(x["r"])
    tl = x.get("tt") or " · ".join(x.get("t") or [])
    hr = x["h"]
    rep = ("~%d दिन" % int(round(hr / 24.0))) if hr >= 24 else ("~%d घं" % max(1, int(round(hr))))
    return ("<div class='pk'><div class='row'><b class='f1'>%s</b><span>%s</span></div><div class='hint'>%s</div>"
            "<div class='sm2'>%s · रिपोर्ट %s%s</div><div class='row'><span class='hint f1'>NK पैकेज — रेट पहले से कम, कोई और "
            "discount नहीं</span><button class='bt' onclick='add(%d)'>जोड़ें</button></div></div>" % (
                esc(x["n"]), save, esc(tl), "<b>Fasting ज़रूरी</b> (10–12 घं)" if x["f"] else "Fasting नहीं", rep,
                " · बाहर जाने वाला टेस्ट शामिल" if x["s"] else "", x["i"]))


def estimate_page():
    u = LS.user()
    if not may_rec(u):
        return closed("Reception — Lab")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Reception — Lab", ex)
    try:
        try:
            items, often = est_model(c)
        except Exception as ex:                                            # noqa: BLE001
            return broken("Reception — Lab", ex)
        mka = [x for x in items if x["k"] == "mka"]
        mka_btn = []
        MP = _mp()
        priced = set(x["n"] for x in mka)
        for nm in MP.MKA_SETS:
            x = next((y for y in mka if y["n"] == nm), None)
            if x:
                mka_btn.append("<button class='bt2' onclick='add(%d)'>%s · %s</button>" % (x["i"], esc(nm), J.inr(x["r"])))
            elif nm not in priced:
                mka_btn.append("<button class='bt2 off' disabled title='rates page'>%s · रेट नहीं</button>" % esc(nm))
        oft = "".join("<button class='bt2' onclick='addMany(%s)'>%s · %s</button>" % (
            json.dumps(ids), esc(" + ".join(_short_name(_card(items[i])) for i in ids)), J.inr(sum(items[i]["r"] for i in ids)))
            for ids, _n in often)
        groups = []
        for gn in [g[0] for g in PKG_GROUPS] + [OTHER_GROUP]:
            ps = [x for x in items if x["k"] == "package" and x.get("g") == gn]
            if ps:
                groups.append("<details class='grp'%s><summary>%s · %d</summary>%s</details>" % (
                    " open" if gn == "Full body" else "", esc(gn), len(ps), "".join(_pkg_card(x) for x in ps)))
        npk = sum(1 for x in items if x["k"] == "package")
        top = ("<section><div class='cd est'><label class='lbl' for='q'>टेस्ट या पैकेज ढूँढें</label><input class='in' id='q' type='search' oninput='find()' "
               "placeholder='CBC, Vit D, TSH …' style='width:100%;min-height:52px;font-size:18px' autocomplete='off' autocapitalize='none'><div id='hits'></div></div></section>")
        sets = ("<section><details class='cd' id='mka'><summary><b>MKA सेट ▾</b> <span class='hint'>%d · discount लगता है%s</span></summary><div class='names' style='margin-top:8px'>%s</div>%s</details></section>" % (
                   len(mka_btn), " · अक्सर साथ" if oft else "", "".join(mka_btn), ("<div class='lbl'>अक्सर साथ <span class='hint'>(पिछले %d दिन)</span></div><div "
                                      "class='names'>%s</div>" % (OFTEN_DAYS, oft)) if oft else ""))
        pk = ("<section><details class='cd'><summary><b>पैकेज ▾</b> <span class='hint'>%d · NK पैकेज — रेट पहले से कम, "
              "कोई और discount नहीं</span></summary>%s</details></section>" % (npk, "".join(groups) or
                                                                             "<div class='hint'>अभी कोई पैकेज नहीं</div>"))
        disc = "".join("<button class='bt2%s' onclick='disc(%d,this)'>%s</button>" % (
            " on" if p == 0 else "", p, "No discount" if p == 0 else "%d%%" % p) for p in DISCOUNTS) + (
            "<input class='in' id='dp' inputmode='decimal' placeholder='%' style='max-width:70px' oninput='discP()'>"
            "<input class='in' id='da' inputmode='numeric' placeholder='₹ off' style='max-width:90px' oninput='discA()'>")
        whens = ("<button class='bt2 on' onclick=\"when('now',this)\">अभी</button><button class='bt2' onclick=\"when('tom',"
                 "this)\"><span id='wt1'>कल सुबह · 7–9</span></button><button class='bt2' onclick=\"when('date',this)\">"
                 "तारीख़ चुनें</button><button class='bt2' onclick=\"when('home',this)\">Home collection</button>")
        cart = ("<section><div class='cd'><h2 style='margin:0 0 4px'>Estimate</h2><div id='cart'></div><div id='after' "
                "style='display:none'><div class='lbl'>Discount</div><div class='names' id='dsc'>%s</div><div class='sm2' "
                "id='fx'></div><div class='sm2' id='rp'></div><div class='lbl'>सैंपल कब?</div><div class='names' id='wh'>%s"
                "</div><div id='wd' style='display:none'><input class='in' type='date' id='wdt' onchange='draw()'></div>"
                "<div id='wa' style='display:none'><input class='in' id='wad' placeholder='Address' style='width:100%%'>"
                "<input class='in' id='wtm' placeholder='Time' style='max-width:140px'></div><div class='warn' id='nw' "
                "style='display:none'></div><div class='row'><button class='bt' onclick='slip()'>Print A5 (HP)</button>"
                "<button class='bt2 off' disabled title='next step'>बुक करें → (जल्द)</button></div></div></div></section>"
                % (disc, whens))
        data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
        script = "<script>var IT=%s;%s;draw();</script>" % (data, EST_JS)
        r = shell("Estimate — NK Pathology", rec_head(u) + rec_tabs("estimate", len(_to_give(c))) +
                  "<div class='bd'>%s%s%s%s%s</div><div id='slip'></div>%s" % (preview_note(u), top, cart, sets, pk, script))
        r.set_data(r.get_data(as_text=True).replace("</style>", EST_CSS + "</style>", 1))
        return r
    finally:
        c.close()


def _card(x):
    """S1472: an item of the Estimate or of a booking by its card's name; a package keeps its own."""
    import lab_one_exam as X
    return X.card(x.get("n"), x.get("c")) if x.get("k") in (None, "test", "profile") else x.get("n")


def _short_name(n):
    import lab_one_exam as X                                               # S1469: an old booking too
    s = (X.say(n) or "").strip()
    m = _re.search(r"\(([A-Za-z0-9 ]{2,8})\)\s*$", s)
    if m and len(s[:m.start()].strip()) > 12:                            # S1298: "ESR (WGN)" stays whole
        return m.group(1).strip()
    return s if len(s) <= 24 else s[:22] + "…"


# =====================================================================================================================
# S1302_LAB_ESTIMATE_BOOK (kit 6 part b, NK Pathology, session 699, 14-Dec-2026) -- "बुक करें" on the Estimate, from his
# mock-up V6_Estimate and the S691 plan (kit 6: "बुक करें" -> the Samples card pre-filled; a future booking shows as
# "आने वाले"). ONE APPENDED BLOCK; everything above is unchanged; estimate_page, samples_page and api are re-bound (attach
# reads them when lab_door calls it, after this import).
#   * Estimate: "बुक करें →" with Name and Mobile (both needed for a later day; nothing needed for "अभी"). The server
#     prices the basket again from the same rate table (never the page's figures; a changed rate refuses with "पेज फिर से
#     खोलें") and keeps it in lab.db's new table lab_booking (items, total, discount, amount, fasting, when, who).
#       - अभी -> straight to Samples with the card pre-filled: the tests and the amount shown, the amount in Cash ₹, the
#         next Lab No. as always; reception types the slip and Saves -- the booking is then "arrived" with its sample.
#       - कल सुबह / a date / Home collection -> kept for that day (a date and, for home, the address are needed).
#   * Samples: "आने वाले" -- today's open bookings (and any open from the last 7 days), each with its tests, amount,
#     fasting and when; one tap "आ गए → Lab No." opens the card pre-filled; "रद्द" (two taps) cancels. Later days fold.
# Writes only lab_booking rows (and, at Save, the sample exactly as before). Labmate is never written.
# =====================================================================================================================
import math as _math                                                      # noqa: E402
import re                                                                 # noqa: E402

KIT6B = "S1302_LAB_ESTIMATE_BOOK"
BOOK_SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_booking (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, slot TEXT"
               " NOT NULL, name TEXT, mobile TEXT, address TEXT, time_text TEXT, items TEXT NOT NULL, total REAL, discount"
               " REAL, disc_text TEXT, amount REAL NOT NULL, fasting INTEGER NOT NULL DEFAULT 0, who TEXT, at TEXT, state"
               " TEXT NOT NULL DEFAULT 'open', sample_id INTEGER, done_by TEXT, done_at TEXT)")
BK_COLS = ("id", "day", "slot", "name", "mobile", "address", "time_text", "items", "total", "discount", "disc_text", "amount",
           "fasting", "who", "at", "state", "sample_id", "done_by", "done_at")
BOOK_AHEAD = 60
BOOK_LOOKBACK = 7
SLOT_WORD = {"now": "अभी", "tom": "कल सुबह · 7–9", "date": "तारीख़", "home": "Home collection"}


def _rnd(x):
    return int(_math.floor(float(x) + 0.5))


def _bk_has(c):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_booking'").fetchone())


def _bk_rows(c, where, args=()):
    if not _bk_has(c):
        return []
    out = []
    for r in c.execute("SELECT %s FROM lab_booking WHERE %s ORDER BY day, id" % (", ".join(BK_COLS), where), args):
        d = dict(zip(BK_COLS, r))
        try:
            d["its"] = json.loads(d["items"] or "[]")
        except ValueError:
            d["its"] = []
        out.append(d)
    return out


def _bk_one(c, bid):
    r = _bk_rows(c, "id=?", (bid,)) if bid else []
    return r[0] if r else None


def bk_price(c, codes, dp=0, da=0):
    """The basket priced on the server from the Estimate's own rate table: (items, total, discount, amount, text, fasting).
    The discount as the page does it: only on tests and MKA sets, never more than they carry, never on an NK package."""
    items, _often = est_model(c)
    by = dict((x["c"], x) for x in items)
    sel = []
    for k in codes or []:
        x = by.get(str(k))
        if x is None:
            raise ValueError("रेट लिस्ट बदल गई — Estimate फिर से खोलें")
        if x not in sel:
            sel.append(x)
    if not sel:
        raise ValueError("पहले टेस्ट, सेट या पैकेज चुनें")
    sub = sum(x["r"] for x in sel)
    dsb = sum(x["r"] for x in sel if x["k"] != "package")
    try:
        dp, da = float(dp or 0), float(da or 0)
    except (TypeError, ValueError):
        raise ValueError("Discount सही नहीं")
    if da > 0:
        d, txt = min(_rnd(da), dsb), "₹%d" % _rnd(da)
    elif 0 < dp <= 100:
        d, txt = _rnd(dsb * dp / 100.0), ("%g%%" % dp)
    else:
        d, txt = 0, ""
    keep = [{"c": x["c"], "n": x["n"], "r": x["r"], "k": x["k"]} for x in sel]
    return keep, sub, d, sub - d, txt, any(x.get("f") for x in sel)


def _bk_day(slot, date_s):
    t = dt.date.fromisoformat(J.today())
    if slot == "now":
        return t.isoformat()
    if slot == "tom":
        return (t + dt.timedelta(days=1)).isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_s or ""):
        raise ValueError("तारीख़ चुनें")
    d = dt.date.fromisoformat(date_s)
    if d < t or d > t + dt.timedelta(days=BOOK_AHEAD):
        raise ValueError("तारीख़ आज से %d दिन के अंदर" % BOOK_AHEAD)
    return d.isoformat()


def book(c, who, j):
    """Store one booking from the Estimate -> (id, day). Raises ValueError with the staff's words."""
    slot = str(j.get("slot") or "")
    if slot not in SLOT_WORD:
        raise ValueError("सैंपल कब?")
    keep, sub, d, amt, txt, fast = bk_price(c, j.get("items") or [], j.get("dp"), j.get("da"))
    if j.get("amt") is not None and str(j.get("amt")).strip() != "":
        try:
            if abs(float(j.get("amt")) - amt) > 0.5:
                raise ValueError("रेट बदल गया — Estimate फिर से खोलें")
        except (TypeError, ValueError) as ex:
            raise ValueError(str(ex) if "रेट" in str(ex) else "रेट बदल गया — Estimate फिर से खोलें")
    day = _bk_day(slot, str(j.get("date") or ""))
    name = re.sub(r"\s+", " ", str(j.get("name") or "")).strip()[:60]
    mob = re.sub(r"\D", "", str(j.get("mob") or ""))[-10:]
    if j.get("mob") and not re.fullmatch(r"[6-9]\d{9}", mob):
        raise ValueError("Mobile 10 अंक")
    if slot != "now" and len(name) < 2:
        raise ValueError("नाम लिखें")
    addr = re.sub(r"\s+", " ", str(j.get("addr") or "")).strip()[:160]
    tm = re.sub(r"\s+", " ", str(j.get("time") or "")).strip()[:40]
    if slot == "home" and len(addr) < 4:
        raise ValueError("Address लिखें")
    c.execute(BOOK_SCHEMA)
    c.execute("INSERT INTO lab_booking (day, slot, name, mobile, address, time_text, items, total, discount, disc_text, amount,"
              " fasting, who, at, state) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'open')",
              (day, slot, name or None, mob or None, (addr or None) if slot == "home" else None, tm or None,
               json.dumps(keep, ensure_ascii=False), sub, d, txt or None, amt, 1 if fast else 0, who, J.stamp()))
    bid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    return bid, day


def _bk_when(b):
    w = SLOT_WORD.get(b["slot"], b["slot"])
    if b["slot"] in ("date", "home"):
        w = "%s · %s" % (w, J.dm(b["day"]))
    if b["slot"] == "home" and b.get("address"):
        w += " · " + b["address"]
    if b.get("time_text"):
        w += " · " + b["time_text"]
    return w


def _bk_tests(b):
    return " · ".join(_short_name(_card(x)) for x in b["its"])


BK_CSS = (".bk{border-left:4px solid #0F6E78}.bk .ln{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}"
          ".bk .f1{flex:1}.bk .amt{font-weight:800;font-size:17px}.chipf{display:inline-block;font-size:12px;padding:1px 7px;"
          "border-radius:9px;background:#FDEBD8;color:#7A4510}.pre{background:#EAF4F5;border:1px solid #9FC6CC;border-radius:8px;"
          "padding:10px 12px;margin-bottom:10px}.bkx.arm{background:#B3261E;color:#fff;border-color:#B3261E}")


def _bk_card(b, today_s):
    late = b["day"] < today_s
    mob = ("<a href='tel:%s'>%s</a>" % (esc(b["mobile"]), esc(b["mobile"]))) if b.get("mobile") else ""
    return ("<div class='cd bk'><div class='ln'><b class='f1'>%s%s</b><span class='amt'>%s</span></div><div class='sm2'>%s"
            "</div><div class='sm2 mu'>%s%s%s</div><div class='row' style='margin-top:6px'><a class='bt' href='%s?bk=%d'>"
            "आ गए → Lab No.</a><button class='bt2 bkx' onclick=\"bkx(this,%d)\">रद्द</button></div></div>" % (
                esc(b.get("name") or "—"), (" <span class='chipf'>%s से</span>" % esc(J.dm(b["day"]))) if late else "",
                J.inr(b["amount"]), esc(_bk_tests(b)), esc(_bk_when(b)),
                (" · " + mob) if mob else "", " · <span class='chipf'>Fasting</span>" if b["fasting"] else "", R, b["id"],
                b["id"]))


def _bk_section(c):
    t = J.today()
    since = (dt.date.fromisoformat(t) - dt.timedelta(days=BOOK_LOOKBACK)).isoformat()
    now = _bk_rows(c, "state='open' AND day>=? AND day<=?", (since, t))
    later = _bk_rows(c, "state='open' AND day>?", (t,))
    if not now and not later:
        return ""
    lat = ""
    if later:
        lat = ("<details class='cd'><summary><b>आगे की बुकिंग · %d</b></summary>%s</details>" % (
            len(later), "".join("<div class='sm2' style='padding:4px 0;border-bottom:1px solid #eee'><b>%s</b> · %s · %s · %s"
                                "</div>" % (esc(J.dm(b["day"])), esc(b.get("name") or "—"), esc(_bk_tests(b)),
                                            J.inr(b["amount"])) for b in later)))
    return ("<section><h2>आने वाले · %d</h2>%s%s</section>" % (len(now), "".join(_bk_card(b, t) for b in now) or
                                                              "<div class='cd'>आज कोई नहीं।</div>", lat))


BK_JS = r"""
function bkx(el,id){if(el.getAttribute('data-arm')){jpost({a:'book_cancel',id:id},el);return}
 el.setAttribute('data-arm','1');el.classList.add('arm');el.textContent='हाँ, रद्द करें'}
"""

EST_BK_JS = r"""
function when(w,el){WHEN=w;var b=document.querySelectorAll('#wh button');for(var k=0;k<b.length;k++){b[k].classList.remove('on')}
 if(el){el.classList.add('on')}show('wd',w==='date'||w==='home');show('wa',w==='home');draw();}
function book(el){if(!CART.length){return}var c=calc();var e=document.getElementById('err');if(e){e.style.display='none'}
 jpost({a:'book',items:CART.map(function(i){return IT[i].c}),dp:DISC,da:DAMT,slot:WHEN,date:v('wdt'),addr:v('wad'),
  time:v('wtm'),name:v('bkn'),mob:v('bkm'),amt:c.amt},el,function(j){if(j.go){location.href=j.go;return}
  var o=document.getElementById('bkok');o.style.display='block';o.textContent=j.said||'बुक हो गया';CART=[];draw();
  if(el){el.disabled=false}})}
"""

_estimate_page_s1297 = estimate_page


def estimate_page():
    r = _estimate_page_s1297()
    if getattr(r, "status_code", 200) != 200 or not hasattr(r, "get_data"):
        return r
    h = r.get_data(as_text=True)
    old_btn = "<button class='bt2 off' disabled title='next step'>बुक करें → (जल्द)</button>"
    if old_btn not in h:
        return r
    h = h.replace(old_btn, "<button class='bt' onclick='book(this)'>बुक करें →</button>", 1)
    h = h.replace("<div class='warn' id='nw' ",
                  "<div class='lbl'>Name · Mobile <span class='hint'>(बाद के दिन के लिए ज़रूरी · अभी के लिए नहीं)</span></div>"
                  "<div class='row'><input class='in' id='bkn' placeholder='Name' maxlength='60' style='flex:1;min-width:150px'>"
                  "<input class='in' id='bkm' inputmode='numeric' placeholder='Mobile' maxlength='10' style='max-width:150px'>"
                  "</div><div class='err' id='err' style='display:none'></div><div class='msg' id='bkok' style='display:none'>"
                  "</div><div class='warn' id='nw' ", 1)
    h = (h.replace("</body>", "<script>%s</script></body>" % EST_BK_JS, 1) if "</body>" in h else
         h + "<script>%s</script>" % EST_BK_JS)
    r.set_data(h)
    return r


_samples_page_s1282 = samples_page


def samples_page():
    r = _samples_page_s1282()
    u = LS.user()
    if getattr(r, "status_code", 200) != 200 or not hasattr(r, "get_data") or not may_rec(u):
        return r
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return r
    try:
        sec = _bk_section(c)
        b = _bk_one(c, J.as_int(request.args.get("bk"))) if request.args.get("bk") else None
    finally:
        c.close()
    h = r.get_data(as_text=True)
    if b is not None and b["state"] == "open" and "{a:'save',kind:'lab'," in h:
        pre = ("<div class='pre'><div class='lbl'>Estimate से · %s</div><div><b>%s</b></div><div class='sm2'>%s</div>"
               "<div class='sm2'>Total %s%s · <b>Amount %s</b>%s</div><div class='sm2 mu'>Amount Cash ₹ में भरा है — UPI हो "
               "तो बदलें। Slip no. लिखकर Save करें।</div></div>" % (
                   esc(_bk_when(b)), esc(b.get("name") or ""), esc(_bk_tests(b)), J.inr(b["total"]),
                   (" · Discount %s −%s" % (esc(b["disc_text"] or ""), J.inr(b["discount"]))) if b["discount"] else "",
                   J.inr(b["amount"]), " · <b>Fasting</b>" if b["fasting"] else ""))
        h = h.replace("<section><div class='cd'>", "<section><div class='cd'>" + pre, 1)
        h = h.replace("{a:'save',kind:'lab',", "{a:'save',bk:%d,kind:'lab'," % b["id"], 1)
        h = h.replace("id='cash' inputmode='numeric'", "id='cash' inputmode='numeric' value='%d'" % _rnd(b["amount"]), 1)
    elif b is not None and b["state"] != "open":
        h = h.replace("<section><div class='cd'>", "<section><div class='cd'><div class='warn'>ये बुकिंग %s है।</div>" % (
            "आ चुकी" if b["state"] == "arrived" else "रद्द"), 1)
    if sec:
        i = h.find("<section><h2>")
        if i >= 0:
            h = h[:i] + sec + h[i:]
    h = h.replace("</style>", BK_CSS + "</style>", 1)
    h = (h.replace("</body>", "<script>%s</script></body>" % BK_JS, 1) if "</body>" in h else
         h + "<script>%s</script>" % BK_JS)
    r.set_data(h)
    return r


_api_s1282 = api


def api():
    j = request.get_json(silent=True)
    a = str(j.get("a") or "") if isinstance(j, dict) else ""
    if not (a in ("book", "book_cancel") or (a == "save" and j.get("bk"))):
        return _api_s1282()
    u = LS.user()
    if not may_rec(u):
        return _bad("ये आपके लिए नहीं", 403)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return _bad("लैब का डेटा अभी नहीं मिला", 503)
    try:
        if a == "book":
            bid, day = book(c, u, j)
            if j.get("slot") == "now":
                return jsonify({"ok": True, "id": bid, "go": "%s?bk=%d" % (R, bid)})
            return jsonify({"ok": True, "id": bid, "said": "बुक हो गया · %s · Samples में 'आने वाले' में दिखेगा" % J.dm(day)})
        b = _bk_one(c, J.as_int(j.get("bk") if a == "save" else j.get("id")))
        if b is None or b["state"] != "open":
            return _bad("ये बुकिंग खुली नहीं है")
        if a == "book_cancel":
            c.execute("UPDATE lab_booking SET state='cancelled', done_by=?, done_at=? WHERE id=? AND state='open'",
                      (u, J.stamp(), b["id"]))
            c.commit()
            return jsonify({"ok": True})
    except (ValueError, TypeError) as ex:
        return _bad(str(ex) or "नहीं हुआ")
    finally:
        c.close()
    resp = _api_s1282()                                                    # a == "save" with a booking: the save as ever
    rr = resp[0] if isinstance(resp, tuple) else resp
    d = rr.get_json(silent=True) if hasattr(rr, "get_json") else None
    if d and d.get("ok") and d.get("id"):
        c = J.con()
        try:
            c.execute("UPDATE lab_booking SET state='arrived', sample_id=?, done_by=?, done_at=? WHERE id=? AND state='open'",
                      (int(d["id"]), u, J.stamp(), b["id"]))
            c.commit()
        finally:
            c.close()
    return resp


# =====================================================================================================================
# S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026) -- his FINAL 14:23 (canvas M2RCeCApPEmLUaUe96GUxZ v3):
#   GET  /finance/lab/balances          the one list (English): him and Dr Bhawna (the desk logins); 'Let go' with a
#                                        reason for both of them only.
#   GET  /finance/lab/r/balance         reception's 'बाकी पैसा' tab (Hindi): 'बैलेंस लें' per patient (cash / UPI);
#                                        staff money ticked patient by patient.
#   GET  /finance/lab/api/balance_line  JSON for his console and her tile: total, count, over 7 days, taken-not-in-Labmate.
#   Reports tab: a report whose bill still owes shows the balance on its card -- 'बैलेंस लें', or 'बैलेंस पर रिपोर्ट
#   देनी है' -> Dr Bhawna / Dr Manoj (the one who said so; that doctor is told). The server refuses the hand-over to the
#   patient otherwise (lab_journey.hand_over).
# Everything above is unchanged; rec_tabs, _give_card, api and attach are re-bound.
# =====================================================================================================================
KIT_S1334 = "S1334_LAB_BALANCE_LEDGER"
BAL_PAGE = "/finance/lab/balances"
BAL_REC = R + "/balance"
BAL_LINE = "/finance/lab/api/balance_line"
BAL_CSS = (".bsum{display:flex;justify-content:space-between;align-items:baseline}.bbig{font-size:24px;font-weight:800}"
           ".bpill{border-radius:6px;padding:1px 6px;font-size:12px;font-weight:700;white-space:nowrap}"
           ".bold{background:#d64545;color:#fff}.bmid{background:#fff4dc;color:#8a5a00;border:1px solid #b7791f}"
           ".bnew{background:#fff;color:#56636f;border:1px solid #56636f}.bnote{font-size:12px;color:#a12626;font-weight:600}"
           "details.bx summary{cursor:pointer;font-size:13px;font-weight:700;color:#0B5F5F;padding:4px 0}"
           ".bbal{background:#fdeeee;border:2px solid #d64545;border-radius:10px;padding:8px;margin:6px 0}"
           ".bbal .names button{min-width:110px}")


def may_bal_page(u):
    return LS.is_owner(u) or (on() and bool(u) and u in desk_logins())


_rec_tabs_s1297 = rec_tabs


def rec_tabs(active, n_rep=None):
    h = _rec_tabs_s1297(active, n_rep)
    tab = "<a class='%s' href='%s'>Balance</a>" % ("on" if active == "balance" else "", BAL_REC)
    i = h.rfind("</div>")
    return h[:i] + tab + h[i:] if i >= 0 else h


def _from(r):
    """Where a balance's bill came from and its doctor: 'Dr Anju' . 'Lab counter · Dr Khanduja'."""
    w, d = r["centre"] or "Lab counter", LK.doc(r["doctor"])
    return w if not d or d == w or d == "Self" else "%s · %s" % (w, d)


def _age_pill(r):
    if r["age"] > 7:
        return "<span class='bpill bold'>%d दिन</span>" % r["age"]
    if r["age"] > 0:
        return "<span class='bpill bmid'>%d दिन</span>" % r["age"]
    return "<span class='bpill bnew'>आज</span>"


def _en_row(r, owner_or_desk):
    st = ""
    if r["release"]:
        x = r["release"]
        st = ("<div class='bnote'>Report given on balance — %s's word (%s, %s %s)</div>" % (
            esc(dict(J.BAL_DOCS).get(x["doc"], x["doc"])), esc(display(x["who"])), J.dm((x["at"] or "")[:10]),
            esc((x["at"] or "")[11:16])))
    elif r["given"] and r["given"]["to"] == "मरीज़":
        st = "<div class='bnote'>Report given, balance not taken (%s, %s)</div>" % (
            esc(display(r["given"]["who"])), J.dm((r["given"]["at"] or "")[:10]))
    elif not r["given"]:
        st = "<div class='sm2 mu'>Report not yet handed over</div>"
    pill = ("<span class='bpill %s'>%s</span>" % ("bold" if r["age"] > 7 else ("bmid" if r["age"] else "bnew"),
                                                   ("%d day%s" % (r["age"], "" if r["age"] == 1 else "s")) if r["age"] else "today"))
    lg = ""
    if owner_or_desk:
        lg = ("<details class='bx'><summary>Let go…</summary><div class='row'><input class='in' id='lg%s' "
              "placeholder='Reason' style='flex:1'><button class='x' onclick=\"jpost({a:'bal_letgo',bk:%s,"
              "reason:v('lg%s')},this)\">Let go %s</button></div></details>" % (
                  esc(r["bkey"].replace("|", "_")), esc(json.dumps(r["bkey"])), esc(r["bkey"].replace("|", "_")),
                  J.inr(r["due"])))
    return ("<div class='cd'><div class='row'><b class='f1'>%s <span class='mu'>Lab No. %s</span></b><b class='late'>%s</b>"
            "</div><div class='row sm2'><span class='f1'>%s · %s%s</span>%s</div>%s%s</div>" % (
                esc(r["name"] or "—"), esc(r["lab_no"]), J.inr(r["due"]), J.dm(r["day"]),
                esc(_from(r)), (" · taken %s" % J.inr(r["taken"])) if r["taken"] else "", pill, st, lg))


def balances_page():
    u = LS.user()
    if not may_bal_page(u):
        return closed("Lab balances")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Lab balances", ex)
    try:
        L = J.ledger(c)
        parts = [preview_note(u)]
        parts.append("<section><div class='cd'><div class='bsum'><span class='mu'>Due now</span><span class='bbig'>%s</span>"
                     "</div><div class='row sm2'><span><b>%d</b> patients</span><span><b class='late'>%d</b> over 7 days"
                     "</span><span><b>%d</b> taken, not in Labmate</span></div><div class='sm2 mu'>1 NKP bills of the "
                     "last %d days, from Labmate's own balance. DTH work is never here.</div></div></section>" % (
                         J.inr(L["total"]), L["n"], L["old_n"], len(L["taken"]), L["days"]))
        pt = L["patient"]
        parts.append("<section><h2 class='am'>With the patient · %d · %s</h2>%s</section>" % (
            len(pt), J.inr(sum(r["due"] for r in pt)), "".join(_en_row(r, True) for r in pt) or
            "<div class='cd'>Nothing.</div>"))
        by = {}
        for r in L["staff"]:
            by.setdefault(r["holder"], []).append(r)
        if by:
            parts.append("<section><h2>On staff · %d · %s</h2>%s</section>" % (
                len(L["staff"]), J.inr(sum(r["due"] for r in L["staff"])), "".join(
                    "<div class='cd'><div class='row'><b class='f1'>%s</b><b>%s</b></div></div>%s" % (
                        esc(h), J.inr(sum(r["due"] for r in rs)), "".join(_en_row(r, True) for r in rs))
                    for h, rs in sorted(by.items()))))
        if L["taken"]:
            parts.append("<section><h2 class='am'>Taken at reception · not yet in Labmate · %d</h2>%s<div class='hint'>"
                         "Closes by itself when the lab adds the receipt in Labmate. Still open the next day: red.</div>"
                         "</section>" % (len(L["taken"]), "".join(
                             "<div class='cd%s'><div class='row sm2'><b class='f1'>%s · Lab No. %s</b><span>%s</span></div>"
                             "<div class='sm2 mu'>%s</div></div>" % (
                                 " edge" if r["taken_late"] else "", esc(r["name"] or "—"), esc(r["lab_no"]),
                                 J.inr(r["taken"]), esc(" · ".join("%s %s%s · %s %s" % (
                                     "cash" if x["cash"] else "UPI", J.inr(x["cash"] or x["upi"]),
                                     (" from %s" % x["staff"]) if x["staff"] else "", display(x["who"]),
                                     (x["at"] or "")[11:16]) for x in r["taken_rows"])))
                             for r in L["taken"])))
        if L["closed"]:
            parts.append("<section><div class='cd row'><b class='f1'>Closed this week · %d</b><span class='sm2 mu'>"
                         "Labmate receipt %d · let go %d</span></div></section>" % (
                             len(L["closed"]), len([r for r in L["closed"] if r["state"] == "closed"]),
                             len([r for r in L["closed"] if r["state"] == "letgo"])))
        r = shell("Lab balances — NK Pathology", LS.header("Lab balances", "%s · %s" % (
            J.dm(J.today()), esc(display(u)))) + "<div class='bd'>%s</div>" % "".join(parts), lang="en")
        r.set_data(r.get_data(as_text=True).replace("</style>", BAL_CSS + "</style>", 1))
        return r
    finally:
        c.close()


def _rec_row(r, k):
    g = "rb%d" % k
    return ("<div class='cd' data-q='%s'><div class='row'><b class='f1'>%s <span class='mu'>Lab No. %s</span></b>"
            "<b class='late'>%s</b></div><div class='row sm2'><span class='f1'>%s · %s</span>%s</div>"
            "<details class='bx'><summary>बैलेंस लें</summary><div class='pay' style='grid-template-columns:1fr 1fr'>"
            "<input class='in' id='%sc' inputmode='numeric' value='%d' placeholder='Cash ₹'><input class='in' id='%su' "
            "inputmode='numeric' placeholder='UPI ₹'></div><button class='bt' style='width:100%%;margin-top:6px' "
            "onclick=\"jpost({a:'bal_take',bk:%s,cash:v('%sc'),upi:v('%su')},this)\">बैलेंस लिया — Save</button>"
            "<div class='hint'>लैब Labmate में receipt डाले — तभी यह लाइन बंद होगी।</div></details></div>" % (
                esc(("%s %s" % (r["name"], r["lab_no"])).lower()), esc(r["name"] or "—"), esc(r["lab_no"]),
                J.inr(r["due"]), J.dm(r["day"]), esc(_from(r)), _age_pill(r), g,
                int(round(r["due"])), g, esc(json.dumps(r["bkey"])), g, g))


def rec_balance_page():
    u = LS.user()
    if not may_rec(u):
        return closed("Reception — Lab")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Reception — Lab", ex)
    try:
        L = J.ledger(c)
        parts = [preview_note(u), "<div class='lbl'>नाम या Lab No.</div><input class='in' id='bq' "
                 "oninput='bfilter()' placeholder='जैसे Rekha / 4' style='width:100%'>"]
        pt = L["patient"]
        parts.append("<section><h2 class='am'>मरीज़ से लेना है · %d · %s</h2>%s</section>" % (
            len(pt), J.inr(sum(r["due"] for r in pt)), "".join(_rec_row(r, k) for k, r in enumerate(pt)) or
            "<div class='cd'>अभी कुछ नहीं।</div>"))
        parts.append(staff_section(c, L))
        if L["taken"]:
            parts.append("<section><h2 class='gr'>लिया · Labmate में receipt नहीं · %d</h2>%s</section>" % (
                len(L["taken"]), "".join("<div class='cd sm2%s'><b>%s</b> · Lab No. %s · %s</div>" % (
                    " edge" if r["taken_late"] else "", esc(r["name"] or "—"), esc(r["lab_no"]), J.inr(r["taken"]))
                    for r in L["taken"])))
        script = ("<script>function bfilter(){var q=v('bq').toLowerCase();var e=document.querySelectorAll('[data-q]');"
                  "for(var i=0;i<e.length;i++){e[i].style.display=(!q||e[i].getAttribute('data-q').indexOf(q)>=0)?'':"
                  "'none'}}</script>")
        r = shell("Balance — NK Pathology", rec_head(u) + rec_tabs("balance") + "<div class='bd'>%s</div>%s" % (
            "".join(parts), script))
        r.set_data(r.get_data(as_text=True).replace("</style>", BAL_CSS + "</style>", 1))
        return r
    finally:
        c.close()


def balance_line():
    u = LS.user()
    if not may_bal_page(u):
        return jsonify({"ok": False, "status": "REFUSED"}), 403
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return jsonify({"ok": False, "status": "ERROR", "message": type(ex).__name__}), 503
    try:
        r = jsonify(J.bal_line(c))
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


_api_s1302 = api


def api():
    j = request.get_json(silent=True)
    a = str(j.get("a") or "") if isinstance(j, dict) else ""
    if a not in ("bal_take", "bal_take_many", "bal_release", "bal_letgo"):
        return _api_s1302()
    u = LS.user()
    if a == "bal_letgo":
        if not may_bal_page(u):
            return _bad("Only Dr Bhawna or Dr Manoj", 403)
    elif not may_rec(u):
        return _bad("ये आपके लिए नहीं", 403)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return _bad("लैब का डेटा अभी नहीं मिला", 503)
    try:
        if a == "bal_take":
            J.bal_take(c, u, str(j.get("bk") or ""), cash=j.get("cash"), upi=j.get("upi"))
            return jsonify({"ok": True})
        if a == "bal_take_many":
            staff = str(j.get("staff") or "")[:40]
            bks = [str(x) for x in (j.get("bks") or []) if x][:50]
            if not staff or not bks:
                return _bad("किसका पैसा?")
            n = 0
            for bk in bks:
                if bk.startswith("s:"):                                    # S1418: a balance only reception's entry holds
                    sid = J.as_int(bk[2:])
                    left = J.owed_left(c).get((staff, sid), 0)
                    if left > J.BAL_MIN:
                        J.staff_paid(c, u, staff, sid, cash=left)
                        n += 1
                    continue
                r = J.bal_of(c, bk)
                if r and r["state"] == "open" and r["due"] > J.BAL_MIN:
                    J.bal_take(c, u, bk, cash=r["due"], staff=staff)
                    n += 1
            return jsonify({"ok": True, "n": n})
        if a == "bal_release":
            J.bal_release(c, u, str(j.get("bk") or ""), str(j.get("doc") or ""))
            return jsonify({"ok": True})
        J.bal_letgo(c, u, str(j.get("bk") or ""), str(j.get("reason") or ""))
        return jsonify({"ok": True})
    except (ValueError, TypeError) as ex:
        return _bad(str(ex) or "नहीं हुआ")
    finally:
        c.close()


_attach_s1297 = attach


def attach(bp, fin_db_getter):
    _attach_s1297(bp, fin_db_getter)
    bp.add_url_rule(BAL_PAGE, "s1334_balances", balances_page)
    bp.add_url_rule(BAL_REC, "s1334_rec_balance", rec_balance_page)
    bp.add_url_rule(BAL_LINE, "s1334_balance_line", balance_line)
    return bp


# =====================================================================================================================
# S1336_LAB_BALANCE_BACKLOG (NK Pathology, session 705, 14-Dec-2026) -- his 14:50 + 15:14:
#   GET /finance/lab/backlog   'पुराना बाकी' -- one page for the PC (a table) that also works on a phone: the old
#                              balances, one decision each (पैसा मिल चुका . बाकी है [+ who holds it] . नहीं लेना), and the
#                              printed reports of the last 7 days before the cut, all counted as given -- 'नहीं दी' on
#                              one still with us. Logins: lab.backlog.logins + the desk + the owner; open until
#                              lab.backlog.until (default 21-Dec), the owner always.
#   The balances page shows a staff 'not to take' with its Let go ready; reception's बाकी पैसा links the page.
# Everything above is unchanged; api, attach, _en_row and rec_balance_page are re-bound.
# =====================================================================================================================
KIT_S1336 = "S1336_LAB_BALANCE_BACKLOG"
BACKLOG = "/finance/lab/backlog"
BK_CSS = (".wrap{max-width:1180px}table.bk{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;"
          "overflow:hidden}table.bk th{background:#e8f3f3;color:#0B5F5F;text-align:left;font-size:13px;padding:8px}"
          "table.bk td{padding:8px;border-top:1px solid #e3e8ec;font-size:14px;vertical-align:middle}"
          "table.bk tr.done td{background:#f7faf8}.acts{display:flex;flex-wrap:wrap;gap:6px}.acts button{min-height:40px}"
          ".g{background:#2e8b57;color:#fff;border:0;border-radius:8px;padding:0 12px;font-weight:700}"
          ".r{background:#fff;color:#a12626;border:1px solid #a12626;border-radius:8px;padding:0 12px;font-weight:700}"
          ".n{background:#fff;color:#3b4642;border:1px solid #56636f;border-radius:8px;padding:0 12px;font-weight:700}"
          ".bar{height:10px;background:#e3e8ec;border-radius:5px}.bar i{display:block;height:10px;background:#0B5F5F;"
          "border-radius:5px}@media(max-width:760px){table.bk thead{display:none}table.bk tr{display:block;"
          "border-top:1px solid #e3e8ec;padding:6px}table.bk td{display:block;border:0;padding:3px 6px}}")


def may_backlog(u):
    if LS.is_owner(u):
        return True
    return on() and bool(u) and (u in desk_logins() or u in _set("lab.backlog.logins", "")) and J.backlog_open()


def _holders(r):
    names = ["मरीज़"]
    for a, z, en, hi, tk in J.FAMILIES:
        if en == r["centre"]:
            names += [n for n in tk if n not in names]
    names += [n for n in J.OTHER_STAFF if n not in names]
    return names


def _bk_word(r):
    b = r.get("bk")
    if r.get("letgo"):
        return "<b>Let go ✓</b>"
    if not b:
        return ""
    if b["kind"] == "bk_paid":
        return "<b style='color:#2e8b57'>पैसा मिल चुका ✓</b>"
    if b["kind"] == "bk_owed":
        return "<b class='late'>Balance · %s</b>" % esc(b["staff"] or "मरीज़")
    return "<b style='color:#56636f'>नहीं लेना → डॉक्टर</b>"


def _bk_acts(r, k):
    bk = esc(json.dumps(r["bkey"]))
    sel = ""
    if r["centre"]:
        sel = "<select class='x' id='hb%d'>%s</select>" % (k, "".join("<option>%s</option>" % esc(n) for n in _holders(r)))
    owed = ("{a:'bk',k:'bk_owed',bk:%s,staff:%s}" % (bk, ("v('hb%d')" % k) if r["centre"] else "''"))
    return ("<div class='acts'><button class='g' onclick=\"jpost({a:'bk',k:'bk_paid',bk:%s},this)\">पैसा मिल चुका है</button>"
            "%s<button class='r' onclick=\"jpost(%s,this)\">अभी Balance है</button><button class='n' onclick=\"jpost({a:'bk',"
            "k:'bk_waive',bk:%s},this)\">नहीं लेना</button></div>" % (bk, sel, owed, bk))


def backlog_page():
    u = LS.user()
    if not may_backlog(u):
        return closed("पुराना Balance")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("पुराना Balance", ex)
    try:
        B = J.backlog(c)
        t = J.today()
        pct = int(round(100.0 * B["done"] / B["total"])) if B["total"] else 100
        parts = [preview_note(u)]
        parts.append("<section><div class='cd'><div class='row'><b class='f1'>%s से पहले के बिल — Balance</b>"
                     "<b style='font-size:20px'>%d / %d</b></div><div class='bar'><i style='width:%d%%'></i></div>"
                     "<div class='sm2 mu'>हर बिल पर एक टैप। गलत टैप उसी दिन बदल सकते हैं। ये पेज %s तक खुला है।</div>"
                     "</div></section>" % (J.dm(B["cut"]), B["done"], B["total"], pct, J.dm(B["until"])))
        rows = []
        for k, r in enumerate(B["undecided"] + B["decided"]):
            done = bool(r.get("bk") or r.get("letgo") or r["state"] != "open")
            same_day = r.get("bk") and (r["bk"]["at"] or "")[:10] == t and not r.get("letgo")
            act = _bk_word(r) + ((" <details class='bx' style='display:inline-block'><summary>बदलें</summary>%s</details>"
                                  % _bk_acts(r, k)) if same_day else "") if done else _bk_acts(r, k)
            rows.append("<tr class='%s'><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td><b class='late'>%s</b></td>"
                        "<td>%s</td></tr>" % ("done" if done else "", J.dm(r["day"]), esc(r["lab_no"]), esc(r["name"] or "—"),
                                              esc(_from(r)), J.inr(r["due"]), act))
        parts.append("<section><table class='bk'><thead><tr><th>तारीख</th><th>Lab No.</th><th>नाम</th><th>कहाँ से</th>"
                     "<th>Balance</th><th></th></tr></thead><tbody>%s</tbody></table></section>" % (
                         "".join(rows) or "<tr><td colspan='6'>कोई पुराना Balance नहीं।</td></tr>"))
        rr = []
        for x in B["reports"]:
            sid, bk = json.dumps(x["sid"]), json.dumps(x["bkey"])
            if x.get("kept"):
                st = ("<b class='late'>हमारे पास</b> <button class='n' onclick=\"jpost({a:'kept',undo:1,sid:%s,bk:%s},this)\">"
                      "दी थी</button>" % (esc(sid), esc(bk)))
            elif x.get("backlog_given"):
                st = ("<span style='color:#2e8b57'>दी ✓ (मानी गई)</span> <button class='r' onclick=\"jpost({a:'kept',"
                      "sid:%s,bk:%s},this)\">नहीं दी — हमारे पास है</button>" % (esc(sid), esc(bk)))
            else:
                st = "<span class='mu'>%s</span>" % esc(x["status"][1])
            rr.append("<tr class='%s'><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (
                "" if x.get("kept") else "done", J.dm(x["day"]), esc(x["lab_no"]), esc(x["name"] or "—"),
                esc(x["origin"]), st))
        parts.append("<section><h2>रिपोर्ट — %s तक की सब 'दी' मानी गईं · %d · हमारे पास %d</h2><div class='sm2 mu'>जो रिपोर्ट "
                     "अभी लैब में है उस पर 'नहीं दी' टैप करें — वो रिसेप्शन की Reports लिस्ट में आ जाएगी।%s</div>"
                     "<table class='bk'><thead><tr><th>तारीख</th><th>Lab No.</th><th>नाम</th><th>कहाँ से</th><th></th></tr>"
                     "</thead><tbody>%s</tbody></table></section>" % (
                         J.dm((dt.date.fromisoformat(B["cut"]) - dt.timedelta(days=1)).isoformat()), len(B["reports"]),
                         B["kept"], (" छपी नहीं: %d (वो 'दी' नहीं मानी गईं)" % B["unprinted"]) if B["unprinted"] else "",
                         "".join(rr) or "<tr><td colspan='5'>कुछ नहीं।</td></tr>"))
        r = shell("पुराना Balance — NK Pathology", LS.header("पुराना Balance", "%s · %s" % (
            J.dm(t), esc(display(u)))) + "<div class='bd'>%s</div>" % "".join(parts))
        r.set_data(r.get_data(as_text=True).replace("</style>", BAL_CSS + BK_CSS + "</style>", 1))
        return r
    finally:
        c.close()


_en_row_s1334 = _en_row


def _en_row(r, owner_or_desk):
    h = _en_row_s1334(r, owner_or_desk)
    if r.get("given") and r["given"].get("backlog"):
        h = h.replace("Report given, balance not taken (Backlog, %s)" % J.dm((r["given"]["at"] or "")[:10]),
                      "Report counted as given (before %s)" % J.dm(J.backlog_cut()), 1)
    w = r.get("waive")
    if w:
        note = ("<div class='bnote'>Staff says: not to take (%s, %s) — confirm with Let go</div>" % (
            esc(display(w["who"])), esc((w["at"] or "")[:16])))
        h = h.replace("placeholder='Reason'", "placeholder='Reason' value='Old balance — not to take'", 1)
        k = h.find("<details class='bx'>")
        h = h[:k] + note + h[k:] if k >= 0 else h + note
    if r.get("bk") and r["bk"]["kind"] == "bk_owed":
        h = h.replace("<div class='sm2 mu'>Report not yet handed over</div>", "", 1)
    return h


_rec_balance_page_s1334 = rec_balance_page


def rec_balance_page():
    r = _rec_balance_page_s1334()
    u = LS.user()
    if getattr(r, "status_code", 200) != 200 or not may_backlog(u):
        return r
    h = r.get_data(as_text=True)
    link = ("<a class='bt' style='display:block;text-align:center;margin-bottom:8px' href='%s'>पुराना Balance — एक बार का काम "
            "→</a>" % BACKLOG)
    k = h.find("<div class='bd'>")
    if k >= 0:
        k += len("<div class='bd'>")
        r.set_data(h[:k] + link + h[k:])
    return r


_balances_page_s1334 = balances_page


def balances_page():
    r = _balances_page_s1334()
    u = LS.user()
    if getattr(r, "status_code", 200) != 200 or not may_backlog(u):
        return r
    h = r.get_data(as_text=True)
    link = "<div class='cd row'><span class='f1'>Old balances (before %s) — the one-time clearing page</span><a class='bt' " \
           "href='%s'>Open →</a></div>" % (J.dm(J.backlog_cut()), BACKLOG)
    k = h.find("<div class='bd'>")
    if k >= 0:
        k += len("<div class='bd'>")
        r.set_data(h[:k] + link + h[k:])
    return r


_api_s1334 = api


def api():
    j = request.get_json(silent=True)
    a = str(j.get("a") or "") if isinstance(j, dict) else ""
    if a not in ("bk", "kept"):
        return _api_s1334()
    u = LS.user()
    if not may_backlog(u):
        return _bad("ये आपके लिए नहीं", 403)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return _bad("लैब का डेटा अभी नहीं मिला", 503)
    try:
        if a == "bk":
            J.bk_mark(c, u, str(j.get("bk") or ""), str(j.get("k") or ""), staff=str(j.get("staff") or ""))
            return jsonify({"ok": True})
        sid = j.get("sid")
        J.report_kept(c, u, int(sid) if sid else None, (str(j.get("bk")) if j.get("bk") else None),
                      undo=bool(j.get("undo")))
        return jsonify({"ok": True})
    except (ValueError, TypeError) as ex:
        return _bad(str(ex) or "नहीं हुआ")
    finally:
        c.close()


_attach_s1334 = attach


def attach(bp, fin_db_getter):
    _attach_s1334(bp, fin_db_getter)
    bp.add_url_rule(BACKLOG, "s1336_backlog", backlog_page)
    return bp


# =====================================================================================================================
# S1338_LAB_STAFF_FEED (NK Pathology, session 705, 14-Dec-2026) -- Shavez's NK row on his home (the parent's FINAL
# 16:40, message parent_S704_shavez_nkpath):
#   * GET /finance/lab/api/balance_line answers lab.balance.readers too (default 'shavez'), with url_staff (his Hindi tab).
#   * GET /finance/lab/api/adhoore  {ok, n, url, parts{backlog, kept}} -- old balances not yet decided on the backlog page
#     (while it is open) + reports marked 'not given, still with us'. Reception logins, the desk and the owner.
#   NK's lab pages draw no fixed bar of their own: the parent's bar hook draws '<- Portal' + 'Upar' on them.
# Everything above is unchanged; balance_line and attach are re-bound.
# =====================================================================================================================
KIT_S1338 = "S1338_LAB_STAFF_FEED"
ADHOORE = "/finance/lab/api/adhoore"


def _readers():
    return _set("lab.balance.readers", "shavez")


_balance_line_s1334 = balance_line


def balance_line():
    u = LS.user()
    if may_bal_page(u) or not (on() and bool(u) and u in _readers()):
        r = _balance_line_s1334()
    else:
        try:
            c = J.con()
        except Exception as ex:                                            # noqa: BLE001
            return jsonify({"ok": False, "status": "ERROR", "message": type(ex).__name__}), 503
        try:
            r = jsonify(J.bal_line(c))
            r.headers["Cache-Control"] = "no-store"
        finally:
            c.close()
    rr = r[0] if isinstance(r, tuple) else r
    d = rr.get_json(silent=True) if hasattr(rr, "get_json") else None
    if isinstance(d, dict) and d.get("ok"):
        d["url_staff"] = BAL_REC
        out = jsonify(d)
        out.headers["Cache-Control"] = "no-store"
        return out
    return r


def adhoore():
    u = LS.user()
    if not (may_rec(u) or may_bal_page(u)):
        return jsonify({"ok": False, "status": "REFUSED"}), 403
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return jsonify({"ok": False, "status": "ERROR", "message": type(ex).__name__}), 503
    try:
        n_bk = 0
        if J.backlog_open():
            L = J.ledger(c)
            n_bk = len([r for r in L["open"] if r.get("backlog") and not r.get("bk")])
        kept = 0
        for (sid, bk) in c.execute("SELECT DISTINCT sample_id, bkey FROM lab_event WHERE kind IN ('kept','kept_undo')"):
            evs = J.events_for(c, sid, bk)
            if J.with_us_again(evs):
                kept += 1
        url = BACKLOG if (n_bk and J.backlog_open()) else (R + "/reports")
        r = jsonify({"ok": True, "kit": KIT_S1338, "n": n_bk + kept, "url": url, "parts": {"backlog": n_bk, "kept": kept}})
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


_attach_s1336 = attach


def attach(bp, fin_db_getter):
    _attach_s1336(bp, fin_db_getter)
    bp.add_url_rule(ADHOORE, "s1338_adhoore", adhoore)
    return bp


# =====================================================================================================================
# S1341_LAB_FAST_MODULES (NK Pathology, session 707, 14-Dec-2026)
#   * F-2179 (his 16:59 -- every tap on the old-balances page took long): a tap on /finance/lab/backlog now answers IN
#     PLACE -- the row shows its decision (with 'बदलें' the same day), the count and the bar move, a report's 'नहीं दी' /
#     'दी थी' swaps its cell -- no reload. The page itself loads from lab_journey's per-day list (S1341 there). The page's
#     own HTML is unchanged but for three ids (the count, the bar, the 'kept' count) and the script.
#   * NK's MODULE LIST (D1428c, his 17:28 / 18:19): GET /finance/lab/api/modules -- every piece of NK another project may
#     place on a home or console: id, what it shows, its JSON door, its page, who may see it (logins from the settings),
#     for_you (this login), state live|coming. The parent reads this list instead of a round of board messages; a
#     message is sent only when a module is added or its shape changes. Any logged-in login may read it.
# Everything above is unchanged; backlog_page and attach are re-bound.
# =====================================================================================================================
KIT_S1341 = "S1341_LAB_FAST_MODULES"
MODULES_API = "/finance/lab/api/modules"
MODULES_VERSION = 1
BK_FAST_JS = r"""
(function(){var J0=window.jpost;if(!J0||window._s1341){return}window._s1341=1;
function e1(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function word(b){if(b.k==='bk_paid'){return "<b style='color:#2e8b57'>पैसा मिल चुका ✓</b>"}
 if(b.k==='bk_owed'){return "<b class='late'>Balance · "+e1(b.staff||'मरीज़')+"</b>"}
 return "<b style='color:#56636f'>नहीं लेना → डॉक्टर</b>"}
function bump(tr){if(!tr||tr.classList.contains('done')){return}tr.classList.add('done');var n=document.getElementById('bkn');
 if(!n){return}var m=n.textContent.match(/(\d+)\s*\/\s*(\d+)/);if(!m){return}var d=+m[1]+1,t=+m[2];n.textContent=d+' / '+t;
 var bar=document.getElementById('bkbar');if(bar&&t){bar.style.width=Math.min(100,Math.round(100*d/t))+'%'}}
function kc(x){var k=document.getElementById('bkkept');if(k){k.textContent=Math.max(0,(+k.textContent||0)+x)}}
function btn(cls,txt,body){var b=document.createElement('button');b.className=cls;b.textContent=txt;
 b.onclick=function(){window.jpost(body,b)};return b}
window.jpost=function(body,el,cb){
 if(cb||!body||!el||!el.closest||(body.a!=='bk'&&body.a!=='kept')){return J0(body,el,cb)}
 var td=el.closest('td'),tr=el.closest('tr');if(!td){return J0(body,el,cb)}
 return J0(body,el,function(j){
  if(body.a==='bk'){var acts=td.querySelector('.acts');var keep=acts?acts.outerHTML:'';
   td.innerHTML=word(body)+(keep?" <details class='bx' style='display:inline-block'><summary>बदलें</summary>"+keep+"</details>":'');
   var bs=td.querySelectorAll('button');for(var i=0;i<bs.length;i++){bs[i].disabled=false}bump(tr);return}
  td.innerHTML='';
  if(body.undo){var s=document.createElement('span');s.style.color='#2e8b57';s.textContent='दी ✓ (मानी गई) ';td.appendChild(s);
   td.appendChild(btn('r','नहीं दी — हमारे पास है',{a:'kept',sid:body.sid,bk:body.bk}));if(tr){tr.classList.add('done')}kc(-1)}
  else{var b=document.createElement('b');b.className='late';b.textContent='हमारे पास ';td.appendChild(b);
   td.appendChild(btn('n','दी थी',{a:'kept',undo:1,sid:body.sid,bk:body.bk}));if(tr){tr.classList.remove('done')}kc(1)}})};
})();
"""

_backlog_page_s1336 = backlog_page


def backlog_page():
    r = _backlog_page_s1336()
    if getattr(r, "status_code", 200) != 200 or not hasattr(r, "get_data"):
        return r
    h = r.get_data(as_text=True)
    h = h.replace("<b style='font-size:20px'>", "<b id='bkn' style='font-size:20px'>", 1)
    h = h.replace("<div class='bar'><i ", "<div class='bar'><i id='bkbar' ", 1)
    h = re.sub(r"हमारे पास (\d+)</h2>", r"हमारे पास <span id='bkkept'>\1</span></h2>", h, count=1)
    s = "<script>%s</script>" % BK_FAST_JS
    h = h.replace("</body>", s + "</body>", 1) if "</body>" in h else h + s
    r.set_data(h)
    return r


def _logins(*sets):
    out = []
    for st in sets:
        for x in sorted(st):
            if x and x not in out:
                out.append(x)
    return out


def modules(u):
    """NK's module list for this login (see the block's head)."""
    owner = LS.is_owner(u)
    staff = _set("lab.staff.logins", "ranjit,sukhveer")
    mods = [
        {"id": "lab.balance", "state": "live", "what": "Lab balance due: count, amount, over 7 days, oldest",
         "door": BAL_LINE, "method": "GET", "page": BAL_PAGE, "page_staff": BAL_REC,
         "who": _logins({"owner"}, desk_logins(), _readers())},
        {"id": "lab.adhoore", "state": "live", "what": "Unfinished lab work: old balances to decide + reports kept back",
         "door": ADHOORE, "method": "GET", "page": BACKLOG, "who": _logins(rec_logins(), desk_logins(), {"owner"})},
        {"id": "lab.staff_card", "state": "live",
         "what": "The lab staff's day: samples, reported, pending, carried, urgent, the morning list",
         "door": "/finance/lab/api/staff_home", "method": "GET", "page": LAB, "who": _logins(staff, {"owner"})},
        {"id": "lab.offtime", "state": "live", "what": "Off-time DTH sample box (amber / blue / green / red)",
         "door": "/finance/lab/api/offtime", "method": "POST", "read_from": "lab.staff_card (offtime)",
         "who": _logins(_set("lab.offtime.logins", "sukhveer"), {"owner"})},
        {"id": "lab.bhawna_tile", "state": "live",
         "what": "Dr Bhawna's lab tile: counts, critical values to call, urgent, pending, to sign, Agilus, money",
         "door": "/finance/lab/api/bhawna_home", "method": "GET", "page": DESK, "who": _logins(desk_logins(), {"owner"})},
        {"id": "lab.reception_entry", "state": "live", "what": "The lab-reception entry button",
         "door": None, "method": None, "page": R, "who": _logins(rec_logins(), {"owner"})},
        {"id": "lab.approvals", "state": "coming", "what": "Part payments taken by staff, waiting for Dr Bhawna's approval",
         "door": None, "method": None, "page": None, "who": _logins(desk_logins(), {"owner"})},
        {"id": "lab.alerts", "state": "coming",
         "what": "Doctor alerts: report given on balance, off-time results (OK / Change / Retest), early laptop close",
         "door": None, "method": None, "page": None, "who": _logins(desk_logins(), {"owner"})},
        {"id": "lab.centre_statement", "state": "coming", "what": "A centre's monthly statement (Saran Hospital first)",
         "door": None, "method": None, "page": None, "who": ["owner"]},
    ]
    for m in mods:
        m["for_you"] = bool(owner or (u and u in m["who"]))
        m["card"] = None                                                   # ready cards come with the next kit
    return mods


def modules_api():
    u = LS.user()
    if not u:
        return jsonify({"ok": False, "status": "REFUSED"}), 403
    r = jsonify({"ok": True, "kit": KIT_S1341, "version": MODULES_VERSION, "owner_project": "NK Pathology",
                 "rule": "Place a module by its id; read its door. who = the logins it is for ('owner' = the owner). "
                         "state 'coming' = not built yet. A board message comes only when a module is added or its "
                         "shape changes (the version moves).", "modules": modules(u)})
    r.headers["Cache-Control"] = "no-store"
    return r


_attach_s1338 = attach


def attach(bp, fin_db_getter):
    _attach_s1338(bp, fin_db_getter)
    bp.add_url_rule(MODULES_API, "s1341_modules", modules_api)
    return bp


# =====================================================================================================================
# S1342_LAB_PAYMENT_RECEIVED (NK Pathology, session 707, 14-Dec-2026) -- his FINAL 20:50 (canvas 8C3apYzdezXiisL4eMmk5S):
#   * ONE 'Payment received' box -- Received from . Cash ₹ . UPI ₹ . Date paid . Save -- on the old-balances page, the
#     Balance tab (renamed from 'बाकी पैसा') and the Reports card. Full closes the line; less = part paid, the rest stays.
#   * The old-balances page in English (his laptop FINAL): Date . Lab No. . Patient . Due . Report . When paid . actions;
#     'Still due' and 'Not to take' stay as before; every tap answers in place (S1341).
#   * Dr Bhawna: /finance/lab/payments -- staff part payments waiting (Approve all, or one by one) and today's payments,
#     old balances as their own list; GET /finance/lab/api/payments for her tile (module lab.approvals, now live).
# Everything above is unchanged; rec_tabs, _rec_row, _bal_block, backlog_page, api, modules and attach are re-bound.
# =====================================================================================================================
KIT_S1342 = "S1342_LAB_PAYMENT_RECEIVED"
PAY_PAGE = "/finance/lab/payments"
PAY_API = "/finance/lab/api/payments"
WHERE_TXT = {"held": ("Full: report goes to reception to hand over. Part: report stays held.", "#1D4F91"),
             "staff": ("Comes off the staff member's account.", "#5B3E96"),
             "doctor": ("Balance stays due, tracked here till settled.", "#7A520A"),
             "patient": ("Settles the line.", "#3B4642")}
PAY_JS = r"""
function payT(g,due){var c=parseFloat(v(g+'c')||0)||0,u=parseFloat(v(g+'u')||0)||0,t=c+u,o=document.getElementById(g+'t');
 if(!o){return}if(!t){o.textContent='';return}o.textContent='= ₹'+t.toLocaleString('en-IN')+(t+0.5<due?' · part — ₹'+
 (due-t).toLocaleString('en-IN')+' stays due':' · full');}
function stake(el,n,who){var b=document.querySelectorAll('.sb'+n),k=[];for(var i=0;i<b.length;i++){if(b[i].checked){k.push(b[i].value)}}
 if(!k.length){alert('किसका पैसा?');return}jpost({a:'bal_take_many',staff:who,bks:k},el);}
function payGo(el,g,bk,src){var body={a:'pay',bk:bk,cash:v(g+'c'),upi:v(g+'u'),date:v(g+'d'),from:v(g+'f'),src:src};
 jpost(body,el,function(j){var b=document.getElementById(g+'b');if(src==='backlog'&&b){var td=b.closest('td');
  if(td){td.innerHTML="<b style='color:#2e8b57'>"+(j.full?'Paid ✓ ':'Part paid ')+'₹'+(j.paid||0).toLocaleString('en-IN')+
  "</b>"+(j.full?'':" <span class='sm2'>· ₹"+(j.left||0).toLocaleString('en-IN')+" due</span>");}
  if(j.full){var tr=td&&td.closest('tr');if(tr&&!tr.classList.contains('done')){tr.classList.add('done');var n=document.getElementById('bkn');
   if(n){var m=n.textContent.match(/(\d+)\s*\/\s*(\d+)/);if(m){var d=+m[1]+1,t=+m[2];n.textContent=d+' / '+t;var bar=document.getElementById('bkbar');
   if(bar&&t){bar.style.width=Math.min(100,Math.round(100*d/t))+'%'}}}}}return}location.reload();});}
"""


def _from_options(r):
    names = ["Patient"]
    if r.get("holder"):
        names.append(r["holder"])
    for a, z, en, hi, tk in J.FAMILIES:
        if en == r.get("centre"):
            names += [n for n in tk if n not in names and n != "मरीज़"]
    names += [n for n in J.OTHER_STAFF if n not in names and n != "मरीज़"]
    sel = r.get("holder") or "Patient"
    return "".join("<option%s>%s</option>" % (" selected" if n == sel else "", esc(n)) for n in names)


def pay_box(r, g, src):
    """The one 'Payment received' box (English labels, his FINAL)."""
    t = J.today()
    due = int(round(r["due"]))
    return ("<div class='cd' id='%sb' style='border:2px solid #0E6E5C;display:flex;flex-direction:column;gap:8px'>"
            "<div class='ln' style='color:#0E6E5C'><b>Payment received</b> <span class='sm2 mu'>· balance %s</span></div>"
            "<div class='pay' style='grid-template-columns:1fr 1fr'>"
            "<label class='lbl'>Received from<select class='in' id='%sf' style='width:100%%'>%s</select></label>"
            "<label class='lbl'>Date paid<input class='in' type='date' id='%sd' value='%s' min='%s' max='%s' "
            "style='width:100%%'></label>"
            "<label class='lbl'>Cash ₹<input class='in' id='%sc' inputmode='numeric' value='%d' oninput=\"payT('%s',%d)\" "
            "style='width:100%%'></label>"
            "<label class='lbl'>UPI ₹<input class='in' id='%su' inputmode='numeric' placeholder='0' oninput=\"payT('%s',%d)\" "
            "style='width:100%%'></label></div><div class='org' id='%st'>= ₹%s · full</div>"
            "<button class='bt' onclick=\"payGo(this,'%s',%s,'%s')\">Save</button></div>" % (
                g, J.inr(r["due"]), g, _from_options(r), g, t, r["day"] or t, t, g, due, g, due, g, g, due, g,
                "{:,}".format(due), g, esc(json.dumps(r["bkey"])), src))


_rec_tabs_s1334 = rec_tabs


def rec_tabs(active, n_rep=None):
    return _rec_tabs_s1334(active, n_rep)


def staff_section(c, L=None):
    """S1418: what each staff member has to bring, patient by patient -- a tick for each one whose cash he gave now, and the
    Payment received box for UPI or a part. On the Reports page and the Balance page alike."""
    by, out = {}, []
    for x in J.staff_dues(c, L):
        by.setdefault(x["staff"], []).append(x)
    for n, (st, xs) in enumerate(sorted(by.items())):
        rows = []
        for k, x in enumerate(xs):
            r = x["row"]
            line = " · ".join(y for y in ("Lab No. %s" % r["lab_no"], J.dm(r["day"]), LK.doc(r["doctor"]),
                                          ("Bill %s" % J.inr(r["net"])) if r["net"] else "") if y)
            rows.append(
                "<div class='kr'><label class='kt' style='cursor:pointer'><input type='checkbox' class='sb%d' value='%s' checked "
                "style='width:22px;height:22px;flex:none'><div class='km'><div class='kn'><b>%s</b>%s</div><div class='ks'>%s</div>"
                "</div></label><details class='bx'><summary>UPI या कम पैसा</summary>%s</details></div>" % (
                    n, esc(x["key"]), esc(r["name"] or "—"), LK.chip("Balance %s" % J.inr(r["due"]), "R"), esc(line),
                    pay_box({"bkey": x["key"], "due": r["due"], "day": r["day"], "holder": st, "centre": r.get("centre")},
                            "st%d_%d" % (n, k), "rec")))
        out.append(LK.sec("%s से लेना है · %s" % (st, J.inr(sum(x["row"]["due"] for x in xs))), LK.box(rows) +
                          "<button class='big dark' onclick=\"stake(this,%d,%s)\">टिक वालों का cash मिला — Save</button>" % (
                              n, esc(json.dumps(st, ensure_ascii=False))), "am"))
    return "".join(out)


def _rec_row(r, k):
    g = "rb%d" % k
    return ("<div class='cd' data-q='%s'><div class='row'><b class='f1'>%s <span class='mu'>Lab No. %s</span></b>"
            "<b class='late'>%s</b></div><div class='row sm2'><span class='f1'>%s · %s</span>%s</div>"
            "<details class='bx'><summary>Payment received</summary>%s</details></div>" % (
                esc(("%s %s" % (r["name"], r["lab_no"])).lower()), esc(r["name"] or "—"), esc(r["lab_no"]),
                J.inr(r["due"]), J.dm(r["day"]), esc(_from(r)), _age_pill(r), pay_box(r, g, "rec")))


def _bal_block(r, g):
    """The balance part of a report card: Payment received, or 'बैलेंस पर रिपोर्ट देनी है'."""
    bk = json.dumps(r["bkey"])
    names = "".join("<button class='bt2' onclick=\"jpost({a:'bal_release',bk:%s,doc:'%s'},this)\">%s</button>" % (
        esc(bk), k, esc(w)) for k, w in J.BAL_DOCS)
    centre = ("<div class='sm2 mu'>%s की रिपोर्ट staff को दे सकते हैं — बैलेंस उनके खाते में रहेगा।</div>" % esc(r["centre"])
              if r["centre"] else "")
    return ("<div class='bbal'><div class='sm2'>पैसा लेकर ही रिपोर्ट दें। बिना पैसे के — सिर्फ़ Dr Bhawna या Dr Manoj के कहने पर।"
            "</div><details class='bx'><summary>पैसा मिला — लिखें</summary>%s</details><details class='bx'><summary>बैलेंस पर रिपोर्ट देनी है</summary><div class='lbl'>किसके कहने पर? — नाम पर "
            "टैप करें</div><div class='names'>%s</div></details>%s</div>" % (
                pay_box(r, g + "p", "rep"), names, centre))


def _where_cell(r):
    w, words = J.report_where(r)
    if r.get("kept"):
        w, words = "held", "Held at lab"
    txt, col = WHERE_TXT[w]
    return ("<span class='tag' style='color:%s;border-color:%s'>%s</span>" % (col, col, esc(words)), txt)


def backlog_page():
    u = LS.user()
    if not may_backlog(u):
        return closed("Old balances")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Old balances", ex)
    try:
        B = J.backlog(c)
        t = J.today()
        pct = int(round(100.0 * B["done"] / B["total"])) if B["total"] else 100
        kept_bk = set(x["bkey"] for x in B["reports"] if x.get("kept"))
        parts = [preview_note(u)]
        parts.append("<section><div class='cd'><div class='row'><b class='f1'>Bills before %s — balances</b><b id='bkn' "
                     "style='font-size:20px'>%d / %d</b></div><div class='bar'><i id='bkbar' style='width:%d%%'></i></div>"
                     "<div class='sm2 mu'>One step per bill. A wrong tap can be changed the same day. Open till %s.</div>"
                     "</div></section>" % (J.dm(B["cut"]), B["done"], B["total"], pct, J.dm(B["until"])))
        rows = []
        for k, r in enumerate(B["undecided"] + B["decided"]):
            r = dict(r, kept=r["bkey"] in kept_bk)
            done = bool(r.get("bk") or r.get("letgo") or r["state"] != "open")
            chip, when = _where_cell(r)
            g = "bp%d" % k
            if r["state"] == "open" and not r.get("letgo"):
                acts = ("<details class='bx'><summary class='bt' style='display:inline-block;list-style:none'>Payment received"
                        "</summary>%s</details>" % pay_box(r, g, "backlog"))
                if not done:
                    bk = esc(json.dumps(r["bkey"]))
                    sel = ("<select class='x' id='hb%d'>%s</select>" % (k, "".join(
                        "<option>%s</option>" % esc(n) for n in _holders(r)))) if r["centre"] else ""
                    acts += ("<div class='acts' style='margin-top:6px'>%s<button class='r' onclick=\"jpost({a:'bk',k:'bk_owed',"
                             "bk:%s,staff:%s},this)\">Still due</button><button class='n' onclick=\"jpost({a:'bk',k:'bk_waive',"
                             "bk:%s},this)\">Not to take</button></div>" % (sel, bk, ("v('hb%d')" % k) if r["centre"] else "''",
                                                                            bk))
                else:
                    acts = _bk_word(r) + " " + acts
                due = "<b class='late'>%s</b>" % J.inr(r["due"])
                if r.get("taken"):
                    due += " <span class='sm2 mu'>of %s</span>" % J.inr(r["lab_bal"])
            else:
                acts = _bk_word(r) or "<b style='color:#2e8b57'>Paid ✓</b>"
                due = "<b style='color:#2e8b57'>%s</b>" % J.inr(0)
            rows.append("<tr class='%s'><td>%s</td><td>%s</td><td><b>%s</b><div class='sm2 mu'>%s</div></td><td>%s</td>"
                        "<td>%s</td><td class='sm2'>%s</td><td>%s</td></tr>" % (
                            "done" if done else "", J.dm(r["day"]), esc(r["lab_no"]), esc(r["name"] or "—"),
                            esc(_from(r)), due, chip, esc(when), acts))
        parts.append("<section><div style='overflow-x:auto'><table class='bk'><thead><tr><th>Date</th><th>Lab No.</th>"
                     "<th>Patient</th><th>Due</th><th>Report</th><th>When paid</th><th></th></tr></thead><tbody>%s</tbody>"
                     "</table></div></section>" % ("".join(rows) or "<tr><td colspan='7'>No old balances.</td></tr>"))
        rr = []
        for x in B["reports"]:
            sid, bk = json.dumps(x["sid"]), json.dumps(x["bkey"])
            if x.get("kept"):
                st = ("<b class='late'>With us</b> <button class='n' onclick=\"jpost({a:'kept',undo:1,sid:%s,bk:%s},this)\">"
                      "It was given</button>" % (esc(sid), esc(bk)))
            elif x.get("backlog_given"):
                st = ("<span style='color:#2e8b57'>Given ✓ (counted)</span> <button class='r' onclick=\"jpost({a:'kept',"
                      "sid:%s,bk:%s},this)\">Not given — with us</button>" % (esc(sid), esc(bk)))
            else:
                st = "<span class='mu'>%s</span>" % esc(x["status"][1])
            rr.append("<tr class='%s'><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td></tr>" % (
                "" if x.get("kept") else "done", J.dm(x["day"]), esc(x["lab_no"]), esc(x["name"] or "—"),
                esc(x["origin"]), st))
        parts.append("<section><h2>Reports — all up to %s counted as given · %d · with us <span id='bkkept'>%d</span></h2>"
                     "<div class='sm2 mu'>A report still in the lab: tap 'Not given' — it comes back on reception's Reports "
                     "list.%s</div><div style='overflow-x:auto'><table class='bk'><thead><tr><th>Date</th><th>Lab No.</th>"
                     "<th>Patient</th><th>From</th><th></th></tr></thead><tbody>%s</tbody></table></div></section>" % (
                         J.dm((dt.date.fromisoformat(B["cut"]) - dt.timedelta(days=1)).isoformat()), len(B["reports"]),
                         B["kept"], (" Not printed: %d (not counted as given)." % B["unprinted"]) if B["unprinted"] else "",
                         "".join(rr) or "<tr><td colspan='5'>None.</td></tr>"))
        r = shell("Old balances — NK Pathology", LS.header("Old balances", "%s · %s" % (J.dm(t), esc(display(u)))) +
                  "<div class='bd'>%s</div><script>%s%s</script>" % ("".join(parts), BK_FAST_JS, PAY_JS), lang="en")
        r.set_data(r.get_data(as_text=True).replace("</style>", BAL_CSS + BK_CSS + ".tag{border:1.5px solid;border-radius:6px;"
                                                    "padding:2px 7px;font-size:12px;font-weight:700;white-space:nowrap}"
                                                    "</style>", 1))
        return r
    finally:
        c.close()


_rec_balance_page_s1336 = rec_balance_page


def rec_balance_page():
    r = _rec_balance_page_s1336()
    if getattr(r, "status_code", 200) == 200 and hasattr(r, "get_data"):
        h = r.get_data(as_text=True)
        s = "<script>%s</script>" % PAY_JS
        r.set_data(h.replace("</body>", s + "</body>", 1) if "</body>" in h else h + s)
    return r


_reports_page_s1282 = reports_page


def reports_page():
    r = _reports_page_s1282()
    if getattr(r, "status_code", 200) == 200 and hasattr(r, "get_data"):
        h = r.get_data(as_text=True)
        s = "<script>%s</script>" % PAY_JS
        r.set_data(h.replace("</body>", s + "</body>", 1) if "</body>" in h else h + s)
    return r


def _by(p):
    """Who brought the money: 'Patient', or 'Vikki (staff)'."""
    return "%s (staff)" % p["staff"] if p.get("staff") else p["from_who"]


def payments_page():
    u = LS.user()
    if not may_bal_page(u):
        return closed("Payments")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Payments", ex)
    try:
        t = J.today()
        day = request.args.get("d") or t
        if not LS.ISO_RE.match(day) or day > t:
            day = t
        w = J.part_waits(c)
        pays = J.payments_on(c, day)
        parts = [preview_note(u)]
        wl = "".join("<div class='cd'><div class='row'><b class='f1'>%s <span class='mu'>Lab No. %s</span></b><span class='late'>%s due"
                     "</span></div><div class='sm2'>%s of %s · %s · %s %s</div><div class='row'><button class='bt no' "
                     "onclick=\"jpost({a:'part_no',id:%d},this)\">Reject</button><button class='bt yes' onclick=\"jpost({a:"
                     "'part_ok',id:%d},this)\">Approve</button></div></div>" % (
                         esc(x["row"]["name"] or "—"), esc(x["row"]["lab_no"]), J.inr(x["row"]["due"]),
                         J.inr(x["cash"] + x["upi"]), J.inr(x["row"]["lab_bal"]), esc(x["from_who"]),
                         esc(display(x["who"])), J.dm(x["paid_on"]), x["wait_id"], x["wait_id"]) for x in w)
        parts.append("<section><h2 class='am'>Part payments by staff · %d</h2>%s%s</section>" % (
            len(w), ("<button class='big dark' onclick=\"jpost({a:'part_ok_all'},this)\">Approve all %d</button>" % len(w))
            if len(w) > 1 else "", wl or "<div class='cd'>None waiting.</div>"))

        def plist(ps):
            return "".join("<div class='cd row sm2'><b class='f1'>%s · Lab No. %s <span class='mu'>· %s</span></b><span>%s%s · %s"
                           " · %s%s</span></div>" % (
                               esc(p["row"]["name"] or "—"), esc(p["row"]["lab_no"]), esc(" · ".join(x for x in (
                                   J.dm(p["row"]["day"]) if p["row"]["day"] else "", LK.doc(p["row"].get("doctor")),
                                   ("bill %s" % J.inr(p["row"]["net"])) if p["row"].get("net") else "") if x)),
                               ("Cash %s " % J.inr(p["cash"])) if p["cash"] else "", ("UPI %s" % J.inr(p["upi"])) if p["upi"]
                               else "", esc(_by(p)), esc(display(p["who"])), " · late entry" if p["late"] else "")
                           for p in ps)
        old = [p for p in pays if p["old"]]
        new = [p for p in pays if not p["old"]]
        tot = lambda ps: sum(p["cash"] + p["upi"] for p in ps)                     # noqa: E731
        parts.append("<section><h2 class='gr'>Old balances received · %s · %d · %s</h2>%s</section>" % (
            J.dm(day), len(old), J.inr(tot(old)), plist(old) or "<div class='cd'>None.</div>"))
        parts.append("<section><h2>Balances of the day received · %d · %s</h2>%s</section>" % (
            len(new), J.inr(tot(new)), plist(new) or "<div class='cd'>None.</div>"))
        nav = " ".join("<a href='%s?d=%s'>%s</a>" % (PAY_PAGE, d, J.dm(d)) for d in (
            (dt.date.fromisoformat(t) - dt.timedelta(days=i)).isoformat() for i in range(0, 7)))
        parts.append("<div class='sm2 mu'>%s</div>" % nav)
        r = shell("Payments — NK Pathology", LS.header("Payments", "%s · %s" % (J.dm(day), esc(display(u)))) +
                  "<div class='bd'>%s</div>" % "".join(parts), lang="en")
        r.set_data(r.get_data(as_text=True).replace("</style>", BAL_CSS + "</style>", 1))
        return r
    finally:
        c.close()


def payments_api():
    u = LS.user()
    if not (may_bal_page(u) or (on() and bool(u) and u in _readers())):
        return jsonify({"ok": False, "status": "REFUSED"}), 403
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return jsonify({"ok": False, "status": "ERROR", "message": type(ex).__name__}), 503
    try:
        r = jsonify(J.pay_line(c))
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


_api_s1336 = api


def api():
    j = request.get_json(silent=True)
    a = str(j.get("a") or "") if isinstance(j, dict) else ""
    if a not in ("pay", "part_ok", "part_no", "part_ok_all"):
        return _api_s1336()
    u = LS.user()
    if a == "pay":
        src = str(j.get("src") or "")
        if not (may_rec(u) or may_bal_page(u) or (src == "backlog" and may_backlog(u))):
            return _bad("Not for this login", 403)
    elif not may_bal_page(u):
        return _bad("Only Dr Bhawna or Dr Manoj", 403)
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return _bad("Lab data not reachable just now", 503)
    try:
        if a == "pay":
            bk = str(j.get("bk") or "")
            if bk.startswith("s:"):                                        # S1418: from the staff member who holds it
                sid = J.as_int(bk[2:])
                st = next((x["staff"] for x in J.staff_dues(c) if x["key"] == bk), "")
                paid, left = J.staff_paid(c, u, st, sid, j.get("cash"), j.get("upi"), j.get("date"))
                return jsonify({"ok": True, "paid": paid, "left": left, "full": left <= J.BAL_MIN, "was": paid + left})
            r0 = J.bal_of(c, bk)
            fw = str(j.get("from") or "Patient")[:40]
            staff = None if fw.lower() == "patient" else fw
            final = may_bal_page(u) or src == "backlog"
            paid = J.bal_take(c, u, bk, cash=j.get("cash"), upi=j.get("upi"), staff=staff, paid_on=j.get("date"),
                              final=final, from_who=fw)
            r1 = J.bal_of(c, bk)
            left = round(r1["due"], 2) if r1 and r1["state"] == "open" else 0
            return jsonify({"ok": True, "paid": paid, "left": left, "full": left <= J.BAL_MIN,
                            "was": r0["due"] if r0 else None})
        doc = "manoj" if LS.is_owner(u) else "bhawna"
        if a == "part_ok_all":
            n = sum(1 for x in J.part_waits(c) if J.part_decide(c, u, x["wait_id"], True, doc))
            return jsonify({"ok": True, "n": n})
        J.part_decide(c, u, int(j.get("id")), a == "part_ok", doc)
        return jsonify({"ok": True})
    except (ValueError, TypeError) as ex:
        return _bad(str(ex) or "Not done")
    finally:
        c.close()


_modules_s1341 = modules


def modules(u):
    mods = _modules_s1341(u)
    for m in mods:
        if m["id"] == "lab.approvals":
            m.update(state="live", door=PAY_API, method="GET", page=PAY_PAGE,
                     what="Payments: staff part payments waiting for Dr Bhawna (part_n) + old balances received today "
                          "(old_n); totals in paise")
    return mods


MODULES_VERSION = 2


_attach_s1341 = attach


def attach(bp, fin_db_getter):
    _attach_s1341(bp, fin_db_getter)
    bp.add_url_rule(PAY_PAGE, "s1342_payments", payments_page)
    bp.add_url_rule(PAY_API, "s1342_payments_api", payments_api)
    return bp


# =====================================================================================================================
# S1343_LAB_DAY_STATEMENT (NK Pathology, session 707, 14-Dec-2026) -- his FINAL 20:50 (canvas 8C3apYzdezXiisL4eMmk5S
# board 4; his 20:34-20:44: Labmate's 'Patient register with details' day by day, the DTH kinds in between, previous
# balances received at the bottom, PS, sugar counts per PC, a monochrome laser A4 that reads at a glance):
#   GET /finance/lab/statement[?d=]  made by the server when anyone (reception, Dr Bhawna, him) opens it; A4, black and
#     white (its look and its money since S1418: day_money): the money box . PS . sugar tests per PC (lab PC from lab.db,
#     DTH laptop from dth/lab.db) . the day register line by line (Sr. . name age/sex . ref . tests . charge . disc . net
#     . receipt . bal . paid as -- Labmate's receipt modes matched with reception's entry: ✓ or CHECK) with DTH OPD /
#     DTH IPD / AYUSHMAN / TPA tagged (Ayushman and TPA = DTH credit, never a patient balance) . previous balances
#     received that day (S1342's payments, by Date paid) . carried-over balances still due . two signatures.
#   GET /finance/lab/sugar[?d=&pc=]  the sugar tests (7000 / 8000 series) by name, per PC -- on screen only.
#   The Balance tab gets a 'Day statement' button; the module list gains lab.day_statement (version 3).
# Everything above is unchanged; rec_balance_page, modules and attach are re-bound. Read only: nothing is written but one
# lab_event 'statement' (who made it, when). Labmate is never written.
# =====================================================================================================================
import sqlite3 as _sq1343                                                  # noqa: E402

KIT_S1343 = "S1343_LAB_DAY_STATEMENT"
STMT = "/finance/lab/statement"
SUGAR = "/finance/lab/sugar"
DTH_DB = os.path.join(J.LAB_HOME, "dth", "lab.db")


def may_stmt(u):
    return LS.is_owner(u) or (on() and bool(u) and (u in rec_logins() or u in desk_logins()))


def _co_tag(company):
    co = ("%s" % (company or "")).upper()
    if "AYUSH" in co:
        return "AYUSHMAN", True
    if "CASHLESS" in co or "TPA" in co:
        return "TPA", True
    if "DTH" in co and "IPD" in co:
        return "DTH IPD", False
    if "DTH" in co:
        return "DTH OPD", False
    return "", False


def _is_cash(mode):
    """S1418: Labmate's own payment list (PaymodeMaster): 1 = CASH, 7 = cheque, 8 = UPI ..."""
    return str(mode or "").strip().upper() in ("CASH", "", "1")


def _fmt(x):
    x = float(x or 0)
    return "{:,}".format(int(round(x))) if abs(x - round(x)) < 0.005 else "{:,.2f}".format(x)


def _bills_of(c, day):
    want = [x for x in ("age", "sex", "refby", "p_charge", "disc", "net", "receipt", "bal", "oth_refno", "ipd_no", "company")
            if x in J.cols(c, "bills")]
    sel = ["source", "refno", "srlno", "name", "bill_date"] + want
    out = []
    for r in c.execute("SELECT %s FROM bills WHERE +source=? AND bill_date>=? AND bill_date<? AND cancelled=0"
                       % ", ".join(sel), (J.MACHINE,) + J.day_span(day)):
        out.append(dict(zip(sel, r)))
    out.sort(key=lambda b: (J.as_int(b["srlno"]) or 0, b["refno"]))
    return out


# S1418_LAB_RECEPTION_STATEMENT (session 725, 16-Dec-2026) -- the money of one day, in ONE place (the statement and Dr
# Bhawna's 'yesterday' read it). Labmate writes a line in its receipt table ONLY for a payment that is not cash (S351: 223
# of 223 such lines equal their bill's 'receipt'; 836 cash bills have none) -- so
#     UPI = those lines . CASH = the bill's 'receipt' less those lines.
# Until S1418 the statement added up the receipt table alone: every cash bill was left out and 'Cash received' said 0.
# A sample reception entered that Labmate does not have yet is on the list with its own money (the drawer has it).
def _receipts_from(c, day):
    """{refno: [(day, amount, cash?)]} -- Labmate's receipt lines dated this day or later."""
    out = {}
    if J.has(c, "lm_receipt_user"):
        for ref, d, amt, mode in c.execute("SELECT refno, rdate, amount, mode FROM lm_receipt_user WHERE source=? AND rdate>=?"
                                           " AND IFNULL(cancelled,0)=0", (J.MACHINE, day)):
            out.setdefault(ref, []).append(((d or "")[:10], float(amt or 0), _is_cash(mode)))
    return out


def _lab_money(b, lines, day):
    """(cash, upi) of one bill as Labmate has it, received by the end of `day`."""
    got = float(b.get("receipt") or 0) - sum(a for d, a, _k in lines if d > day)
    got = round(max(0.0, got), 2)
    upi = round(min(got, sum(a for d, a, k in lines if d <= day and not k)), 2)
    return round(got - upi, 2), upi


# S1442_LAB_BALANCE_ONCE (session 732, 18-Dec-2026, his 'Proceed' 05:45): a balance taken on our page (lab_bal 'taken') counts on the
# day it came, under 'Balances received'. When the same bill is ALSO marked paid in Labmate, its 'receipt' holds that money a second
# time: what the two together make above the bill is taken off Labmate's figure again. The bill is measured as it stood when the
# balance was taken (Labmate's log), so a discount given later is never read as money.
def _twice(c, b, taken, got):
    """The part of `got` (what Labmate says was received) that is a balance taken on our page: 0 unless both hold it."""
    t = sum(x["cash"] + x["upi"] for x in taken)
    if t <= 0.5:
        return 0.0
    net = float(b.get("net") or 0)
    if J.has(c, "lm_activity"):
        r = c.execute("SELECT net FROM lm_activity WHERE source=? AND refno=? AND at<=? AND net>0 ORDER BY at DESC, id DESC LIMIT 1",
                      (J.MACHINE, b["refno"], max(x["at"] or "" for x in taken))).fetchone()
        net = max(net, float(r[0])) if r else net
    over = min(t, got, got + t - net) if net > 0.5 else 0.0
    return round(over, 2) if over > 0.5 else 0.0


def _less(cash, upi, over, taken):
    """(cash, upi) without the twice-held money, taken off the way it was paid on our page first."""
    a = min(cash, over, sum(x["cash"] for x in taken))
    b = min(upi, over - a, sum(x["upi"] for x in taken))
    more = over - a - b
    a += min(cash - a, more)
    return round(cash - a, 2), round(max(0.0, upi - (over - a)), 2)


def _taken(c, keys):
    """{bill: its balances taken on our page, on any day}."""
    return {k: [x for x in v if x["kind"] == "taken"] for k, v in J._bal_marks(c, keys).items()}


def _rec_entry(c, bk):
    m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
    s = J.sample(c, m[0]) if m and m[0] else None
    return s


def _rec_money(c, s, bk):
    """(cash, upi) reception took for this sample: its entry, and the entry's balance taken when the report was given
    (the balance pages' own payments are counted apart)."""
    cash, upi = float(s.get("cash") or 0), float(s.get("upi") or 0)
    bal = float(s.get("balance") or 0)
    if bal > 0 and not (bk and c.execute("SELECT 1 FROM lab_bal WHERE bkey=? AND kind='taken'", (bk,)).fetchone()):
        over = J.last_of(J.events_for(c, s["id"], bk), "handed_over")
        try:
            how = json.loads((over or {}).get("value") or "{}").get("bal")
        except ValueError:
            how = None
        if how == "cash":
            cash += bal
        elif how == "upi":
            upi += bal
    return round(cash, 2), round(upi, 2)


def home_charge(c, s, b):
    """S1454: the home collection charge that is in this sample's money and NOT in Labmate's bill (lab_home_rule's row of its booking); 0 when the bill has
    Labmate's own line for it. The drawer holds this money: the statement counts it and says what it is."""
    if not s or not J.has(c, "lab_home_visit") or not J.has(c, "lab_booking"):
        return 0.0
    r = c.execute("SELECT v.visit FROM lab_booking k JOIN lab_home_visit v ON v.booking_id=k.id WHERE k.sample_id=?", (s["id"],)).fetchone()
    if not r and J.has(c, "lab_collect"):                                  # brought by the collector and met by its slip number
        r = c.execute("SELECT v.visit FROM lab_collect k JOIN lab_home_visit v ON v.booking_id=k.booking_id WHERE k.sample_id=?", (s["id"],)).fetchone()
    if not r or not r[0]:
        return 0.0
    q = c.execute("SELECT 1 FROM bill_tests WHERE source=? AND refno=? AND code IN (%s)" % ",".join("?" * len(J.FEE)), (b["source"], b["refno"]) + tuple(J.FEE)).fetchone()
    if not q and J.has(c, "lm_activity"):                                  # a bill with no result line yet: Labmate's log names its tests
        w = c.execute("SELECT booked_test FROM lm_activity WHERE source=? AND refno=? AND act IN ('A','M') AND TRIM(IFNULL(booked_test,''))<>'' ORDER BY id DESC LIMIT 1", (b["source"], b["refno"])).fetchone()
        q = w and ("COLLECTION CHARGE" in w[0].upper() or any(x in w[0] for x in J.FEE))
    return 0.0 if q else float(r[0])


def _say(cash, upi):
    return " + ".join(x for x in (("cash %s" % _fmt(cash)) if cash else "", ("UPI %s" % _fmt(upi)) if upi else "") if x)


def _marked(c, bk, day):
    """S1498 (his 21:05 and 21:10): the discount approved for this bill by the end of that day, or None. An approval of a later day leaves the day as it was closed."""
    try:
        import lab_disc as D                                               # noqa: PLC0415
        return D.on_day(c, bk, day)
    except Exception:                                                      # noqa: BLE001 -- the statement as before
        return None


def day_money(c, day, pays=None):
    """Every patient of the day (Labmate's bills, the sugar series apart, then reception's entries Labmate does not have
    yet), each with its cash and UPI: {"rows", "labmate": [cash, upi, n], "reception": [cash, upi, n], "checks"}."""
    if day == J.today():                                        # an earlier day: the 2-minute matcher's own last match
        J.refresh(c, day)
    bills = [b for b in _bills_of(c, day) if not J.is_bulk(b["srlno"])]
    lines = _receipts_from(c, day)
    paid = {}
    for p in (J.payments_on(c, day) if pays is None else pays):
        paid[p["bkey"]] = paid.get(p["bkey"], 0) + p["cash"] + p["upi"]
    took = _taken(c, [J.bkey(b["source"], b["refno"]) for b in bills])
    rows, seen, nums = [], set(), set()
    for b in bills:
        bk = J.bkey(b["source"], b["refno"])
        nums.add(J.norm_num(b["srlno"]))
        tag, credit = _co_tag(b.get("company"))
        lc, lu = _lab_money(b, lines.get(b["refno"], []), day)
        over = _twice(c, b, took.get(bk, []), lc + lu)
        if over:                                                # S1442: the bill as it stands without Labmate's second entry of it
            lc, lu = _less(lc, lu, over, took[bk])
            b = dict(b, receipt=round(float(b.get("receipt") or 0) - over, 2), bal=round(float(b.get("bal") or 0) + over, 2))
        bal = float(b.get("bal") or 0)
        cash, upi, why, note = lc, lu, "", ""
        s = _rec_entry(c, bk)
        if s:
            seen.add(s["id"])
        rc, ru = _rec_money(c, s, bk) if s and s["kind"] == "lab" else (0.0, 0.0)
        owed = float((s or {}).get("balance") or 0) if s and s["kind"] == "lab" else 0.0
        fee = home_charge(c, s, b) if rc + ru > 0 else 0.0      # S1454
        if fee and lc + lu > 0.5 and abs(rc + ru - fee - lc - lu) < 0.5:
            cash, upi = rc, ru                                  # Labmate has the tests, the drawer the visit's charge too
            note = "₹%s of it is the home collection charge, not in Labmate's bill" % _fmt(fee)
        elif owed > 0.5 and lc + lu > 0.5 and min(abs(rc + ru + owed - lc - lu), abs(rc + ru + owed - fee - lc - lu)) < 0.5:
            cash, upi, bal = rc, ru, owed                       # Labmate says all paid; reception says part is still to come:
            why = "reception: ₹%s still to come · Labmate shows it all paid" % _fmt(owed)      # it counts on the day it comes
        elif rc + ru > 0:
            if abs(rc + ru - lc - lu) < 0.5:
                cash, upi = rc, ru                              # Labmate cannot hold a split: reception's own cash / UPI
                if (lu and not ru) or (lc and not rc):
                    why = "reception %s · Labmate %s" % (_say(rc, ru), _say(lc, lu))
            elif lc + lu < 0.5:
                if paid.get(bk, 0) < rc + ru - 0.5:
                    cash, upi, bal = rc, ru, max(0.0, bal - rc - ru)
                    why = "reception %s · not marked paid in Labmate" % _say(rc, ru)
                else:
                    why = "reception %s, entered twice · counted once, below" % _say(rc, ru)
            else:
                why = "reception %s · Labmate %s (counted)" % (_say(rc, ru), _say(lc, lu))
        ok = None if tag else _marked(c, bk, day)               # S1498: the discount Dr Bhawna or he approved that day is the bill's, Labmate's is only named
        if ok:
            if why.endswith("(counted)"):
                cash, upi, why = rc, ru, ""
            charge = float(b.get("p_charge") or 0) or float(b.get("net") or 0) + float(b.get("disc") or 0)
            disc = round(min(ok, max(0.0, charge + fee - cash - upi - paid.get(bk, 0))), 2)
            was = [x for x in ("discount ₹%s" % _fmt(b.get("disc")) if abs(disc - float(b.get("disc") or 0)) > 0.5 else "", _say(lc, lu).replace("cash ", "cash ₹").replace("UPI ", "UPI ₹") if abs(cash + upi - fee - lc - lu) > 0.5 else "") if x]
            if was:
                note = " · ".join(x for x in (note, "Discount approved ₹%s · Labmate still shows %s" % (_fmt(ok), ", ".join(was))) if x)
            b = dict(b, disc=disc, net=round(charge - disc, 2))
            bal = max(0.0, round(charge - disc + fee - cash - upi, 2))
        bal = max(0.0, round(bal - paid.get(bk, 0), 2))
        rows.append({"b": b, "bkey": bk, "cash": cash, "upi": upi, "bal": 0.0 if tag else bal, "dth": bal if tag else 0.0,
                     "why": why, "note": note, "tag": tag, "credit": credit, "waiting": False, "sample": s})
    for s in J.samples(c, day=day):
        if s["id"] in seen or J.norm_num(s["lab_no"]) in nums:
            continue
        cash, upi = _rec_money(c, s, None) if s["kind"] == "lab" else (0.0, 0.0)
        nm = ""
        if J.has(c, "lab_booking"):
            r = c.execute("SELECT name FROM lab_booking WHERE sample_id=?", (s["id"],)).fetchone()
            nm = (r[0] or "") if r else ""
        b = {"srlno": s["lab_no"], "name": nm or J.no_name(s), "refby": s["book"] if s["kind"] == "lab" else ""}
        left = float(s.get("balance") or 0) + float(s.get("cash") or 0) + float(s.get("upi") or 0) - cash - upi
        rows.append({"b": b, "bkey": None, "cash": cash, "upi": upi, "bal": max(0.0, left), "dth": 0.0, "why": "",
                     "tag": "" if s["kind"] == "lab" else J.KIND_EN[s["kind"]].upper(), "credit": False, "waiting": True, "sample": s})
    rows.sort(key=lambda r: (J.as_int(r["b"]["srlno"]) or 0))

    def add(want):
        x = [r for r in rows if r["waiting"] == want]
        return [round(sum(r["cash"] for r in x), 2), round(sum(r["upi"] for r in x), 2), len(x)]
    return {"rows": rows, "labmate": add(False), "reception": add(True), "checks": sum(1 for r in rows if r["why"])}


def _late_lines(c, day, pays):
    """A balance Labmate itself received that day for an older bill, unless reception entered the same payment."""
    out, have = [], set(p["bkey"] for p in pays)
    for ref, xs in _receipts_from(c, day).items():
        bk = J.bkey(J.MACHINE, ref)
        mine = [(a, k) for d, a, k in xs if d == day]
        if not mine or bk in have:
            continue
        b = c.execute("SELECT bill_date, srlno, name, bal, company, refby, net, receipt FROM bills WHERE source=? AND refno=? AND cancelled=0",
                      (J.MACHINE, ref)).fetchone()
        if not b or (b[0] or "")[:10] >= day or J.is_bulk(b[1]):
            continue
        cash, upi = sum(a for a, k in mine if k), sum(a for a, k in mine if not k)
        tk = _taken(c, [bk]).get(bk, [])                        # S1442: taken on our page on another day -- counted there
        if tk:
            was = c.execute("SELECT SUM(amount) FROM lm_receipt_user WHERE source=? AND refno=? AND rdate>? AND rdate<? AND IFNULL(cancelled,0)=0",
                            (J.MACHINE, ref, (b[0] or "")[:10] + "~", day)).fetchone()[0] or 0       # an earlier line has answered for it
            cash, upi = _less(cash, upi, min(cash + upi, max(0.0, _twice(c, {"refno": ref, "net": b[6]}, tk, float(b[7] or 0)) - was)), tk)
            if cash + upi <= 0.5:
                continue
        left = 0 if _co_tag(b[4])[0] else float(b[3] or 0)
        out.append({"row": {"day": b[0][:10], "lab_no": J.norm_num(b[1]), "name": b[2], "lab_bal": cash + upi + left, "due": left,
                            "doctor": b[5], "net": b[6]},
                    "cash": cash, "upi": upi, "from_who": "Patient", "who": "Labmate", "late": False})
    return out


def _sugar(day, path=None, source=None):
    """[(srl, name, age, sex, ipd, refby, at, refno)] of the day's sugar bulk (7000 / 8000) on one PC, or None (no data)."""
    try:
        if path:
            if not os.path.isfile(path):
                return None
            c = _sq1343.connect("file:%s?mode=ro" % path, uri=True, timeout=5)
        else:
            c = J.con()
    except Exception:                                                      # noqa: BLE001
        return None
    try:
        if not J.has(c, "bills"):
            return None
        q = ("SELECT srlno, name, age, sex, ipd_no, oth_refno, refby, bill_date, refno, source FROM bills WHERE bill_date>=?"
             " AND bill_date<? AND cancelled=0")
        a = list(J.day_span(day))
        if source:
            q += " AND source=?"
            a.append(source)
        out = []
        for srl, nm, age, sex, ipd, oth, ref, bd, refno, src in c.execute(q, a):
            if J.is_bulk(srl):
                out.append({"srl": srl, "name": nm, "age": age, "sex": sex, "ipd": ipd or J.ipd_of(oth), "refby": ref,
                            "at": (bd or "")[11:16], "refno": refno, "source": src})
        out.sort(key=lambda x: (J.as_int(x["srl"]) or 0))
        return out
    finally:
        c.close()


def _sugar_n(day, path=None, source=None):
    """How many sugar tests (the 7000 / 8000 series) one PC's copy holds for the day; None = no copy to read."""
    x = _sugar(day, path, source)
    return None if x is None else len(x)


def sugar_counts():
    """{today: {lab, dth}, yesterday: {lab, dth}} -- S1408, his word: Dr Bhawna sees the running count and yesterday's."""
    t, y = _days()
    return {k: {"lab": _sugar_n(d, None, J.MACHINE), "dth": _sugar_n(d, DTH_DB)} for k, d in (("today", t), ("yesterday", y))}


def statement_data(c, day):
    pays = J.payments_on(c, day)
    M = day_money(c, day, pays)
    rows = M["rows"]
    for r in rows:
        try:
            r["tests"] = ", ".join(t[1] for t in J.tests_of(c, r["b"]["source"], r["b"]["refno"])[:8]) if r["bkey"] else ""
        except Exception:                                                  # noqa: BLE001
            r["tests"] = ""
    bals = [dict(p) for p in pays] + _late_lines(c, day, pays)
    bals.sort(key=lambda p: (p["row"]["day"], J.as_int(p["row"]["lab_no"]) or 0))
    L = J.ledger(c)
    held = [x["row"]["due"] for x in J.staff_dues(c, L) if x["key"].startswith("s:")]      # with a staff member, not in the ledger
    ps = {}
    for place in ("lab", "dth"):
        q = c.execute
        st = J.ps_state(c, place)
        sp = q("SELECT COALESCE(SUM(qty),0) FROM lab_ps WHERE place=? AND kind='spoilt' AND at LIKE ?",
               (place, day + "%")).fetchone()[0]
        used = q("SELECT COALESCE(SUM(qty),0) FROM lab_ps WHERE place=? AND kind='used' AND at LIKE ?",
                 (place, day + "%")).fetchone()[0]
        ps[place] = {"used": used, "in_hand": st["in_hand"], "spoilt": sp}
    sug_lab, sug_dth = _sugar_n(day, None, J.MACHINE), _sugar_n(day, DTH_DB)
    sm = lambda k: round(sum(float(r["b"].get(k) or 0) for r in rows), 2)  # noqa: E731
    su = lambda k: round(sum(r[k] for r in rows), 2)                       # noqa: E731
    money = [("Patients of the day", M["labmate"])]
    if M["reception"][2]:
        money.append(("Patients not in Labmate yet", M["reception"]))
    if bals:                                                               # his 16:35: 'balance' only where a patient owes or pays one
        money.append(("Balances received", [sum(p["cash"] for p in bals), sum(p["upi"] for p in bals), len(bals)]))
    return {"day": day, "rows": rows, "checks": M["checks"], "waiting": M["reception"][2], "money": money,
            "cash": round(sum(m[1][0] for m in money), 2), "upi": round(sum(m[1][1] for m in money), 2),
            "tot": {"charge": sm("p_charge"), "disc": sm("disc"), "net": sm("net"), "cash": su("cash"), "upi": su("upi"),
                    "bal": su("bal"), "dth": su("dth")},
            "bals": bals, "ps": ps, "sugar_lab": sug_lab or 0, "sugar_dth": sug_dth,
            "carry_n": L["n"] + len(held), "carry_total": L["total"] + sum(held)}


STMT_CSS = ("body{margin:0;background:#fff;color:#000;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.3}"
            ".pg{width:720px;margin:0 auto;padding:24px 0;box-sizing:border-box}h1{margin:0;font-size:19px}"
            "table{width:100%;border-collapse:collapse}td,th{padding:3px 5px;text-align:left;vertical-align:top}"
            "th{border-bottom:2px solid #000;font-size:11px;vertical-align:bottom}.n{text-align:right;white-space:nowrap}"
            ".reg{table-layout:fixed;margin-top:12px}.reg thead{display:table-header-group}.reg tbody{break-inside:avoid;"
            "page-break-inside:avoid;border-bottom:1px solid #777}.reg tbody tr:first-child td{padding:2px 5px 0}.reg .sub td{padding:1px 5px 2px;font-size:10.5px}.reg tbody .tot td{padding:4px 5px!important}"
            ".reg .m,.mon .m{font-weight:700;font-size:13px}.nm{font-weight:700;overflow-wrap:anywhere}"
            ".tag{border:1.5px solid #000;padding:0 3px;font-size:10px;font-weight:700;white-space:nowrap}"
            ".inv{background:#000;color:#fff;padding:1px 5px;font-weight:700;font-size:10.5px;white-space:nowrap;"
            "-webkit-print-color-adjust:exact;print-color-adjust:exact}"
            ".top{display:flex;gap:14px;margin-top:10px;align-items:stretch}.mon{border:3px solid #000;flex:1}"
            ".mon td,.mon th{padding:3px 8px;font-size:13px}.mon .tot td{border-top:2px solid #000;font-weight:700;font-size:19px}"
            ".mon .tot td:first-child{font-size:13px;vertical-align:middle}.side{width:218px;border:1.5px solid #000;"
            "padding:6px 10px;box-sizing:border-box}.side div{display:flex;justify-content:space-between;padding:2.5px 0}"
            ".tot td{border-top:3px solid #000;font-weight:700;font-size:13px}.box{border:1.5px solid #000;padding:6px 8px 4px;"
            "margin-top:9px;break-inside:avoid;page-break-inside:avoid}.box td{padding:2px 5px}.box .m{font-weight:700}.bh{font-size:13px;font-weight:700}"
            ".foot{break-inside:avoid;page-break-inside:avoid}.np{margin:0 0 12px}.np a,.np button{font:700 14px Arial;"
            "padding:9px 14px;border:2px solid #000;background:#fff;color:#000;text-decoration:none;margin:0 6px 6px 0;"
            "cursor:pointer;display:inline-block}@page{size:A4 portrait;margin:8mm 10mm}"
            "@media print{.np{display:none}.pg{width:auto;padding:0 2px}}")


def _stmt_name(n):
    """'NAME ( 1234)' -> 'NAME (1234)'; a bracket Labmate cut off is closed."""
    import re as _r
    return _r.sub(r"\(\s*(\d+)\s*\)?\s*$", r"(\1)", (n or "—").strip())


def _stmt_row(r):
    b = r["b"]
    agesex = "/".join(x for x in (str(b.get("age") or "").replace("Yr.", "").replace("Yr", "").strip(),
                                  str(b.get("sex") or "").strip()) if x)
    amt = lambda x: ("<span class='m'>%s</span>" % _fmt(x)) if x > 0.004 else "–"                # noqa: E731
    lab = lambda k: "–" if r["waiting"] else _fmt(b.get(k))                                       # noqa: E731
    sub = []
    if r["waiting"]:
        s = r["sample"]
        sub.append("<span class='inv'>NOT IN LABMATE YET</span> <b>entered at reception</b> %s" % esc(LK.t12(s["at"])))
        if r["tag"]:
            sub.append("<span class='tag'>%s</span>" % esc(r["tag"]))
        if s.get("receipt_no"):
            sub.append("R-%s" % esc(s["receipt_no"]))
        if s.get("slip_no") and not (b["name"] or "").startswith("Slip"):
            sub.append("Slip %s" % esc(s["slip_no"]))
    elif r["tag"]:
        ipd = b.get("ipd_no") or J.ipd_of(b.get("oth_refno"))
        rc = J.receipt_of(b.get("oth_refno")) if r["tag"] == "DTH OPD" else None
        num = (("R-%s" % rc) if rc else "") if r["tag"] == "DTH OPD" else (("IPD %s" % ipd) if ipd and r["tag"] != "DTH IPD"
                                                                         else str(ipd or ""))
        sub.append("<span class='tag'>%s</span> %s" % (r["tag"], esc(num)))
    if r["why"]:
        sub.append("<span class='inv'>CHECK</span> <b>%s</b>" % esc(r["why"]))
    if r.get("note"):
        sub.append("<b>%s</b>" % esc(r["note"]))
    if not r["waiting"]:
        sub.append(esc(r["tests"]) if r["tests"] else "Test not entered in Labmate")
    return ("<tbody><tr><td>%s</td><td><span class='nm'>%s</span> %s</td><td>%s</td><td class='n'>%s</td><td class='n'>%s</td>"
            "<td class='n'>%s</td><td class='n'>%s</td><td class='n'>%s</td><td class='n'>%s</td><td class='n'>%s</td></tr>"
            "<tr class='sub'><td></td><td colspan='9'>%s</td></tr></tbody>" % (
                esc(J.norm_num(b["srlno"])), esc(_stmt_name(b["name"])), esc(agesex), esc(LK.doc(b.get("refby")) or "—"),
                lab("p_charge"), lab("disc"), lab("net"), amt(r["cash"]), amt(r["upi"]), amt(r["bal"]) if r["bal"] > 0.004 else "",
                _fmt(r["dth"]) if r["dth"] > 0.004 else "", " · ".join(sub)))


def statement_html(D, u, made, asof, link_off):
    day, T, ps = D["day"], D["tot"], D["ps"]
    d0 = dt.date.fromisoformat(day)
    near = lambda k: (d0 + dt.timedelta(days=k)).isoformat()              # noqa: E731
    nav = "<a href='%s?d=%s'>‹ %s</a>" % (STMT, near(-1), J.dm(near(-1)))
    if day < J.today():
        nav += "<a href='%s?d=%s'>%s ›</a>" % (STMT, near(1), J.dm(near(1)))
    nav += "<a href='%s?d=%s'>Sugar list</a>" % (SUGAR, day)
    money = "".join("<tr><td>%s <b>(%d)</b></td><td class='n'>%s</td><td class='n'>%s</td><td class='n'>%s</td></tr>" % (
        esc(w), n, _fmt(a), _fmt(p), _fmt(a + p)) for w, (a, p, n) in D["money"])
    side = "".join("<div><span>%s</span><b>%s</b></div>" % x for x in (
        (("Patients", len(D["rows"])),) + ((("Balance, today's patients", "₹ %s" % _fmt(T["bal"])),) if T["bal"] > 0.004 else ())) + (
        ("DTH account", "₹ %s" % _fmt(T["dth"])),
        ("Discount", "₹ %s" % _fmt(T["disc"])),
        ("Still due, all days (%d)" % D["carry_n"], "₹ %s" % _fmt(D["carry_total"])),
        ("To check", "<span class='inv' style='font-size:13px'>%d</span>" % D["checks"] if D["checks"] else "0")))
    olds = "".join(
        "<tr><td>%s</td><td>%s</td><td><b>%s</b><br><span style='font-size:10.5px'>%s</span></td><td class='n'>%s</td><td class='n'>%s"
        "</td><td class='n m'>%s</td><td class='n m'>%s</td><td class='n'>%s</td><td>%s</td><td>%s%s</td></tr>" % (
            J.dm(p["row"]["day"]) if p["row"]["day"] else "–", esc(p["row"]["lab_no"] or "–"), esc(_stmt_name(p["row"]["name"])),
            esc(LK.doc(p["row"].get("doctor"))), _fmt(p["row"]["net"]) if p["row"].get("net") else "–", _fmt(p["row"]["lab_bal"]),
            _fmt(p["cash"]) if p["cash"] else "–", _fmt(p["upi"]) if p["upi"] else "–",
            ("<b>%s</b>" % _fmt(p["row"]["due"])) if p["row"]["due"] > 0.5 else "0", esc(_by(p)),
            esc(display(p["who"]) if p["who"] != "Labmate" else "Labmate"), " (late)" if p["late"] else "") for p in D["bals"])
    hand = lambda p: "%d" % ps[p]["in_hand"] if ps[p]["in_hand"] >= 0 else "issue not entered"    # noqa: E731
    bc, bu = sum(p["cash"] for p in D["bals"]), sum(p["upi"] for p in D["bals"])
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=760'><title>Day "
            "statement %s — NK Pathology</title><style>%s</style></head><body><div class='pg'><div class='np'><button "
            "onclick='window.print()'>Print A4</button>%s</div>" % (J.dm(day), STMT_CSS, nav) +
            "<div style='display:flex;justify-content:space-between;align-items:flex-end;border-bottom:3px solid #000;"
            "padding-bottom:6px'><div><h1>NK PATHOLOGY — DAY STATEMENT</h1><div style='font-size:15px;font-weight:700'>%s</div>"
            "</div><div class='n' style='font-size:11px'>Made %s by %s<br>%s</div></div>" % (
                "%s, %d %s" % (d0.strftime("%A"), d0.day, d0.strftime("%B %Y")), esc(made), esc(display(u)),
                "<span class='inv'>LAB PC NOT ONLINE</span> Labmate up to %s" % esc(asof) if link_off else
                "Labmate up to %s" % esc(asof)) +
            "<div class='top'><table class='mon'><tr><th>MONEY RECEIVED</th><th class='n'>CASH ₹</th><th class='n'>UPI ₹</th>"
            "<th class='n'>TOTAL ₹</th></tr>%s<tr class='tot'><td>TOTAL — match the drawer</td><td class='n' id='cash'>%s</td>"
            "<td class='n' id='upi'>%s</td><td class='n' id='all'>%s</td></tr></table><div class='side'>%s</div></div>" % (
                money, _fmt(D["cash"]), _fmt(D["upi"]), _fmt(D["cash"] + D["upi"]), side) +
            "<table class='reg'><colgroup><col style='width:30px'><col><col style='width:132px'><col style='width:54px'>"
            "<col style='width:50px'><col style='width:54px'><col style='width:62px'><col style='width:62px'><col "
            "style='width:58px'><col style='width:54px'></colgroup><thead><tr><th>Lab No.</th><th>Name</th><th>Ref. by</th>"
            "<th class='n'>Charge</th><th class='n'>Disc</th><th class='n'>Net</th><th class='n'>CASH</th><th class='n'>UPI</th>"
            "<th class='n'>%s</th><th class='n'>%s</th></tr></thead>%s<tbody><tr class='tot'><td colspan='3'>DAY TOTAL"
            " · %d</td>%s</tr></tbody></table>" % (
                "Balance" if T["bal"] > 0.004 else "", "DTH a/c" if T["dth"] > 0.004 else "",
                "".join(_stmt_row(r) for r in D["rows"]) or "<tbody><tr><td colspan='10'>No patients.</td></tr></tbody>",
                len(D["rows"]), "".join("<td class='n'>%s</td>" % (_fmt(T[k]) if T[k] > 0.004 or k not in ("bal", "dth") else "") for k in (
                    "charge", "disc", "net", "cash", "upi", "bal", "dth"))) +
            (("<div class='box'><div class='bh'>BALANCES RECEIVED ON THIS DAY</div><table><tr><th>Date</th><th>Lab No.</th>"
            "<th>Name</th><th class='n'>Bill</th><th class='n'>Bal was</th><th class='n'>CASH</th><th class='n'>UPI</th><th class='n'>Still due</th>"
            "<th>From</th><th>Taken by</th></tr>%s<tr class='tot'><td colspan='5'>TOTAL · %d</td><td class='n'>%s</td><td "
            "class='n'>%s</td><td colspan='3'></td></tr></table></div>" % (
                olds, len(D["bals"]), _fmt(bc), _fmt(bu))) if olds else "") +
            "<div class='foot'><div style='margin-top:8px'>%s<b>Sugar tests</b> Lab PC %d · DTH laptop %s</div>" % (
                "" if not may_desk(u) else "<b>PS used</b> PSNK %d · PSDTH %d &#160; <b>in hand</b> PSNK %s · PSDTH %s &#160; <b>spoilt</b> %d &#160; " % (
                    ps["lab"]["used"], ps["dth"]["used"], hand("lab"), hand("dth"), ps["lab"]["spoilt"] + ps["dth"]["spoilt"]),     # S1443 (D1511): not on reception's
                D["sugar_lab"], "not sending yet" if D["sugar_dth"] is None else D["sugar_dth"]) +
            "<div style='display:flex;justify-content:space-between;margin-top:12px;font-size:13px'><span>Cash counted in drawer "
            "₹ ______________</span><span>Difference ₹ ______________</span></div><div style='display:flex;justify-content:"
            "space-between;margin-top:18px;font-size:13px'><span>Handed over by ____________________</span><span>Received — Dr "
            "Bhawna ____________________</span></div></div></div></body></html>")


def statement_page():
    u = LS.user()
    if not may_stmt(u):
        return Response("Not for this login.", status=403, mimetype="text/plain")
    try:
        c = J.con()
    except Exception as ex:                                                # noqa: BLE001
        return Response("lab.db not readable (%s)" % type(ex).__name__, status=503, mimetype="text/plain")
    try:
        t = J.today()
        day = request.args.get("d") or t
        if not LS.ISO_RE.match(day) or day > t:
            day = t
        D = statement_data(c, day)
        try:
            J.add_event(c, "statement", u, None, None, value=day)
            c.commit()
        except Exception:                                                  # noqa: BLE001
            pass
        asof = c.execute("SELECT MAX(asof) FROM bills WHERE source=?", (J.MACHINE,)).fetchone()[0] or ""
        link = LK.link()
        up_to = LK.t12(asof) if asof[:10] == t else LK.when(J.parse_t(asof))
        html = statement_html(D, u, LK.t12(J.now()), up_to or "—", bool(day == t and link and link["off"]))
        return Response(html, mimetype="text/html", headers={"Cache-Control": "no-store"})
    finally:
        c.close()


def sugar_page():
    u = LS.user()
    if not may_stmt(u):
        return Response("Not for this login.", status=403, mimetype="text/plain")
    t = J.today()
    day = request.args.get("d") or t
    if not LS.ISO_RE.match(day) or day > t:
        day = t
    pc = "dthpc" if request.args.get("pc") == "dthpc" else "labpc"
    lst = _sugar(day, path=DTH_DB) if pc == "dthpc" else _sugar(day, source=J.MACHINE)
    n_lab = len(_sugar(day, source=J.MACHINE) or [])
    dl = _sugar(day, path=DTH_DB)
    n_dth = "—" if dl is None else len(dl)
    tabs = "".join("<a class='%s' href='%s?d=%s&pc=%s'>%s · %s</a>" % ("on" if k == pc else "", SUGAR, day, k, w, n)
                   for k, w, n in (("labpc", "Lab PC", n_lab), ("dthpc", "DTH laptop", n_dth)))
    rows = "".join("<tr><td>%s</td><td>%s %s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        esc(J.norm_num(x["srl"])), esc(x["name"] or "—"), esc("/".join(y for y in (str(x["age"] or "").strip(),
                                                                                  str(x["sex"] or "").strip()) if y)),
        esc(x["ipd"] or "—"), esc((x["refby"] or "—")[:30]), esc(x["at"] or "")) for x in (lst or []))
    body = ("<section><div class='tabs' style='background:none;padding:0'>%s</div><div style='overflow-x:auto'><table class='bk'>"
            "<thead><tr><th>Sr.</th><th>Name</th><th>IPD</th><th>Ref. By</th><th>Billed</th></tr></thead><tbody>%s</tbody>"
            "</table></div><div class='sm2 mu'>View only — the day statement prints the two counts.%s</div></section>" % (
                tabs, rows or "<tr><td colspan='5'>%s</td></tr>" % ("The DTH laptop is not sending yet." if lst is None
                                                                    else "None."),
                "" if day == t else ""))
    r = shell("Sugar tests — NK Pathology", LS.header("Sugar tests", J.dm(day)) + "<div class='bd'>%s</div>" % body, lang="en")
    r.set_data(r.get_data(as_text=True).replace("</style>", BK_CSS + "</style>", 1))
    return r


_rec_balance_page_s1342 = rec_balance_page


def rec_balance_page():
    r = _rec_balance_page_s1342()
    if getattr(r, "status_code", 200) == 200 and hasattr(r, "get_data") and may_stmt(LS.user()):
        h = r.get_data(as_text=True)
        btn = ("<a class='bt' style='display:block;text-align:center;margin-bottom:8px;background:#1b2430' href='%s' "
               "target='_blank'>Day statement — print A4 →</a>" % STMT)
        k = h.find("<div class='bd'>")
        if k >= 0:
            k += len("<div class='bd'>")
            r.set_data(h[:k] + btn + h[k:])
    return r


_modules_s1342 = modules


def modules(u):
    mods = _modules_s1342(u)
    who = _logins(rec_logins(), desk_logins(), {"owner"})
    mods.append({"id": "lab.day_statement", "state": "live", "what": "The day statement (A4, black and white) — made when opened",
                 "door": None, "method": None, "page": STMT, "who": who,
                 "for_you": bool(LS.is_owner(u) or (u and u in who)), "card": None})
    return mods


MODULES_VERSION = 3


_attach_s1342 = attach


def attach(bp, fin_db_getter):
    _attach_s1342(bp, fin_db_getter)
    bp.add_url_rule(STMT, "s1343_statement", statement_page)
    bp.add_url_rule(SUGAR, "s1343_sugar", sugar_page)
    return bp


# =====================================================================================================================
# S1345_LAB_RECEPTION_CARD (NK Pathology, session 708, 15-Dec-2026) -- the Clinic chat's S706 list for the new staff
# homes (Shivani, Alisha, then Sandeep, Surendra, Vikky), his word 04:46 (off-time stays Sukhveer only):
#   * GET /finance/lab/api/reception_card -- the reception card's counts (reception logins + the owner): samples today
#     at reception (the reception list's own rows) . reports waiting at reception to be given (the 'to give' list,
#     7 days at most) . part payments waiting for Dr Bhawna. Counts only, no names; kept 60 s per worker.
#   * The module list, version 4: lab.reception_card (the new door) . lab.centre_entry (/finance/lab/c) . lab.dth_entry
#     (/finance/lab/dth) . lab.subah (/finance/lab/subah) . lab.home_bookings (/finance/lab/r/home).
#   * The logins (lab.balance.readers + shivani, alisha . lab.staff.logins as he decides) are finance settings, written
#     by the installer -- nothing about them is in this file.
# Everything above is unchanged; modules and attach are re-bound. Read only: nothing is written. Labmate is never written.
# =====================================================================================================================
import time as _t1345                                                     # noqa: E402

KIT_S1345 = "S1345_LAB_RECEPTION_CARD"
REC_CARD = "/finance/lab/api/reception_card"
REC_CARD_TTL = 60
_rc_cache = {"at": 0.0, "day": None, "data": None}


def reception_card_data(c):
    """The three counts, each from the page that shows it (reception's list, its 'to give' list, Dr Bhawna's payments)."""
    t = J.today()
    old = _with_us(c)
    return {"ok": True, "kit": KIT_S1345, "day": t,
            "samples_today": len(_rec_list(c, t)),
            "reports_waiting": len(_to_give(c, old)),
            "earlier_open": len(old),                                      # S1418: every earlier day's report still with us
            "part_waiting": len(J.part_waits(c)),
            "url": R, "url_reports": R + "/reports", "url_payments": PAY_PAGE}


def reception_card():
    u = LS.user()
    if not may_rec(u):
        return jsonify({"ok": False, "status": "REFUSED"}), 403
    now = _t1345.time()
    t = J.today()
    d = _rc_cache["data"]
    if d is None or _rc_cache["day"] != t or now - _rc_cache["at"] > REC_CARD_TTL:
        try:
            c = J.con()
        except Exception as ex:                                            # noqa: BLE001
            return jsonify({"ok": False, "status": "ERROR", "message": type(ex).__name__}), 503
        try:
            d = reception_card_data(c)
        except Exception as ex:                                            # noqa: BLE001
            return jsonify({"ok": False, "status": "ERROR", "message": type(ex).__name__}), 500
        finally:
            c.close()
        _rc_cache.update(at=now, day=t, data=d)
    r = jsonify(dict(d, age_s=int(now - _rc_cache["at"])))
    r.headers["Cache-Control"] = "no-store"
    return r


def _collect_lists():
    """lab_collect's own login lists (imported here, late: lab_collect imports this file)."""
    try:
        import lab_collect as _C                                           # noqa: PLC0415
        return _C.collectors(), _C.centre_logins(), _C.dth_logins(), _C.APP, _C.DTH, _C.HOME
    except Exception:                                                      # noqa: BLE001
        return [], [], [], "/finance/lab/c", "/finance/lab/dth", "/finance/lab/r/home"


_modules_s1343 = modules


def modules(u):
    mods = _modules_s1343(u)
    col, cen, dth, app, dth_page, home = _collect_lists()
    staff = _set("lab.staff.logins", "ranjit,sukhveer")
    add = [
        {"id": "lab.reception_card", "state": "live",
         "what": "Reception card: samples today at reception, reports waiting to be given, part payments waiting for "
                 "Dr Bhawna (counts only)",
         "door": REC_CARD, "method": "GET", "page": R, "who": _logins(rec_logins(), {"owner"})},
        {"id": "lab.centre_entry", "state": "live", "what": "The centres' app (one page for all doctors' centres)",
         "door": None, "method": None, "page": app, "who": _logins(set(col), set(cen), {"owner"})},
        {"id": "lab.dth_entry", "state": "live", "what": "The DTH app (DTH OPD / IPD / Ayushman / TPA samples)",
         "door": None, "method": None, "page": dth_page, "who": _logins(set(dth), {"owner"})},
        {"id": "lab.subah", "state": "live", "what": "The lab staff's morning list (its count is lab.staff_card's subah.n)",
         "door": None, "method": None, "page": "/finance/lab/subah", "who": _logins(staff, {"owner"})},
        {"id": "lab.home_bookings", "state": "live", "what": "Home collection bookings",
         "door": None, "method": None, "page": home, "who": _logins(rec_logins(), desk_logins(), {"owner"})},
    ]
    owner = LS.is_owner(u)
    for m in add:
        m["for_you"] = bool(owner or (u and u in m["who"]))
        m["card"] = None
    return mods + add


MODULES_VERSION = 4


_attach_s1343 = attach


def attach(bp, fin_db_getter):
    _attach_s1343(bp, fin_db_getter)
    bp.add_url_rule(REC_CARD, "s1345_reception_card", reception_card)
    return bp
