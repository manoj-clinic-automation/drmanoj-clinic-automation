#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_enquiry.py -- S1458_LAB_OWNER_AND_ENQUIRY (NK Pathology, session 734, 18-Dec-2026; module E of his final list, S731; his 12:12). RECEPTION'S ENQUIRY: one box for what a
patient asks, at the counter or on the phone.

  A MODULE  of lab_tools ('enquiry'). It is given to NOBODY until he gives it on /finance/lab/tools; he and Dr Bhawna may open it.
  THE PAGE  /finance/lab/tools/enquiry         a test or a package: rate, fasting, report time, vial, where it is done, what is inside; a locality: do we go there, what it costs;
                                               the address and the hours. From each, one tap to the Estimate (the item already in it) or to the WhatsApp page.
  PATIENTS  /finance/lab/tools/enquiry/find    POST only, so that no name stands in an address. By name, by today's Lab No., or '14 Dec 3': is the report ready, where is it, what is
                                               still to be paid. NEVER a reading, a critical value or PS (his word 19:03, 17-Dec).
Rates, fasting, times: the test master (lab_master); a test nobody has confirmed says 'ask the lab'. The report's stage: Dr Bhawna's own rule (lab_bhawna_pages.stage), the money: the
balance ledger (lab_journey.bal_of). Nothing is written. Mounted after lab_send. Labmate is never written.

S1464 (his 13:38, 18-Dec-2026): the older test search (/finance/lab/test, lab_finder, 66 tests) opens THIS list for whoever could open that one: every test of the master, the
packages and the localities, the number for the form of a test that goes out, and no outside lab's name but for our own lab's staff, who send the sample. The patients' part is on
it only for a login that has the Enquiry. ?old=1 opens the older page."""
import json
import os
import re
import sys

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_bhawna_pages as BP                                              # noqa: E402
import lab_finder as FI                                                    # noqa: E402
import lab_home_rule as H                                                  # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_send as SN                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1458_LAB_OWNER_AND_ENQUIRY"
ENQ = LT.BASE + "/enquiry"
FIND = ENQ + "/find"
TOOL = ("enquiry", "Enquiry", ENQ, "One search for what patients ask: a test, a package, home collection, or whether a report is ready. No readings. Given to nobody until you give it.")
MANY = 10
esc = LK.esc


# ------------------------------------------------------------------------------------------------------------ tests, packages, places
def items(c, names=False):
    """What the page searches: [{k, id, n, r, w, f, h, s, at, ...}] -- k: t a test, p a package, a a locality. No cost, no name of a patient."""
    LM, M = SN._master(c)
    by, out = M["by"], []
    for p in SN.packs(M):
        ts = [by[i] for i in p["tests"] if i in by]
        bad = [SN.short(t) for t in ts if not t["ok"]]
        nm = p["name"].replace("\u00a0", " ")
        out.append({"k": "p", "e": 1, "id": p["key"], "n": nm, "r": J.inr(p["price"]), "m": J.inr(p["mrp"]) if p["mrp"] and p["mrp"] > p["price"] else "", "c": LM.count(p["tests"], by), "in": ", ".join(SN.short(t) for t in ts),
                    "w": "%s package %s %s" % (nm, " ".join(t["name"] + " " + LT.find_words(LM, by, t) for t in ts) if not re.match(r"screen|essential|elderly|young|pre", nm, re.I) else "full body checkup health", ""),
                    "f": fasting(ts, bad), "h": report(ts, bad), "home": SN.home_line(p["price"], ["PKG:" + p["key"]])})
    for t in M["tests"]:
        if LT.shown(t) or (t["on"] and not t["rate"] and not t["old"] and not t["pan"] and not t["id"].startswith("n:")):      # no rate yet: found, and said so
            bad = [] if t["ok"] else [t["name"]]
            x = {"k": "t", "e": 1 if LT.shown(t) else 0, "id": t["id"], "n": t["name"], "r": J.inr(t["rate"]) if t["rate"] else "", "w": " ".join([t["name"], LT.find_words(LM, by, t)]), "f": fasting([t], bad), "h": report([t], bad),
                 "s": LT.vial(t) if t["ok"] else "", "in": t["mem"] or ""}
            if t["w"] != "NK":
                y = next((y for y in (FI.row_of(n) for n in [t["name"]] + [n for _k, n in t["lm"]]) if y and y["w"] != "NK"), None)
                x.update(away(y, t["no"], t["w"], names))
                if not x["r"] and (y or {}).get("p"):                      # not decided on his page yet: the outside list's price, as this search has always shown it
                    x["r"] = J.inr(FI.price_of(y, M.get("ans") or {}))
            out.append(x)
    have = [" %s " % re.sub(r"[^a-z0-9]+", " ", (x["n"] + " " + x["w"]).lower()) for x in out]
    ans = M.get("ans") or {}
    for y in FI.ROWS:                                                      # a test that only the outside list has: its price is there, the Estimate does not hold it
        w = [z for z in re.sub(r"[^a-z0-9]+", " ", re.split(r"[(,]", y["n"])[0].lower()).split() if len(z) > 1]
        if y["w"] != "NK" and not any(all(" " + z in h for z in w) for h in have):
            out.append(dict({"k": "t", "e": 0, "id": "", "n": y["n"], "r": J.inr(FI.price_of(y, ans)), "w": y["k"], "f": "ज़रूरी, 10 से 12 घंटे। पानी पी सकते हैं।" if "खाली पेट" in y["s"] else "लैब से पूछें",
                             "h": "%s में" % FI.report_words(y) if isinstance(y["d"], (int, float)) else FI.report_words(y), "s": "", "in": ""}, **away(y, y["c"], y["w"], names)))
    r = H.rule()
    for a, xs in ((1, r["inside"]), (0, r["ask"])):
        for n in xs:
            sp = list(H.SPELT.get(n, ()))
            out.append({"k": "a", "n": n + (" (%s)" % sp[0] if n in H.SHOWN else ""), "in": a, "w": " ".join([n] + sp) + " home collection ghar", "ks": sorted(set(H.place_key(z) for z in [n] + sp))})
    return out, r


def away(y, no, lab, names):
    """What is said of a test that goes outside: the number for the form, the sample, the note -- the lab's name for our own lab's staff alone."""
    s = ((y or {}).get("s") or "").replace("खाली पेट · ", "")
    return dict({"at": 1, "no": no or ((y or {}).get("c") or "") or ""}, **dict(({"s": s} if s else {}), **dict(({"nt": y["h"]} if (y or {}).get("h") else {}), **({"lab": lab} if names else {}))))


def fasting(ts, bad):
    return "ज़रूरी, 10 से 12 घंटे। पानी पी सकते हैं।" if any(t["f"] for t in ts) else "लैब से पूछें" if bad else "ज़रूरी नहीं"


def report(ts, bad):
    return "लैब से पूछें" if bad else "%s में" % SN.hours(max([t["h"] for t in ts] or [3]))


# ------------------------------------------------------------------------------------------------------------ a patient's report
def said(c, d):
    """(the state in the staff's words, its colour, what to do) -- where the report is, never what it says."""
    st = BP.stage(d, 1)
    if st == "given":
        to = (J._val(d["over"]).get("to") or "") if d["over"] else ""
        return "रिपोर्ट दे दी" + (" (%s)" % to if to and to != "मरीज़" else ""), "g", ("%s को" % J.dm((d["over"]["at"] or "")[:10])) if d["over"] and d["over"].get("at") else ""
    if st in ("rec", "print"):                                             # S1459: a paper is here; are all the tests of the bill on it? (reception's own hand-over rule)
        ln = "रिसेप्शन पर है। मरीज़ ले सकते हैं।" if st == "rec" else "अभी लैब में है। लैब से मँगा लें।"
        left, sure = J.still_to_come(c, d)
        if left:
            return "कुछ टेस्ट की रिपोर्ट तैयार है", "a", "%s बाकी है: %s।" % (ln, ", ".join(x[1] for x in left))
        return "रिपोर्ट तैयार है", "g" if st == "rec" and sure else "a", ln + ("" if sure else " पूरी है या नहीं, लैब से पूछ लें।")
    if J.doc_waits(d) or d["proc"] or d["part"]:
        chip, _col, ln = W._place(d)
        return "अभी तैयार नहीं", "r" if J.overdue(d) else "a", " · ".join(x for x in (chip, ln) if x)
    if not d["bill"]:
        return "अभी तैयार नहीं", "a", "Labmate में अभी नहीं चढ़ा। लैब से पूछें।"
    if d["late_min"]:
        return "अभी तैयार नहीं", "r", "देर हो रही है। लैब से पूछकर बताएँ।"
    return "अभी तैयार नहीं", "a", "%s तक मिलेगी" % LK.promised(d) if d["due"] else "समय तय नहीं। लैब से पूछें।"


def money(c, d):
    """('₹300 बाकी' | 'पैसा पूरा' | 'DTH' | '', is something due)"""
    if W.is_dth(d):
        return "DTH", False
    r = J.bal_of(c, d["bkey"]) if d["bkey"] else None
    if r is None:
        s = float((d["sample"] or {}).get("balance") or 0)
        return ("%s बाकी" % J.inr(s), True) if s > 0.5 and not J.paid_at_giving(d["events"]) else ("", False)
    return ("%s बाकी" % J.inr(r["due"]), True) if r["state"] == "open" and r["due"] > 0.5 else ("पैसा पूरा", False)


def look(c, q):
    """(the cards of the patients found, newest first; the words when there is none)"""
    q = re.sub(r"\s+", " ", str(q or "")).strip()[:40]
    day = re.fullmatch(r"\d{1,4}", q)
    if day:
        t = J.today()
        hits = [(b["source"], b["refno"]) for bl in J.day_bills(c, t).values() for b in bl if J.norm_num(b["srlno"]) == J.norm_num(q)]
        no = "आज Lab No. %s नहीं है। पुराने दिन के लिए ऐसे लिखें: 14 Dec 3" % q
    else:
        hits, no = BP.find(c, q)
        no = "ये तारीख़ सही नहीं है। ऐसे लिखें: 14 Dec 3" if "date" in no else "इस नाम या नंबर की रिपोर्ट नहीं मिली।" if no.startswith("No ") else "नाम के कम से कम तीन अक्षर अंग्रेज़ी में लिखें, या Lab No."
    out = []
    for src, ref in hits[:MANY]:
        d = J.item_of(c, None, J.bkey(src, ref))
        if not d:
            continue
        w, col, ln = said(c, d)
        m, due = money(c, d)
        out.append({"n": BP.name(d), "no": "Lab No. %s, %s%s" % (J.norm_num(d["lab_no"] or (d["bill"] or {}).get("srlno")), J.dm(d["day"]), "" if d["day"][:4] == J.today()[:4] else " " + d["day"][:4]), "t": BP.tests_s(d), "st": w, "c": col, "ln": ln, "m": m, "due": 1 if due else 0})
    return out, "" if out else no


def find():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LT.may(u, "enquiry"):
        return jsonify(ok=False, error="ये आपके लिए नहीं"), 403
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, error="लैब का डेटा अभी नहीं मिला, एक मिनट में फिर करें"), 503
    try:
        xs, no = look(c, j.get("q"))
        r = jsonify(ok=True, rows=xs, no=no, more=1 if len(xs) == MANY else 0)
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ the page
CSS = ("[hidden]{display:none!important}.eq{font-size:20px!important;font-weight:700;width:100%;min-height:54px}.ech{display:flex;flex-wrap:wrap;gap:8px}.ech .kbt{min-height:44px}.er1{background:#fff;border:1px solid #A9BAB3;border-radius:12px;margin:0 0 8px}"
       ".er1>summary{list-style:none;cursor:pointer;display:flex;gap:10px;align-items:center;min-height:52px;padding:6px 12px}.er1>summary::-webkit-details-marker{display:none}.er1>summary span{flex:1;font-size:17px;font-weight:700;line-height:1.3}.er1>summary span i{display:block;font-style:normal;font-size:14px;font-weight:600;color:#2C3A36}"
       ".er1>summary b{font-size:18px;white-space:nowrap}.er1 dl{margin:0;padding:0 12px;display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 14px;font-size:16px;line-height:1.45}.er1 dt{color:#2C3A36;font-weight:600;font-size:14px;padding-top:2px}.er1 dd{margin:0;font-weight:700}.er1 .ku{padding:10px 12px 12px}"
       ".ept{background:#fff;border:1px solid #A9BAB3;border-left:6px solid #7F918B;border-radius:12px;padding:10px 12px;margin:0 0 8px;font-size:15px;line-height:1.45}.ept.g{border-left-color:#1B5E38}.ept.a{border-left-color:#B7791F}.ept.r{border-left-color:#9E2318}.ept .l2{display:flex;gap:10px;justify-content:space-between}.ept b{font-size:17px}.ept .st{font-size:17px;font-weight:800}.g .st{color:#1B5E38}.a .st{color:#6B4200}.r .st{color:#9E2318}.due{color:#9E2318;font-weight:800}.eno{margin:0 12px 10px;border:2px solid #0B5F5F;background:#EAF4F3;border-radius:10px;padding:8px 12px;display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:15px;font-weight:700}.eno b{font-size:28px;letter-spacing:1px;color:#073F3F}")
PJS = r"""
var $=function(i){return document.getElementById(i)},HI=[['गंज','ganj'],['बुखार','fever'],['शुगर','sugar'],['थायरॉइड','thyroid'],['थायराइड','thyroid'],['लिवर','liver'],['किडनी','kidney'],['विटामिन','vitamin'],['हड्डी','bone'],['खून','blood'],['पेशाब','urine'],['यूरिन','urine'],['घर','ghar'],['पूरा','full body'],['चेकअप','checkup'],['डेंगू','dengue'],['मलेरिया','malaria'],['टाइफाइड','typhi'],['गर्भ','pregnancy'],['कोलेस्ट्रॉल','cholesterol']];
function e2(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function norm(q){q=q.toLowerCase().replace(/\./g,'');HI.forEach(function(x){q=q.split(x[0]).join(' '+x[1]+' ')});return q.replace(/[^a-z0-9+\u0900-\u097f]+/g,' ').trim()}
IT.forEach(function(x){x.q=' '+norm(x.n+' '+(x.w||''))+' '});
function rank(x,q,ws){var n=' '+norm(x.n)+' ';return (n.indexOf(' '+q+' ')===0?0:n.indexOf(' '+q)>=0?1:ws.every(function(w){return n.indexOf(w)>=0})?2:3)+(x.k==='p'?0:.5)}
function dl(a){return '<dl>'+a.filter(function(x){return x[1]}).map(function(x){return '<dt>'+x[0]+'</dt><dd>'+e2(x[1])+'</dd>'}).join('')+'</dl>'}
function kk(s){s=String(s||'').toLowerCase().replace(/[^a-z\u0900-\u097f]+/g,'');if(/[\u0900-\u097f]/.test(s)){return s.replace(/\u093c/g,'')}[['sh','s'],['ph','f'],['q','k'],['ck','k'],['w','v'],['z','j']].forEach(function(x){s=s.split(x[0]).join(x[1])});return (s.slice(0,1)+s.slice(1).replace(/[aeiouyh]/g,'')).replace(/(.)\1+/g,'$1')}
function near(a,b){if(Math.abs(a.length-b.length)>1)return false;var i=0,j=0,d=0;while(i<a.length&&j<b.length){if(a[i]===b[j]){i++;j++;continue}if(++d>1)return false;if(a.length>b.length)i++;else if(b.length>a.length)j++;else{i++;j++}}return d+(a.length-i)+(b.length-j)<=1}
function place(x,k,raw){return x.ks.some(function(y){return y===k||(k.length>2&&y.indexOf(k)===0)||(k.length>3&&raw.length>5&&y.length>3&&near(y,k))})}
function bts(x){if(!x.e)return '<div class="ku"></div>';var v=encodeURIComponent(x.id),h='';if(EST){h+="<a class='kbt gn' href='"+EST+"?add="+(x.k==='p'?'PKG:':'')+v+"'>Estimate बनाएँ</a>"}if(SND){h+="<a class='kbt' href='"+SND+(x.k==='p'?'?pkg=':'?t=')+v+"'>WhatsApp पर भेजें</a>"}return h?"<div class='ku'>"+h+'</div>':''}
function card(x,open){if(x.k==='a'){return "<div class='ept "+(x.in?'g':'a')+"'><div class='st'>"+e2(x.n)+': '+(x.in?'हमारे एरिया में ✓':'पहले पूछना होगा')+'</div><div>'+(x.in?e2(HOME):'Dr Manoj या Dr Bhawna हाँ करेंगे, तब चार्ज बताएँ। Estimate से बुक करें, पूछने का मैसेज अपने आप जाएगा।')+'</div></div>'}
 if(x.k==='p'){return "<details class='er1'"+(open?' open':'')+"><summary><span>"+e2(x.n)+'<i>पैकेज, कुल '+x.c+' टेस्ट</i></span><b>'+x.r+'</b></summary>'+dl([['MRP',x.m],['टेस्ट',x.in],['खाली पेट',x.f],['रिपोर्ट',x.h],['घर से',x.home]])+bts(x)+'</details>'}
 return "<details class='er1'"+(open?' open':'')+"><summary><span>"+e2(x.n)+(x.at?'<i>बाहर जाता है'+(x.lab?': '+e2(x.lab):'')+(x.no?' · नंबर '+e2(x.no):'')+'</i>':'')+'</span><b>'+(x.r||'रेट पूछें')+'</b></summary>'+(x.no?"<div class='eno'><span>फ़ॉर्म पर यह नंबर लिखें</span><b>"+e2(x.no)+'</b></div>':'')+dl([['खाली पेट',x.f],['रिपोर्ट',x.h],[x.at?'सैंपल':'वायल',x.s],['ध्यान दें',x.nt],['कहाँ',x.at?'बाहर जाता है':'हमारी लैब में'],['इसमें',x.in],['Estimate',x.e?'':x.r?'इसमें अभी नहीं है। रेट यहाँ से बताएँ।':'रेट अभी तय नहीं। लैब से पूछें।']])+bts(x)+'</details>'}
var LASTQ='';
function run(){var raw=$('q').value.trim(),q=norm(raw),o=$('hit');$('pt').innerHTML='';LASTQ='';$('cl').hidden=!raw;$('ech').hidden=!!raw;$('st0').hidden=!!raw;if(q.length<2&&!/^\d+$/.test(raw)){o.innerHTML='';$('ask').hidden=true;return}
 var ws=q.split(' '),h=/^\d+$/.test(raw)||/^\d{1,2}[ \/-]?[a-z]{3,9}[ ,]+\d+$/i.test(raw)?[]:IT.filter(function(x){return ws.every(function(w){return x.q.indexOf(' '+w)>=0})});
 if(!h.length&&q.length>2&&!/\d/.test(q)){h=IT.filter(function(x){return ws.every(function(w){return x.q.indexOf(w)>=0})})}
 var pk=kk(raw);if(pk.length>1&&raw.length>2&&!/\d/.test(raw)){IT.forEach(function(x){if(x.k==='a'&&h.indexOf(x)<0&&place(x,pk,raw))h.push(x)})}
 if(!h.length&&ws.length>1&&!/\d/.test(q)){h=IT.filter(function(x){return x.k==='t'&&ws.some(function(w){return w.length>2&&(' '+norm(x.n)+' '+x.q).slice(0,160).indexOf(' '+w)>=0})})}
 h.sort(function(a,b){return rank(a,q,ws)-rank(b,q,ws)});o.innerHTML=h.slice(0,14).map(function(x){return card(x,h.length===1)}).join('')+(h.length>14?"<div class='kl'>और भी हैं। नाम थोड़ा और लिखें।</div>":'');
 if(!PAT){$('ask').hidden=true;if(!h.length){o.innerHTML="<div class='kl'>नहीं मिला। नाम का कोई हिस्सा लिखें।</div>"}return}$('ask').hidden=false;$('ask').textContent=h.length?'“'+raw+'” नाम का मरीज़ खोजें':'मरीज़ की रिपोर्ट खोजें';if(!h.length){clearTimeout(window._t);window._t=setTimeout(function(){if($('q').value.trim()===raw)pat()},500)}}
function pat(){var q=$('q').value.trim();if(!q||q===LASTQ)return;LASTQ=q;$('pt').innerHTML="<div class='kl'>खोज रहे हैं…</div>";
 fetch('%FIND%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:q})}).then(function(r){return r.json()}).then(function(j){if($('q').value.trim()!==q)return;if(!j.ok){$('pt').innerHTML="<div class='err'>"+e2(j.error)+'</div>';LASTQ='';return}
  $('pt').innerHTML=(j.rows.length?'<h2>मरीज़</h2>':'')+j.rows.map(function(x){return "<div class='ept "+x.c+"'><div class='l2'><b>"+e2(x.n)+'</b>'+(x.m?"<span class='"+(x.due?'due':'')+"'>"+e2(x.m)+'</span>':'')+"</div><div class='kl'>"+e2(x.no)+(x.t?' · '+e2(x.t):'')+"</div><div class='st'>"+e2(x.st)+'</div>'+(x.ln?'<div>'+e2(x.ln)+'</div>':'')+'</div>'}).join('')+(j.rows.length?'':"<div class='kl'>"+e2(j.no)+'</div>')+(j.more?"<div class='kl'>सबसे नए 10 दिखाए हैं। नाम पूरा लिखें।</div>":'');$('ask').hidden=true})
 .catch(function(){LASTQ='';$('pt').innerHTML="<div class='err'>नेट नहीं है, फिर से कीजिए</div>"})}
function put(t){$('q').value=t;run();window.scrollTo(0,0)}
run();
"""
CHIPS = ("पूरा चेकअप", "बुखार", "शुगर", "थायरॉइड", "विटामिन", "डेंगू", "किडनी", "लिवर", "घर से सैंपल")


def _enquiry(c, u, old=None):
    """old: the older search's back link -- the same list under its own name."""
    pat = LT.may(u, "enquiry")
    its, r = items(c, W.may_lab(u) and not (LS.is_owner(u) or u in W.desk_logins() or W.may_rec(u)))
    home = ("%s तक की जाँच पर %s, उससे ऊपर फ़्री।" % (J.inr(r["above"]), J.inr(r["charge"])) + (" %s में हमेशा फ़्री।" % ", ".join(r["free"]) if r["free"] else "")) if r["charge"] else "घर से सैंपल फ़्री।"
    p = SN.phone()
    body = ("<div class='cd'><label class='lbl' for='q'>%s</label><input class='in eq' id='q' type='search' autocomplete='off' autocapitalize='none' spellcheck='false' placeholder='%s' oninput='run()'>"
            "<div class='ku' id='cl' hidden><button type='button' class='kbt' onclick=\"put('');document.getElementById('q').focus()\">साफ़ करें</button></div><div class='ech' id='ech'>%s</div></div>"
            "<div id='hit' aria-live='polite'></div><div class='ku'><button type='button' class='kbt' id='ask' onclick='pat()' hidden></button></div><div id='pt' aria-live='polite'></div>"
            "<div id='st0'><details class='er1'><summary><span>पता और समय</span></summary>%s%s</details><details class='er1'><summary><span>घर से सैंपल</span></summary><dl><dt>चार्ज</dt><dd>%s</dd><dt>एरिया</dt><dd>%s</dd><dt>पहले पूछें</dt><dd>%s</dd></dl><div class='ku'></div></details>"
            "%s</div>" % (
                "टेस्ट, पैकेज, मोहल्ला या मरीज़ का नाम" if pat else "टेस्ट, पैकेज या मोहल्ला", "जैसे CBC, vitamin, Qila, Farhan" if pat else "जैसे CBC, vitamin, Qila",
                "".join("<button type='button' class='kbt' onclick=\"put('%s')\">%s</button>" % (x, x) for x in CHIPS),
                "<dl><dt>पता</dt><dd>%s</dd><dt>सोमवार से शनिवार</dt><dd>%s</dd><dt>रविवार</dt><dd>%s</dd>%s</dl>" % (esc(SN.word("address")), esc(SN.word("week")), esc(SN.word("sunday")), "<dt>फ़ोन</dt><dd>%s</dd>" % p if p else ""),
                "<div class='ku'><a class='kbt' href='%s?k=loc'>WhatsApp पर भेजें</a></div>" % SN.SEND if LT.may(u, "send") else "<div class='ku'></div>", esc(home), esc(", ".join(r["inside"])), esc(", ".join(r["ask"]) + ", या लिस्ट में न हो"),
                "<div class='kl'>मरीज़ की रिपोर्ट: नाम के तीन अक्षर, या आज का Lab No., या पुराने दिन के लिए 14 Dec 3</div>" if pat else ""))
    js = "var IT=%s,EST=%s,SND=%s,HOME=%s,PAT=%s;" % tuple(json.dumps(x, ensure_ascii=False).replace("<", "\\u003c") for x in (its, W.EST if LT.may(u, "estimate") else "", SN.SEND if LT.may(u, "send") else "", home, pat)) + PJS.replace("%FIND%", FIND)
    hd = LS.header("टेस्ट, रेट, रिपोर्ट का समय", back=old) if old is not None else LS.header("मरीज़ ने पूछा · Enquiry")
    x = W.shell("Enquiry — NK Pathology" if old is None else "टेस्ट और रेट — NK Pathology", hd + "<div class='bd'>%s%s</div><script>%s</script>" % (body, LT.links(u, "enquiry"), js))
    x.set_data(x.get_data(as_text=True).replace("</style>", CSS + "</style>", 1))
    return x


# ------------------------------------------------------------------------------------------------------------ the Estimate opened with one item in it
ADD = r"""(function(){var w=%s,i=-1;for(var k=0;k<IT.length;k++){if(w.indexOf(IT[k].c)>=0){i=IT[k].i;break}}if(i<0)return;add(i);var o=document.getElementById('cart');if(o&&o.scrollIntoView){o.scrollIntoView({block:'center'})}try{history.replaceState(null,'',location.pathname)}catch(x){}})();"""


def codes(c, a):
    """The Estimate's own codes of one test of the master, or of a package."""
    if a.startswith("PKG:"):
        return [a]
    _LM, M = SN._master(c)
    t = M["by"].get(a)
    if t is None:
        return []
    rows = M["m5"]["by_key"]
    return [rows[k]["code5"] for k in t["keys"] if k in rows and rows[k].get("code5")] + [k[3:] for k in t["keys"] if k.startswith("lm:")] + ["T:" + t["id"]]


def _w_estimate(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        want = request.args.get("add") or ""
        try:
            if want and getattr(r, "status_code", 0) == 200:
                c = J.con()
                try:
                    cs = codes(c, want[:80])
                finally:
                    c.close()
                h = r.get_data(as_text=True)
                i = h.rfind("</body>")
                if cs and i > 0:
                    r.set_data(h[:i] + "<script>%s</script>" % (ADD % json.dumps(cs).replace("<", "\\u003c")) + h[i:])
        except Exception:                                                  # noqa: BLE001 -- the Estimate opens empty, as ever
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_finder(fn):
    """The older search's address: this list, for whoever could open that page; on any fault, or with ?old=1, the older page."""
    def w(*a, **k):
        u = LS.user()
        if request.args.get("old") == "1" or not FI.may(u):
            return fn(*a, **k)
        b = request.args.get("b")
        back = FI.BACK.get(b) or ""
        if b == "c" and re.match(r"^[a-z0-9_]{1,30}$", request.args.get("as") or ""):
            back += "?as=" + request.args["as"]
        try:
            c = J.con()
            try:
                return _enquiry(c, u, back)
            finally:
                c.close()
        except Exception as ex:                                            # noqa: BLE001
            print("lab_enquiry: the list could not be drawn, the older page is shown: %s" % type(ex).__name__, file=sys.stderr)
            return fn(*a, **k)
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] == "s1427_finder" and not getattr(fn, "_s1464", False):
            vf[ep] = _w_finder(fn)
            vf[ep]._s1464 = True
        if ep.rsplit(".", 1)[-1] == "s1297_estimate" and not getattr(fn, "_s1458", False):
            vf[ep] = _w_estimate(fn)
            vf[ep]._s1458 = True


_logins = LT.logins


def logins(tool):
    """This module starts with nobody; the others start as lab_tools says."""
    return [] if tool == "enquiry" and LS.setting("lab.tool.enquiry.logins", None) is None else _logins(tool)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_send."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if TOOL not in LT.TOOLS:
        LT.TOOLS = (TOOL,) + LT.TOOLS
        LT.logins = logins
        W.MODULES_VERSION += 1
    bp.add_url_rule(ENQ, "s1458_enquiry", LT.frame(_enquiry, "Enquiry", lambda u: LT.may(u, "enquiry")))
    bp.add_url_rule(FIND, "s1458_find", find, methods=["POST"])
    bp.record(_wrap)
    return bp
