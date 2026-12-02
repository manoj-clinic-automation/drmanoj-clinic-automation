# -*- coding: utf-8 -*-
"""stock_list_page.py -- kit S1073_STOCK_LIST (02-Dec-2026, Sanjeevni session 599) · K7 of S594_PURCHASE_PAGES_FINAL_PLAN (D1214).

His Stock check (/finance/stockcheck/), dressed on its way out (order_flow's bar hook; READ ONLY -- the dress reads and writes nothing):
  1. a STOCK LIST first, under the page's title: every item of the one stock of record (the page's own /finance/stockcheck/api/rows,
     already read by the page -- no new door, no new read) with its stock now, Marg's figure, its last count and its state; a search box;
     four filters (All · Need a look · Waiting for Marg · At zero);
  2. the page's bands and sections shown in FOUR FOLDED GROUPS, each with its counts on its line:
       Yours to do              -- the desk's summary, your list (once), today's counts, Darpan's counts
       Waiting on Amir / others -- your write-offs with Amir, other corrections on their way, deliveries waiting for Marg
       Need a look              -- need a look, Marg behind a bill, no shelf figure yet, count only
       For reference            -- clinic consumables, the items that agree, the reports behind the page, Marg's vouchers judged
     NOTHING is moved in the page: its script redraws #desk and #body wholesale and keys its own guards on them, so the groups are laid
     by CSS (the two boxes 'display: contents', an order per section, a fold class per group on the page's wrapper). A chip or link
     that points into a folded group opens it first.
The old "← Sanjeevni Hub" link goes (the purchase bar has the Hub and Back). Fail-soft: the page as it was on any fault, or when any of
its markers is not found exactly once.
"""
import sys

KIT = "S1073_STOCK_LIST"
MARK = 'id="s1073list"'
WRAP = '<div class="wrap">'
BACK = '<a class="back" href="/finance/approvals">← Sanjeevni Hub</a>'
NEED = ('<div id="desk">', '<div id="body"></div>', '<div class="chips" id="chips"></div>', 'id="vwrap"', 'id="intro"', WRAP)
G1, G2, G3, G4 = "Yours to do", "Waiting on Amir / others", "Need a look", "For reference"
LIST = ('<div class="card" id="s1073list"><h2>Stock list <span class="tag" id="s1073n"></span></h2>'
        '<div class="s1073bar"><input id="s1073q" type="search" placeholder="Search a medicine" autocomplete="off">'
        '<button type="button" class="s1073f on" data-f="all">All</button><button type="button" class="s1073f" data-f="look">Need a look</button>'
        '<button type="button" class="s1073f" data-f="marg">Waiting for Marg</button><button type="button" class="s1073f" data-f="zero">At zero</button></div>'
        '<div class="s1073tw"><table class="s1073t"><thead><tr><th>Medicine</th><th>Stock now</th><th>Marg</th><th>Last count</th><th></th></tr></thead>'
        '<tbody id="s1073tb"><tr><td colspan="5" class="small">Loading the stock of record…</td></tr></tbody></table></div>'
        '<div class="small" id="s1073foot"></div></div>')
HEADS = "".join('<button type="button" class="s1073h" id="s1073h%d" data-g="%d"><b>%s</b> <span class="n" id="s1073n%d"></span></button>'
                % (i, i, t, i) for i, t in ((1, G1), (2, G2), (3, G3), (4, G4)))
G2_IDS = ("band1", "band3", "arrived")
G3_IDS = ("look", "behind", "noshelf", "countonly")
BODY_NOT4 = ":not(#counts)" + "".join(":not(#%s)" % x for x in ("arrived",) + G3_IDS)
CSS = ("<style>"
       ".wrap.s1073{display:flex;flex-direction:column}.wrap.s1073>*{order:0}#desk,#body{display:contents}"
       "#s1073list{order:10}#chips{order:12}"
       "#s1073h1{order:20}#desk>*{order:21}#counts{order:22}"
       "#s1073h2{order:30}#band1{order:31}#band3{order:32}#arrived{order:33}"
       "#s1073h3{order:40}#look{order:41}#behind{order:42}#noshelf{order:43}#countonly{order:44}"
       "#s1073h4{order:50}#body>*{order:51}#vwrap{order:52}"
       ".wrap.s1073:not(.s1073o1) #desk>*:not(#band1):not(#band3),.wrap.s1073:not(.s1073o1) #counts{display:none}"
       + ",".join(".wrap.s1073:not(.s1073o2) #%s" % x for x in G2_IDS) + "{display:none}"
       + ",".join(".wrap.s1073:not(.s1073o3) #%s" % x for x in G3_IDS) + "{display:none}"
       ".wrap.s1073:not(.s1073o4) #body>*" + BODY_NOT4 + ",.wrap.s1073:not(.s1073o4) #vwrap{display:none}"
       ".s1073h{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;width:100%;text-align:left;margin:10px 0 0;padding:10px 14px;"
       "background:#fff;border:1px solid #d9dee6;border-left:4px solid #1d4f91;border-radius:10px;font:inherit;font-size:16px;cursor:pointer;color:#16202a}"
       ".s1073h:before{content:'\\25B8';color:#1d4f91;font-size:13px}.s1073h.on:before{content:'\\25BE'}"
       ".s1073h .n{font-size:13.5px;color:#5f6672;font-weight:400}"
       "#s1073list h2{margin:0 0 6px}.s1073bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0 8px}"
       "#s1073q{font:inherit;font-size:14px;padding:7px 10px;border:1px solid #c9ced6;border-radius:8px;min-width:16em;flex:1 1 16em;max-width:26em}"
       ".s1073f{font:inherit;font-size:13px;padding:6px 11px;border:1px solid #c9ced6;border-radius:16px;background:#fff;cursor:pointer;color:#1d4f91}"
       ".s1073f.on{background:#1d4f91;border-color:#1d4f91;color:#fff;font-weight:600}"
       ".s1073tw{max-height:460px;overflow:auto;border:1px solid #e3e6ea;border-radius:8px}"
       ".s1073t{border-collapse:collapse;width:100%;font-size:13.5px}.s1073t th{position:sticky;top:0;background:#f3f5f8;text-align:left;"
       "font-size:12px;color:#5f6672;padding:6px 8px;border-bottom:1px solid #d9dee6}.s1073t td{padding:5px 8px;border-bottom:1px solid #eef0f2}"
       ".s1073t td.q{font-variant-numeric:tabular-nums;white-space:nowrap}.s1073t .st{font-size:12px;border-radius:6px;padding:1px 7px;"
       "white-space:nowrap}.s1073t .st.look{background:#fdecea;color:#7a1610}.s1073t .st.marg{background:#e8f0fc;color:#123366}"
       ".s1073t .st.zero{background:#eef0f2;color:#5f6672}.s1073t .st.ref{background:#f3f5f8;color:#5f6672}"
       "</style>")
JS = r"""<script>(function(){try{
var W=document.querySelector('.wrap.s1073');if(!W)return;
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
var G2=['band1','band3','arrived'],G3=['look','behind','noshelf','countonly'];
function grp(el){for(var e=el;e&&e!==W;e=e.parentNode){var p=e.parentNode,id=e.id||'';
  if(/^s1073h\d$/.test(id))return 0;if(id==='vwrap')return 4;
  if(p&&(p.id==='desk'||p.id==='body')){if(G2.indexOf(id)>=0)return 2;if(G3.indexOf(id)>=0)return 3;if(id==='counts'||p.id==='desk')return 1;return 4;}}
  return 0;}
function setg(g,on){W.classList.toggle('s1073o'+g,on);var h=$('s1073h'+g);if(h)h.classList.toggle('on',on);}
[1,2,3,4].forEach(function(g){var h=$('s1073h'+g);if(h)h.addEventListener('click',function(){setg(g,!W.classList.contains('s1073o'+g));});});
document.addEventListener('click',function(ev){var a=ev.target&&ev.target.closest?ev.target.closest('a[href^="#"]'):null;if(!a)return;
  var t=$(decodeURIComponent(a.getAttribute('href').slice(1)));if(t){var g=grp(t);if(g)setg(g,true);}},true);
function n(x){x=Number(x);return isFinite(x)?x:0;}
function heads(){var D=window.D,K=window.DK,T=(D&&D.totals)||{},V=(K&&K.v10_totals)||{},P=[];
  function put(g,parts){var s=parts.filter(function(p){return p[0]!=null&&p[0]!=='';}).map(function(p){return p[0]+' '+p[1];}).join(' · ');var e=$('s1073n'+g);if(e)e.textContent=s;}
  put(1,[[V.today,'counted today'],[V.earlier,'earlier counts still open'],[V.recount,'old counts to check'],[T.counts,"Darpan's counts, 30 days"]]);
  put(2,[[V.band1,'write-offs with Amir'],[V.way3,'other corrections on their way'],[T.arrived,'deliveries waiting for Marg']]);
  put(3,[[T.look,'need a look'],[T.behind,'Marg behind a bill'],[T.noshelf,'no shelf figure yet'],[T.count_only||null,'count only']]);
  put(4,[[T.agree,'agree'],[T.consumable,'clinic consumables']]);}
var F='all',Q='',SEEN=null;
function isLook(r){return ((r.state==='look'||r.state==='waiting')&&r.gap!==null&&r.gap!==0)||r.state==='marg_behind';}
function isZero(r){return n(r.core!=null?r.core:r.marg)<=0;}
function state(r){if(r.state==='marg_behind')return ['look','Marg behind a bill'];if(isLook(r))return ['look','need a look'];
  if(r.arrived)return ['marg','waiting for Marg'+(r.arrived_t?' · '+r.arrived_t:'')];
  if(r.state==='no_shelf')return ['ref','no shelf figure yet'];if(r.state==='consumable')return ['ref','clinic use'];
  if(isZero(r))return ['zero','at zero'];return ['',''];}
function fits(r){if(F==='look'&&!isLook(r))return false;if(F==='marg'&&!r.arrived)return false;if(F==='zero'&&!isZero(r))return false;
  if(Q&&String(r.item||'').toUpperCase().indexOf(Q)<0)return false;return true;}
function day(r){var d=String(r.base_day||'');if(!/^\d{4}-\d\d-\d\d/.test(d))return '—';d=d.slice(8,10)+'-'+d.slice(5,7)+'-'+d.slice(2,4);
  var k=String(r.base_kind||'');return d+(k==='darpan'?' · Darpan':k?' · '+k.replace(/_/g,' '):'');}
function list(){var D=window.D,tb=$('s1073tb');if(!tb||!D||!D.rows)return;var all=D.rows.slice().sort(function(a,b){return String(a.item).localeCompare(String(b.item));});
  var v=all.filter(fits),h=v.map(function(r){var s=state(r);return '<tr><td>'+esc(r.item)+'</td><td class="q"><b>'+esc(r.core!=null?(r.core_t!=null&&r.core_t!==''?r.core_t:r.core):'—')+'</b></td><td class="q">'
    +esc(r.marg_t!=null&&r.marg_t!==''?r.marg_t:(r.marg!=null?r.marg:'—'))+'</td><td class="q">'+esc(day(r))+'</td><td>'+(s[1]?'<span class="st '+s[0]+'">'+esc(s[1])+'</span>':'')+'</td></tr>';}).join('');
  tb.innerHTML=h||'<tr><td colspan="5" class="small">No item fits.</td></tr>';
  $('s1073n').textContent=all.length+' items';$('s1073foot').textContent='Showing '+v.length+' of '+all.length+' · the one stock of record'+(D.record&&D.record.built_at?' (built '+String(D.record.built_at).replace('T',' ').slice(0,16)+' IST)':'')+' · strips:pieces';}
var q=$('s1073q');if(q)q.addEventListener('input',function(){Q=q.value.trim().toUpperCase();list();});
[].forEach.call(document.querySelectorAll('.s1073f'),function(b){b.addEventListener('click',function(){F=b.getAttribute('data-f');
  [].forEach.call(document.querySelectorAll('.s1073f'),function(x){x.classList.toggle('on',x===b);});list();});});
function tick(){var D=window.D,K=window.DK;if(D!==SEEN&&D&&D.rows){SEEN=D;list();}heads();}
tick();setInterval(tick,1500);
}catch(e){}})();</script>"""


def log(where, e):
    print("S1073 stock list %s: %r" % (where, e), file=sys.stderr)


def dress(html):
    """The page dressed; the page as it was on any fault or when it is already dressed."""
    try:
        if MARK in html or any(html.count(k) != 1 for k in NEED):
            return html
        out = html.replace(WRAP, '<div class="wrap s1073">', 1).replace(BACK, "", 1)
        at = out.find('<div id="desk">')
        out = out[:at] + LIST + HEADS + out[at:]
        i = out.rfind("</body>")
        if i < 0:
            return html
        return out[:i] + CSS + JS + out[i:]
    except Exception as e:                                        # noqa: BLE001
        log("dress", e)
        return html
