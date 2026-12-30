#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_owner.py -- S1458_LAB_OWNER_AND_ENQUIRY (NK Pathology, session 734, 18-Dec-2026; his 12:12: "2 and 3, now possible?"). HIS OWN FIVE MODULES, on one page.

  /finance/lab/me   the owner's NK home (English, him only): what is critical, then the five modules of the final list (S731) with today's figures -- samples and reports,
                    cash and balances, bill changes in Labmate, prices and booking (with costs and expenses, which only he and Dr Bhawna see), DTH entries and discharge --
                    then the staff's tools and what each of the staff sees.
The pages behind it are the ones Dr Bhawna uses (lab_bhawna_pages, lab_bhawna_more), never a second copy, and the figures are her home's own (/finance/lab/b/api/home): one sum.
For him their back arrow comes here instead of to her home, and the line with the switch of her pages stands on her home alone. Nothing is written. His portal has the tile 'NK Pathology'.
Mounted after lab_tools; no other file of NK's is changed. Labmate is never written.

S1530_LAB_STAFF_COUNTS (session 750, 21-Dec-2026; his 14:19 "Sandeep and Surinder keep daily counts for the initial period"): a
card on this page, read only -- for each login in the finance setting lab.watch.logins (sandeep,surendra; '-' hides the card),
day by day for the last 7 days, the morning-list taps (lab_answer, via 'staff') and the discharges stamped (lab_discharge, not
cancelled) under that login. A fault in it says so on the card; the rest of the page is as before."""
import datetime as dt
import os
import re
import sys

from flask import Response, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_bhawna_pages as BP                                              # noqa: E402
import lab_journey as J                                                    # noqa: E402 -- S1530
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1458_LAB_OWNER_AND_ENQUIRY"
ME, HERS = "/finance/lab/me", "/finance/mine"
L = "/finance/lab/"
TOOLS = (("Who has what", LT.BASE, ""), ("Home collection", LT.HOME, ""), ("To confirm", LT.ASK, "hc"), ("WhatsApp messages", LT.BASE + "/sent", ""))
SEES = (("Reception", L + "r"), ("Reports at reception", L + "r/reports"), ("Estimate", L + "r/estimate"), ("The lab", L + "pending"), ("Morning list", L + "subah"), ("Collectors", L + "c"), ("DTH", L + "dth"), ("Dr Bhawna", HERS))
CSS = ("main{max-width:980px}.hd{max-width:980px}.two{display:grid;grid-template-columns:minmax(0,1fr);gap:10px}.two>div{display:flex;flex-direction:column;gap:10px;min-width:0}@media(min-width:820px){.two{grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}}"
       ".gr{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.gr .bt{text-align:center;padding:6px 8px;line-height:1.25}.hd a{font-size:14px;font-weight:700;color:#0B5F5F;min-height:44px;display:flex;align-items:center}.hd{align-items:center!important}")
GO = "<svg aria-hidden=true width=18 height=18 viewBox='0 0 24 24' fill=none stroke=currentColor stroke-width=2.4 stroke-linecap=round stroke-linejoin=round style='flex:none'><path d='M9 5l7 7-7 7'/></svg>"
BODY = r"""<div class=hd><a href="/portal">&lsaquo; Portal</a><h1>NK Pathology</h1><span id=clock></span></div><main>
<div id=crit hidden style="display:flex;flex-direction:column;gap:10px"></div><div id=off class=sm role=status>Reading the lab’s figures…</div>
<div class=two><div>
<div class=cd><a class=mt href="/finance/lab/b"><span>Samples and reports</span>__C__</a><div class=ns><div><b id=n1>–</b><span>today</span></div><div><b id=n2 style="color:#1B5E38">–</b><span>printed</span></div><div><b id=n3 style="color:#6B4200">–</b><span>still to print</span></div></div>
<a class=go id=g1 hidden href="/finance/lab/b/pending" style="background:#FFEBC0;color:#6B4200"><span></span>__C__</a><a class=go id=g2 hidden href="/finance/lab/b/reception" style="background:#E5D9F5;color:#4A2E7A"><span></span>__C__</a><a class=go id=g3 hidden href="/finance/lab/b/you" style="background:#DCE5E1"><span></span>__C__</a></div>
<div class=cd><a class=mt href="/finance/lab/b/money"><span>Cash, UPI and balances</span>__C__</a><div class=ns><div><b id=m1>–</b><span>cash today</span></div><div><b id=m2>–</b><span>UPI today</span></div><div><b id=m3 style="color:#9E2318">–</b><span>due from today</span></div></div>
<div class=gr><a class=bt href="/finance/lab/statement">Day statement</a><a class=bt id=m4 href="/finance/lab/b/balances">All dues</a></div><div class=gr><a class=bt href="/finance/lab/month/dashboard">Finance dashboard</a><a class=bt href="/finance/lab/month">Monthly accounts</a></div></div>
<div class=cd><a class=mt href="/finance/lab/b/changes"><span>Labmate monitor</span><i class=chip id=l0 hidden></i>__C__</a><div class=sm id=l1></div><div class=gr><a class=bt href="/finance/lab/b/check">Day check</a><a class=bt href="/finance/lab/activity">Every line of the log</a></div></div>
</div><div>
<div class=cd><a class=mt href="/finance/lab/b/prices"><span>Prices and booking</span>__C__</a><div class=gr><a class=bt href="/finance/lab/tests">Tests and packages</a><a class=bt href="/finance/lab/tests/costs">What packages cost</a><a class=bt href="/finance/lab/tests/expenses">Monthly expenses</a><a class=bt href="/finance/lab/tools/rates">Rate list, A4</a></div></div>
<div class=cd><a class=mt href="/finance/lab/b/dth"><span>DTH entries and discharge</span>__C__</a><div class=sm id=d1></div><div class=gr><a class=bt href="/finance/lab/b/discharge">Discharge register</a><a class=bt href="/finance/lab/b/saran">Saran Hospital</a></div></div>
__WATCH__<div class=cd><div class=mt style="color:#101C19"><span>Staff tools</span></div><div class=gr>__TOOLS__</div></div>
<details><summary><span>See it as the staff do</span>__C__</summary><div class=in><div class=gr>__SEES__</div></div></details>
</div></div><div class=sm id=sug></div></main>"""
JS = r"""(function(){function $(i){return document.getElementById(i)}function rs(v){return '₹'+Math.round(v||0).toLocaleString('en-IN')}function say(n,a,b){return n+' '+(n===1?a:b)}
var MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];function tick(){var d=new Date(),h=d.getHours();$('clock').textContent=d.getDate()+' '+MN[d.getMonth()]+', '+(h%12||12)+':'+('0'+d.getMinutes()).slice(-2)+(h>=12?' pm':' am')}
function go(id,n,t){var a=$(id);a.hidden=!n;a.firstElementChild.textContent=t}
function lab(){fetch('__API__',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(j){
 if(!j||!j.ok){$('off').hidden=false;$('off').textContent='The lab’s figures could not be read just now. Trying again every minute.';return}
 $('off').hidden=true;$('n1').textContent=j.samples;$('n2').textContent=j.printed;$('n3').textContent=j.to_print;go('g1',j.pending,j.pending+' pending from earlier days');go('g2',j.reception,say(j.reception,'older report','older reports')+' at reception');
 var y=[];if(j.disc&&!j.disc_due)y.push(say(j.disc,'discount','discounts')+' to authorise');if(j.fix)y.push(say(j.fix,'payment','payments')+' to correct');if(j.write)y.push(say(j.write,'report','reports')+' for Dr Bhawna to write');if(j.off)y.push(say(j.off,'off-time result','off-time results')+' to check');if(j.other)y.push(say(j.other,'other alert','other alerts'));go('g3',y.length,y.join(', '));
 var c=$('crit');c.textContent='';c.hidden=!j.crit.length;c.style.display=j.crit.length?'flex':'none';j.crit.forEach(function(x){var a=document.createElement('a'),s=document.createElement('span'),o=document.createElement('span');a.className='cr';a.href='/finance/lab/b/you';s.textContent='Critical: '+x;o.textContent='Open';a.appendChild(s);a.appendChild(o);c.appendChild(a)});
 $('m1').textContent=rs(j.cash);$('m2').textContent=rs(j.upi);$('m3').textContent=rs(j.due_today);$('m4').textContent='All dues '+rs(j.due_all)+(j.disc&&j.disc_due?'\n'+say(j.disc,'discount','discounts')+' pending':'');$('m4').style.cssText='text-align:center;white-space:pre-line';
 var n=j.changes;$('l0').hidden=!n;$('l0').textContent=n||'';$('l1').textContent=n==null?'Could not be read just now':n?say(n,'change','changes')+' not yet looked at':'Nothing new to look at';
 var d=j.dth;$('d1').textContent=!d?'Could not be read just now':d.fill+d.discharge?say(d.fill,'entry','entries')+' incomplete, '+say(d.discharge,'discharge','discharges')+' to mark':'All entries are complete';
 $('hc').textContent='To confirm'+(j.homes?' · '+j.homes:'');var s=j.sugar,f=function(x){return (x.lab||0)+(x.dth||0)+' (lab '+(x.lab||0)+', DTH '+(x.dth||0)+')'};$('sug').textContent=s?'Sugar tests: today '+f(s.today)+', yesterday '+f(s.yesterday):'';
}).catch(function(){$('off').hidden=false;$('off').textContent='No connection. Trying again every minute.'})}
tick();lab();setInterval(function(){if(!document.hidden){tick();lab()}},60000);document.addEventListener('visibilitychange',function(){if(!document.hidden){tick();lab()}})})();"""


WATCH_DAYS = 7                                                             # S1530


def watch_logins():
    v = LS.setting("lab.watch.logins", None)
    return [w for w in (x.strip().lower() for x in ("sandeep,surendra" if v is None else v).split(",")) if w and w != "-"]


def watch_counts(c, logins, days=WATCH_DAYS):
    """{(login, day): [morning-list taps, discharges]} for the last `days` days, today first in `ds`."""
    t = dt.date.fromisoformat(J.today())
    ds = [(t - dt.timedelta(days=i)).isoformat() for i in range(days)]
    out = dict(((w, d), [0, 0]) for w in logins for d in ds)
    if not logins:
        return ds, out
    q = ",".join("?" * len(logins))
    for who, d, n in c.execute("SELECT LOWER(who), substr(at, 1, 10), COUNT(*) FROM lab_answer WHERE via='staff' AND LOWER(who) IN (%s)"
                               " AND at>=? GROUP BY 1, 2" % q, logins + [ds[-1]]):
        if (who, d) in out:
            out[(who, d)][0] = n
    if J.has(c, "lab_discharge"):
        for who, d, n in c.execute("SELECT LOWER(who), substr(at, 1, 10), COUNT(*) FROM lab_discharge WHERE cancelled_at IS NULL AND"
                                   " LOWER(who) IN (%s) AND at>=? GROUP BY 1, 2" % q, logins + [ds[-1]]):
            if (who, d) in out:
                out[(who, d)][1] = n
    return ds, out


def watch_card():
    """S1530: the card, or '' when the setting is '-'. Never breaks the page."""
    ws = watch_logins()
    if not ws:
        return ""
    names = " and ".join(LK.esc(w.capitalize()) for w in ws)
    top = "<div class=cd id=watch><div class=mt style=\"color:#101C19\"><span>%s · morning list and discharge</span></div>" % names
    try:
        c = J.con()
        try:
            ds, out = watch_counts(c, ws)
        finally:
            c.close()
    except Exception:                                                      # noqa: BLE001
        return top + "<div class=sm>Could not be read just now.</div></div>"
    cell = lambda a: "%d · %d" % (a[0], a[1]) if (a[0] or a[1]) else "–"     # noqa: E731
    td = "<td style=\"padding:4px 6px;text-align:%s;border-top:1px solid #E3E8E6\">%s</td>"
    rows = ["<tr>" + td % ("left", "Today" if i == 0 else "%s %s" % (int(d[8:]), dt.date.fromisoformat(d).strftime("%b"))) +
            "".join(td % ("right", cell(out[(w, d)])) for w in ws) + "</tr>" for i, d in enumerate(ds)]
    tot = [[sum(out[(w, d)][k] for d in ds) for k in (0, 1)] for w in ws]
    rows.append("<tr style=\"font-weight:700\">" + td % ("left", "%d days" % len(ds)) + "".join(td % ("right", cell(x)) for x in tot) + "</tr>")
    head = "<tr>" + "<th style=\"padding:4px 6px;text-align:left\">Day</th>" + "".join(
        "<th style=\"padding:4px 6px;text-align:right\">%s</th>" % LK.esc(w.capitalize()) for w in ws) + "</tr>"
    return (top + "<table style=\"width:100%;border-collapse:collapse;font-size:14px\">" + head + "".join(rows) + "</table>"
            "<div class=sm>Each day: morning-list taps · discharges stamped, under that login.</div></div>")


def style():
    """The look of Dr Bhawna's home, from her own page, so that the two never part."""
    m = re.search(r"<style>(.*?)</style>", BP.HOME, re.S)
    return m.group(1) if m else ""


def me():
    u = LS.user()
    if not LS.is_owner(u):
        return LT.closed("NK Pathology")
    bt = lambda xs: "".join("<a class=bt%s href=\"%s\">%s</a>" % (" id=" + x[2] if len(x) > 2 and x[2] else "", x[1], LK.esc(x[0])) for x in xs)      # noqa: E731
    more = [({"enquiry": "Enquiry page", "send": "Send a message", "labmate": "For Labmate"}[k], url, "") for k, _n, url, _t in LT.TOOLS if k in ("enquiry", "send", "labmate")]
    h = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1,viewport-fit=cover\"><title>NK Pathology</title><style>%s%s</style></head><body>" % (style(), CSS) +
         BODY.replace("__WATCH__", watch_card()).replace("__TOOLS__", bt(TOOLS + tuple(more))).replace("__SEES__", bt(SEES)).replace("__C__", GO) + "<script>" + JS.replace("__API__", BP.API_HOME) + "</script></body></html>")
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


_head, _owner_line = BP.head, BP.owner_line


def head(title, right="", back=None):
    return _head(title, right, back or (ME if LS.is_owner(LS.user()) else None))


def owner_line(u):
    try:
        return _owner_line(u) if request.path == HERS else ""
    except RuntimeError:
        return ""


def attach(bp, fin_db_getter=None):
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if BP.head is _head:
        BP.head, BP.owner_line = head, owner_line
    bp.add_url_rule(ME, "s1458_me", me)
    return bp
