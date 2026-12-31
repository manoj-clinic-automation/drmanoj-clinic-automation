#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthtree.py -- S1777_NK_DTH_TREE (NK Pathology, session 829, 31-Dec-2026; his 20:44: "Segregate unpaid by financial year, then by months, and then by patients, all expandable at same page, inline,
and i should be able to add my entries there to update each"). EVERY UNPAID CASE, year > month > patient, on /finance/lab/dthpay, with the entry on the patient's own row.

  section(c, u, T)                      the list; the newest year, month and patient first
  POST /finance/lab/dthpay/tree/do      {"key", "v", "month"?, "paid"?, "note"?}: v = paid / unpaid / cash / other / same, or '' = the entry taken back. It is lab_dthpay's own mark; the answer carries the new sums.

The cases are lab_dthpay's left(c), so the sums are those of the receivable. A case on a confirmed statement whose line still waits for an answer (lab_dthauto) is shown, and answered there."""
import json
import os
import re
import sys

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_dthauto as A                                                    # noqa: E402
import lab_dthpay as P                                                     # noqa: E402

J, LS, esc, No = P.J, P.LS, P.esc, P.No
KIT = "S1777_NK_DTH_TREE"
OLDER = "older statement "                                                 # lab_dthsum's own lines: they have their own button


def place(x):
    """(financial year, month) a case stands under: the day it was discharged, else admitted; the register's month for the older years, and where the day is of another year than the register's."""
    d, m = (x["dod"] or x["doa"] or "")[:7], (x["month"] or "")[:7]
    for q in ((m, d) if x["fy"] < "2026-27" else (d, m)):
        if P.YM.match(q) and P.fy_of(q + "-01") == x["fy"]:
            return x["fy"], q
    q = next((q for q in (d, m) if P.YM.match(q) and q >= "2023-04"), "")
    return (P.fy_of(q + "-01"), q) if q else (x["fy"], "")


def tree(c):
    """[(year, [(month, [case])])], the newest first."""
    out = {}
    for x in P.left(c):
        fy, m = place(x)
        out.setdefault(fy, {}).setdefault(m, []).append(x)
    day = lambda x: (x["dod"] or x["doa"] or "", x["key"])                  # noqa: E731
    return [(fy, [(m, sorted(q, key=day, reverse=True)) for m, q in sorted(M.items(), reverse=True)]) for fy, M in sorted(out.items(), reverse=True)]


def sums(R):
    """{"": all, "2024-25": the year, "2024-25|2024-08": the month}: [cases, rupees]."""
    s = lambda q: [len(q), round(sum(x["ours"] or 0 for x in q))]           # noqa: E731
    out = {"": s([x for _, M in R for _, q in M for x in q])}
    for fy, M in R:
        out[fy] = s([x for _, q in M for x in q])
        for m, q in M:
            out["%s|%s" % (fy, m)] = s(q)
    return out


def entries(c):
    """What was entered by hand on a case and took it off the list, the latest first."""
    return [r for r in P.lines(c, " AND stmt IS NULL AND state<>'unpaid'") if r["key"] and not (r["note"] or "").startswith(OLDER)][::-1]


def said_word(r, T):
    w = T("DTH से आया: %s, ₹ %s", "Paid by DTH: %s, ₹ %s") % (P.mn(r["month"]), P.inr(r["paid"])) if r["state"] == "paid" else T(*P.OFF[r["state"]]) if r["state"] in P.OFF else T("देखा: नहीं आया", "Checked: not paid")
    return w + (" · %s" % r["note"] if r["note"] else "")


CSS = ("<style>#unpaid details>summary{cursor:pointer;list-style:none;display:flex;gap:10px;align-items:center;min-height:46px;padding:4px 12px;border-radius:9px}#unpaid summary::-webkit-details-marker{display:none}#unpaid summary:before{content:'▸';color:#0B5F5F;width:14px}#unpaid details[open]>summary:before{content:'▾'}"
       "#unpaid summary .n{margin-left:auto;color:#4A5656;white-space:nowrap}#unpaid summary .v{min-width:96px;text-align:right;font-variant-numeric:tabular-nums;font-weight:700;white-space:nowrap}#unpaid .ty{border:1px solid #B9C7C7;border-radius:10px;margin-bottom:8px}#unpaid .ty>summary{background:#E1EEEE;font-size:17px;font-weight:700}"
       "#unpaid .tm{margin:6px 8px}#unpaid .tm>summary{background:#F3F5F5}#unpaid .tp{border-bottom:1px solid #DDE4E4;padding:10px 6px 10px 28px;display:flex;flex-direction:column;gap:6px}#unpaid .tp .t{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}#unpaid .tp .t b{font-size:16px}#unpaid .tp .t .v{margin-left:auto;font-weight:700;white-space:nowrap}"
       "#unpaid .tf{display:flex;gap:8px;flex-wrap:wrap;align-items:center}#unpaid .tf select,#unpaid .tf input{min-height:44px;font-size:15px}#unpaid .tf [name=note]{flex:1 1 160px;min-width:0}#unpaid .tp.done{background:#EDF6F0}@media(max-width:640px){#unpaid .tm{margin:6px 2px}#unpaid .tp{padding-left:10px}#unpaid .tf [name=v]{flex:1 1 100%}}</style>")


def section(c, u, T, H=None):
    can, R, st, H = P.may_enter(u), tree(c), P.said(c), P.on_paper(c) if H is None else H
    S, notes = sums(R), dict((r["key"], r["note"] or "") for r in P.lines(c, " AND state='unpaid'") if r["key"])
    last = (c.execute("SELECT MAX(month) FROM dthpay_in WHERE gone_at IS NULL").fetchone() or [None])[0] if J.has(c, "dthpay_in") else None
    num = lambda g: "<span class=n><span data-n='%s'>%d</span> %s</span><span class=v>₹ <span data-v='%s'>%s</span></span>" % (esc(g), S[g][0], T("केस", "cases"), esc(g), P.inr(S[g][1]))                                                # noqa: E731
    h = CSS + "<section id=unpaid><h2>%s: <span data-n=''>%d</span> · ₹ <span data-v=''>%s</span></h2><div class=sm>%s</div><div>" % (T("सब unpaid केस", "All unpaid cases"), S[""][0], P.inr(S[""][1]), T(
        "साल दबाएँ, फिर महीना। मरीज़ की लाइन पर ही लिखें।", "Open a year, then a month, and make your entry on the patient's own row.") if can else T("साल दबाएँ, फिर महीना।", "Open a year, then a month."))
    for fy, M in R:
        h += "<details class=ty><summary><span>%s</span>%s</summary>" % (esc(fy or T("साल पता नहीं", "Year not known")), num(fy))
        for m, q in M:
            g = "%s|%s" % (fy, m)
            h += "<details class=tm><summary><span>%s%s</span>%s</summary>" % (P.mn(m) if m else T("महीना पता नहीं", "Month not known"), " <span class=sm>· %s</span>" % T("DTH का statement अभी आना है", "DTH's statement is still to come") if last and m > last else "", num(g))
            for x in q:
                s, k = st.get(x["key"]) or {}, x["key"]
                days = " → ".join(P.dm(d) for d in (x["doa"], x["dod"]) if d) or P.mn(x["month"])
                h += "<div class=tp data-g='%s'><div class=t><b>%s</b><span class=sm>IPD %s · %s · %s</span><span class=v>₹ %s</span></div>" % (esc(g), esc(x["name"] or "—"), esc(x["ipd"] or "—"), P.SCHEMES.get(x["scheme"], "—"), days, P.inr(x["ours"]))
                if s.get("state") == "unpaid":
                    h += "<div class=sm>%s%s</div>" % (T("देखा: नहीं आया", "Checked: not paid"), esc(" · " + notes[k]) if notes.get(k) else "")
                if k in H:
                    h += "<div>%s</div>" % P.HELDW(H[k], T)
                elif can:
                    h += "<div class=tf data-key='%s' data-from='%s' data-amt='%s'></div>" % (esc(k), esc(max("2023-04", (x["dod"] or x["doa"] or m or "")[:7]) if x["fy"] >= "2023-24" else "2023-04"), esc("%g" % (x["ours"] or 0)))
                h += "</div>"
            h += "</details>"
        h += "</details>"
    h += "</div>"
    E = entries(c)
    if E:
        h += "<details><summary>%s</summary>%s</details>" % (T("हाथ से लिखे: %d", "Entered by hand: %d") % len(E), "".join("<div class=tp><div class=t><b>%s</b><span class=sm>IPD %s</span></div><div>%s <span class=sm>· %s, %s</span></div>%s</div>" % (
            esc(r["name"] or "—"), esc(r["ipd"] or "—"), esc(said_word(r, T)), esc(LS.who_name(r["who"])), P.dm(r["at"]), "<div><button class=b data-undo='%s'>%s</button></div>" % (esc(r["key"]), T("बदलें", "Change")) if can else "") for r in E))
    if can:
        t, ms = J.today()[:7], []
        while t >= "2023-04":
            ms.append(t)
            t = "%04d-%02d" % ((int(t[:4]), int(t[5:]) - 1) if t[5:] != "01" else (int(t[:4]) - 1, 12))
        ch = [("", T("क्या हुआ?", "What happened?")), ("paid", T("DTH से पैसा आया", "Paid by DTH")), ("unpaid", T("देखा: नहीं आया", "Checked: not paid"))] + [(k, T(*w)) for k, w in P.OFF.items()]
        h += "<template id=tft><select name=v aria-label='%s'>%s</select><select name=month hidden aria-label='%s'><option value=''>%s</option>%s</select><input name=paid hidden inputmode=decimal aria-label='%s' style='width:110px'><input name=note maxlength=200 placeholder='%s' aria-label='%s'><button class='b g' data-save>%s</button><span class=bad role=status></span></template>" % (
            ch[0][1], "".join("<option value='%s'>%s</option>" % q for q in ch), T("किस महीने आया", "Month paid"), T("महीना", "Month"), "".join("<option value='%s'>%s</option>" % (q, P.mn(q)) for q in ms), T("DTH ने दिया ₹", "DTH paid ₹"), T("नोट", "Note"), T("नोट", "Note"), T("सेव", "Save"))
        h += "<script>var TC=%s;</script>" % json.dumps(T("बदलें", "Change")) + JS
    return h + "</section>"


JS = r"""<script>(function(){var U=document.getElementById('unpaid'),q=function(f,n){return f.querySelector('[name='+n+']')};
function fill(f){if(f.firstChild)return;f.appendChild(document.getElementById('tft').content.cloneNode(true));q(f,'paid').value=f.getAttribute('data-amt');var s=q(f,'month'),a=f.getAttribute('data-from');[].slice.call(s.options).forEach(function(o){if(o.value&&o.value<a)s.removeChild(o)})}
U.addEventListener('toggle',function(e){var d=e.target;if(d.open&&d.className==='tm')[].forEach.call(d.querySelectorAll('.tf'),fill)},true);
U.addEventListener('change',function(e){if(e.target.name!=='v')return;var f=e.target.closest('.tf'),p=e.target.value==='paid';q(f,'month').hidden=!p;q(f,'paid').hidden=!p});
U.addEventListener('keydown',function(e){var f=e.target.closest('.tf');if(e.key==='Enter'&&f&&e.target.tagName==='INPUT'){e.preventDefault();f.querySelector('[data-save]').click()}});
function num(S){var T0=U.querySelector("h2 [data-n]"),o=+T0.textContent,ov=+U.querySelector("h2 [data-v]").textContent.replace(/,/g,'');[].forEach.call(U.querySelectorAll('[data-n],[data-v]'),function(x){var n=x.hasAttribute('data-n'),s=S[x.getAttribute(n?'data-n':'data-v')]||[0,0];x.textContent=n?s[0]:s[1].toLocaleString('en-IN')});
var a=document.getElementById('tln'),b=document.getElementById('tlv');if(a){a.textContent=+a.textContent+S[''][0]-o;b.textContent=(+b.textContent.replace(/,/g,'')+S[''][1]-ov).toLocaleString('en-IN')}}
function go(b,btn,bad,ok){btn.disabled=true;bad.textContent=SV;fetch('%s/tree/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){btn.disabled=false;bad.textContent='';if(!j.ok){bad.textContent=j.error||NO;return}num(j.sums);ok(j)}).catch(function(){btn.disabled=false;bad.textContent=NC})}
U.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;if(b.hasAttribute('data-undo')){var w=document.createElement('span');w.className='bad';b.parentNode.appendChild(w);go({key:b.getAttribute('data-undo'),v:''},b,w,function(){location.reload()});return}
var f=b.closest('.tf');if(!f)return;var row=f.closest('.tp'),k=f.getAttribute('data-key');if(b.hasAttribute('data-save')){var bad=f.querySelector('.bad');go({key:k,v:q(f,'v').value||'?',month:q(f,'month').value,paid:q(f,'paid').value,note:q(f,'note').value},b,bad,function(j){[].forEach.call(f.children,function(x){x.style.display='none'});var s=document.createElement('span');s.className='ok';s.textContent='✓ '+j.word;var z=document.createElement('button');z.className='b';z.textContent=TC;z.setAttribute('data-again','');f.appendChild(s);f.appendChild(z);if(j.off)row.classList.add('done')})}
else if(b.hasAttribute('data-again')){var w2=document.createElement('span');w2.className='bad';f.appendChild(w2);go({key:k,v:''},b,w2,function(){while(f.lastChild&&!f.lastChild.name&&!(f.lastChild.getAttribute&&f.lastChild.getAttribute('role')==='status'))f.removeChild(f.lastChild);[].forEach.call(f.children,function(x){x.style.display=''});row.classList.remove('done')})}})})();</script>""".replace("%s", P.BASE)


def act(c, u, j):
    k, v = str(j.get("key") or ""), str(j.get("v") or "")
    if v == "?":
        raise No("क्या हुआ, वो चुनें।", "Please choose what happened.")
    if v and k in A.waiting(c):
        raise No("ये केस statement की एक लाइन पर जवाब का इंतज़ार कर रहा है। ऊपर जवाब दें।", "This case waits for an answer on its statement's line. Please answer it above.")
    P.act(c, u, {"a": "mark", "key": k, "v": v, "month": j.get("month"), "paid": j.get("paid"), "note": j.get("note")})
    en = P.eng(u)
    r = next(iter(P.lines(c, " AND key=?", (k,))[::-1]), None)
    return {"ok": True, "sums": sums(tree(c)), "word": said_word(r, (lambda h, e: e) if en else (lambda h, e: h)) if r else "", "off": bool(r) and r["state"] != "unpaid"}


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    en = P.eng(u) if u else True
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not P.may_enter(u):
        return jsonify(ok=False, error="You can see this, not change it." if en else "ये आपके लिए नहीं है।"), 403
    c = J.con()
    try:
        P.ensure(c)
        A.ensure(c)
        c.commit()
        c.execute("BEGIN IMMEDIATE")
        r = act(c, u, j)
        c.commit()
        return jsonify(r)
    except No as ex:
        c.rollback()
        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    finally:
        c.close()


def attach(bp):
    """Called by lab_dthsum.py."""
    bp.add_url_rule(P.BASE + "/tree/do", "s1777_do", do, methods=["POST"])
