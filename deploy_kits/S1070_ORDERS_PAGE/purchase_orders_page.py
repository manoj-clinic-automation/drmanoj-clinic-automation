# -*- coding: utf-8 -*-
"""purchase_orders_page.py -- kit S1070_ORDERS_PAGE (02-Dec-2026, Sanjeevni session 599) · K6 of S594_PURCHASE_PAGES_FINAL_PLAN (D1214).

His Purchase orders page (/finance/porders/flow), dressed on its way out (order_flow's bar hook; READ ONLY -- nothing is read or written
beyond the page itself). The page's own words, buttons and scripts are untouched; only their order and folding change:
  1. the orders' status line goes FIRST, right under the purchase bar ("Not complete: N orders · ..." with its chips), then one folded
     section per state, each with its own one-line summary (Late · On the way · Arrived, not in Marg · still missing · out of stock /
     substitutes); "Delivered and complete" stays folded below them;
  2. then today's order as it was (Reception's screen link, the Today's order sheet button, the system order -- which folds itself once
     final -- and the day's steps);
  3. then three folded sections: Held items (out of stock) -- moved out of "how it came together" in the browser after each draw, with
     its Release buttons; Returns to dealers (its summary = its own open counts); How the system's list matched Darpan's order.
The old "<- BACK" link goes (the purchase bar's Back replaces it). Fail-soft: the page as it was on any fault, or when any of the
blocks is not found exactly once.
"""
import re
import sys

KIT = "S1070_ORDERS_PAGE"
MARK = 'id="s1070"'
TOP = '<div style="max-width:1080px;margin:0 auto;padding:8px 12px">'
BACK = '<a href="/portal" style="font-weight:600;text-decoration:none">← BACK</a>'
K_TODAY, K_HOW, K_RET, K_STEPS, K_OF = '<div id="today"', '<div id="s1033"', '<div id="s1014"', '<div id="d1053steps"', '<div class="of">'
TAG = re.compile(r'<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<div\b|</div>', re.S | re.I)
STYLE_RE = re.compile(r'<style>(.*?)</style>', re.S)
CSS = ("<style>#s1070{display:block}.s1070f{margin:10px 0;background:#fff;border:1px solid #d9dee6;border-radius:10px}"
       ".s1070f>summary{cursor:pointer;padding:9px 12px;font-size:15px;font-weight:600;color:#16202a;list-style:none}"
       ".s1070f>summary::-webkit-details-marker{display:none}.s1070f>summary:before{content:'\\25B8';color:#6b7785;margin-right:8px}"
       ".s1070f[open]>summary:before{content:'\\25BE'}.s1070f>summary .n{font-weight:400;color:#5B6168;font-size:13.5px;margin-left:6px}"
       ".s1070f>.b{padding:0 12px 10px}</style>")
JS = ("<script>(function(){try{"
      "var root=document.getElementById('s1033'),hf=document.getElementById('s1070held'),hb=document.getElementById('s1070heldb'),"
      "hn=document.getElementById('s1070heldn');"
      "function held(){if(!root||!hf)return;var d=null,k=root.children;for(var i=0;i<k.length;i++){"
      "if(k[i].tagName==='DIV'&&/^\\s*Held items/.test(k[i].textContent||'')){d=k[i];break;}}"
      "if(!d){if(root.children.length){hb.innerHTML='';hf.hidden=true;}return;}"
      "var t=d.nextElementSibling;ob.disconnect();hb.innerHTML='';hb.appendChild(d);"
      "if(t&&t.tagName==='TABLE'){hb.appendChild(t);var n=t.querySelectorAll('tr').length-1;hn.textContent=n>0?String(n):'';}"
      "hf.hidden=false;ob.takeRecords();ob.observe(root,{childList:true});}"
      "var ob=new MutationObserver(held);if(root){ob.observe(root,{childList:true});held();}"
      "var rr=document.getElementById('s1014'),rs=document.getElementById('s1070retn');"
      "function ret(){if(!rr||!rs)return;var c=rr.querySelectorAll('.chips .chip'),o=[];for(var i=0;i<c.length;i++){"
      "var s=(c[i].textContent||'').replace(/\\s+/g,' ').replace(/^\\s*\\d+\\s*·\\s*/,'').trim();"
      "if(s&&!/[\\s\u20b9]0$/.test(s))o.push(s);}rs.textContent=o.length?o.join(' · '):(c.length?'nothing open':'');}"
      "if(rr){new MutationObserver(ret).observe(rr,{childList:true,subtree:true});ret();}"
      "}catch(e){}})();</script>")


def log(where, e):
    print("S1070 orders page %s: %r" % (where, e), file=sys.stderr)


def end_of(html, s):
    """The end of the <div> that starts at s (scripts, styles and comments skipped); -1 when it does not close."""
    d = 0
    for m in TAG.finditer(html, s):
        t = m.group(0)[:4].lower()
        if t == "<div":
            d += 1
        elif t == "</di":
            d -= 1
            if d == 0:
                return m.end()
    return -1


def once(html, key):
    return html.find(key) if html.count(key) == 1 else -1


def fold(fid, title, body, extra=""):
    return ('<details class="s1070f" id="%s"%s><summary>%s</summary><div class="b">%s</div></details>' % (fid, extra, title, body))


def dress(html):
    """The page dressed; the page as it was on any fault or when it is already dressed."""
    try:
        if MARK in html:
            return html
        at = {k: once(html, k) for k in (TOP, K_TODAY, K_HOW, K_RET, K_STEPS, K_OF)}
        if min(at.values()) < 0:
            return html
        top, today, how, ret, steps, of = (at[k] for k in (TOP, K_TODAY, K_HOW, K_RET, K_STEPS, K_OF))
        top_e, how_e, ret_e, steps_e, of_e = end_of(html, top), end_of(html, how), end_of(html, ret), end_of(html, steps), end_of(html, of)
        # the page's own order, as order_flow / S1005 / S1014 / porders_s454 lay it: bar · top links · today+s1005 · s1033 · s1014 · steps · .of
        if not (top < top_e == today < how < how_e <= ret < ret_e <= steps < steps_e == of < of_e) or -1 in (top_e, how_e, ret_e, steps_e, of_e):
            return html
        top_blk = html[top:top_e].replace(BACK, "", 1)
        today_blk = html[today:how]                               # #today + the system order (div, its style, its script)
        how_div, how_rest = html[how:how_e], html[how_e:ret]      # s1033: the div, then its style + script (they must follow the div)
        ret_div, ret_rest = html[ret:ret_e], html[ret_e:steps]
        steps_blk = html[steps:steps_e]
        of_blk = html[of:of_e].replace('<details class="grp" open>', '<details class="grp">')
        sm = STYLE_RE.search(how_rest)
        held_css = ("<style>%s</style>" % sm.group(1).replace("#s1033", "#s1070heldb")) if sm else ""
        held = ('<details class="s1070f" id="s1070held" hidden><summary>Held items (out of stock) — yours only '
                '<span class="n" id="s1070heldn"></span></summary><div class="b" id="s1070heldb"></div></details>')
        out = (html[:top] + '<div %s>' % MARK + of_blk + top_blk + today_blk + steps_blk + held
               + fold("s1070ret", 'Returns to dealers <span class="n" id="s1070retn"></span>', ret_div) + ret_rest
               + fold("s1070how", "How the system's list matched Darpan's order", how_div) + how_rest
               + '</div>' + html[of_e:])
        i = out.rfind("</body>")
        add = CSS + held_css + JS
        return (out[:i] + add + out[i:]) if i >= 0 else out + add
    except Exception as e:                                        # noqa: BLE001
        log("dress", e)
        return html
