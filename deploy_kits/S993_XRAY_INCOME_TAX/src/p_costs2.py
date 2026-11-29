_IC_CSS = """<style>
.ic-year{display:grid;grid-template-columns:1.4fr repeat(5,minmax(0,1fr));align-items:center;gap:8px 16px}
.ic-row,.ic-hd{display:grid;grid-template-columns:1.5fr .6fr 1fr 1fr 1fr .8fr 1.1fr;gap:8px;align-items:center}
.ic-hd{font-size:12px;font-weight:700;color:#3c464e;padding:4px 10px;border-bottom:1px solid #d5dde4}
details.ic{border-bottom:1px solid #e3e8ec}
details.ic>summary{cursor:pointer;list-style:none;padding:7px 10px;min-height:34px;font-size:15px;border-radius:8px}
details.ic>summary::-webkit-details-marker{display:none}
details.ic>summary .ic-mo::before{content:'\\25B8\\00a0';color:#3c464e}
details.ic[open]>summary .ic-mo::before{content:'\\25BE\\00a0'}
details.ic[open]>summary{font-weight:700;background:#f1f6fa}
.ic-in{display:grid;grid-template-columns:1fr 1.25fr;gap:24px;padding:8px 10px 12px;font-size:14px}
.ic-in p{margin:0}
.ic-l{display:flex;justify-content:space-between;gap:10px;border-top:1px solid #e3e7ea;padding:3px 0}
.ic-l.ic-mu{color:#3c464e}
.ic-l>span:last-child,.ic-l>b:last-child{white-space:nowrap;text-align:right}
.ic-inc{color:#2c6e2f;font-weight:700;margin:0 0 4px!important}.ic-cost{color:#8a5a00;font-weight:700;margin:0 0 4px!important}
.ic-pos{color:#2c6e2f}.ic-neg{color:#8c2f2f}
.xc-two{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.xc-gh{margin:0 0 2px!important;font-size:13px;font-weight:700;color:#3c464e}.xc-gh span{font-weight:400}
.xc-all{display:flex;justify-content:space-between;gap:10px;background:#f5f8fa;border-radius:8px;padding:6px 10px;font-size:15px;margin-top:6px}
.xc-be{display:flex;align-items:center;gap:8px;background:#e3f1e0;border-radius:8px;padding:6px 10px;font-size:14px;margin-top:6px}
.xc-be svg{flex:none}
details.xp-card>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:8px;min-height:30px;padding:0;flex-wrap:wrap}
details.xp-card>summary::-webkit-details-marker{display:none}
.xc-form{display:grid;grid-template-columns:1fr 1fr;gap:16px 28px;padding-top:8px;font-size:14px}
.xc-form>div{display:flex;flex-direction:column;gap:6px}
.xc-r{display:flex;justify-content:space-between;align-items:center;gap:10px}
.xc-in{width:110px;min-height:34px;text-align:right;font-size:15px;border:1px solid #8a9aa6;border-radius:6px;padding:0 8px;
 background:#fffbe6;font-family:inherit;box-sizing:border-box}
.xc-cap{display:grid;grid-template-columns:1.4fr 1fr .9fr .7fr;gap:6px;align-items:center}
.xc-cap .xc-in{width:100%}.xc-cap input.xc-nm{text-align:left}
.xc-btns{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}
button.xp-pill{min-height:36px;padding:0 16px;font-size:14px;border-radius:18px}
.xc-msg{border-radius:8px;padding:6px 10px;font-size:14px;margin:0 0 12px}.xc-msg.ok{background:#e3f1e0;color:#1f5222}
.xc-msg.bad{background:#f7e1df;color:#7a2626}
@media (max-width:760px){.ic-year{grid-template-columns:1fr 1fr}.ic-row,.ic-hd{grid-template-columns:1.3fr .6fr 1fr 1fr}
 .ic-row .ic-x,.ic-hd .ic-x{display:none}.ic-in,.xc-two,.xc-form{grid-template-columns:1fr}}
</style>"""

# the browser half of the costing, shared by Today and Income & costs: the month's lines (the Scan App's bills from its feed + his
# own running costs, drawn here as data), the group totals, the real cost per X-ray and the break-even (rounded UP). No network but
# the page's own feed call.
_COST_JS_CORE = """<script>
var CM=(function(){try{return JSON.parse(document.getElementById('xp-cm').textContent);}catch(e){return {m:{}};}})();
var XC=(function(){
function g3(n){var s=String(n);if(s.length<=3)return s;var h=s.slice(0,-3),t=s.slice(-3),p=[];while(h.length>2){p.unshift(h.slice(-2));h=h.slice(0,-2);}if(h)p.unshift(h);return p.join(',')+','+t;}
function rs(v){var n=Math.round(v),neg=n<0;return (neg?'-':'')+'Rs '+g3(Math.abs(n));}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function bx(b){var r=Math.round(b*10)/10;return (r==Math.round(r)?String(Math.round(r)):String(r))+(r==1?' box':' boxes');}
var PLUS='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#2c6e2f" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M3 12h18M12 3v18"></path></svg>';
var MISS=false;
function res(list,c){return (list||[]).map(function(x){var t=String(x[1]||'');if(t.indexOf('bill:')===0){var k=t.slice(5),r=c[k],v=+r;
 if(r===null||r===undefined||r===''||!isFinite(v)){MISS=true;v=0;}return [x[0],'bill',v,0,k];}return [x[0],t,+x[2]||0,x[3]?1:0,''];});}
function sum(l){var s=0;l.forEach(function(x){s+=x[2];});return s;}
function month(ym,c){var m=CM.m&&CM.m[ym];if(!m||!c)return null;MISS=false;var v=res(m.v,c),f=res(m.f,c),V=sum(v),F=sum(f);if(MISS)return null;
 var o={ym:ym,m:m,v:v,f:f,V:V,F:F,A:V+F,n:+m.n||0,inc:(m.inc===null||m.inc===undefined||m.inc==='err')?null:(+m.inc)/100};
 if(o.n){o.per=o.A/o.n;o.vper=o.V/o.n;}
 var fr=+m.frac||1;o.part=fr<0.999999;o.Fm=(o.part&&m.fxfull!==null&&m.fxfull!==undefined)?(F-sum(f.filter(function(x){return x[1]!=='bill';}))+(+m.fxfull)):F;
 o.early=o.part&&fr<0.1;o.ncourse=o.part?Math.round(o.n/fr):o.n;
 if(o.inc!==null&&o.n){o.fee=o.inc/o.n;o.cpx=o.fee-o.vper;o.be=o.cpx>0?Math.ceil(o.Fm/o.cpx-1e-9):null;}
 return o;}
function beShort(o){if(!o||o.be===undefined)return '&mdash;';if(o.be===null)return 'not reached <span class="xp-s xp-blk">the fee does not cover the variable cost</span>';
 if(o.early)return o.be+' X-rays a month <span class="xp-s xp-blk">'+o.n+' so far &middot; too early in the month to say</span>';
 var d=o.ncourse-o.be;return o.be+' X-rays a month <span class="xp-s xp-blk">'+(o.part?'on course for '+o.ncourse+' this month ('+o.n+' so far), ':'this month '+o.n+', ')+Math.abs(d)+(d>=0?' above':' below')+'</span>';}
function beLong(o){if(!o||o.be===undefined)return '';
 if(o.be===null)return '<b>Break-even: not reached.</b> The average fee '+rs(o.fee)+' does not cover the variable '+rs(o.vper)+' per X-ray.';
 if(o.early)return '<b>Break-even: '+o.be+' X-rays a month.</b> Average fee '+rs(o.fee)+' &minus; variable '+rs(o.vper)+' = '+rs(o.cpx)+
  ' per X-ray towards the fixed '+rs(o.Fm)+' (the whole month). '+esc(o.m.mname)+': '+o.n+' X-rays so far &mdash; too early in the month to say.';
 var d=o.ncourse-o.be;return '<b>Break-even: '+o.be+' X-rays a month.</b> Average fee '+rs(o.fee)+' &minus; variable '+rs(o.vper)+' = '+rs(o.cpx)+
  ' per X-ray towards the fixed '+rs(o.Fm)+(o.part?' (the whole month)':'')+'. '+esc(o.m.mname)+': '+(o.part?o.n+' X-rays so far, on course for '+o.ncourse+', ':o.n+' X-rays, ')+
  Math.abs(d)+(d>=0?' above':' below')+' break-even.';}
function tag(t){return t==='bill'?' <span class="xp-tg">bill</span>':(t==='yours'?' <span class="xp-tg y">yours</span>':'');}
function line(x){return '<div class="ic-l'+(x[3]?' ic-mu':'')+'"><span>'+esc(x[0])+tag(x[1])+'</span><span>'+rs(x[2])+'</span></div>';}
function lines(o,fz){var h='<div class="xc-two"><div><p class="xc-gh">Variable <span>&mdash; rise with every X-ray</span></p>';
 o.v.forEach(function(x){h+=line(x);if(x[4]==='films'&&fz){var zk=Object.keys(fz).sort();
  if(zk.length)h+='<div class="ic-l ic-mu"><span>&nbsp;&nbsp;film bought by size (before any credit note):</span><span></span></div>';
  zk.forEach(function(s){var q=fz[s];h+='<div class="ic-l ic-mu"><span>&nbsp;&nbsp;'+esc(s)+(q.boxes?' &middot; '+bx(q.boxes):'')+(q.nobox?' &middot; boxes not read on '+q.nobox:'')+'</span><span>'+rs(q.rs)+'</span></div>';});}});
 h+='<div class="ic-l"><b>Variable</b><b>'+rs(o.V)+(o.n?' <span class="xp-s">('+rs(o.vper)+' per X-ray)</span>':'')+'</b></div></div>';
 h+='<div><p class="xc-gh">Fixed <span>&mdash; the same every month</span></p>';o.f.forEach(function(x){h+=line(x);});
 h+='<div class="ic-l"><b>Fixed</b><b>'+rs(o.F)+'</b></div></div></div>';
 h+='<div class="xc-all"><b>All costs</b><b>'+rs(o.A)+(o.n?' &middot; '+rs(o.per)+' per X-ray':'')+'</b></div>';
 var bl=beLong(o);if(bl)h+='<div class="xc-be">'+PLUS+'<span>'+bl+'</span></div>';
 if(o.m.notes&&o.m.notes.length)h+='<p class="xp-s">'+o.m.notes.map(esc).join(' ')+'</p>';
 return h;}
return {rs:rs,esc:esc,month:month,lines:lines,beShort:beShort,beLong:beLong};
})();
</script>"""


def _fig(v):
    """A setting shown in its box: whole rupees with Indian grouping, a fraction as typed."""
    if v is None:
        return ""
    if float(v) == int(v):
        return _rs(int(v) * 100)[3:]
    return ("%.2f" % v).rstrip("0").rstrip(".")


def _cost_form(S, msg, posted=None):
    raw = S.get("raw") or {}
    opened = (not S.get("saved")) or msg in ("saved", "bad", "same", "busy")

    def box(name, key, label, hint="", width=""):
        v = S.get(key)
        shown = _fig(v) if v is not None else _esc(raw.get(key) or "")
        if posted is not None:
            shown = _esc(str(posted.get(name) or "")[:40])
        return ("<label class='xc-r'><span>%s%s</span><input class='xc-in' name='%s' inputmode='decimal' value='%s'%s></label>"
                % (label, (" <span class='xp-s'>%s</span>" % hint) if hint else "", name, shown,
                   (" style='width:%s'" % width) if width else ""))
    r = S.get("interest_pct")
    left = ["<div><p style='font-weight:700;color:#3c464e'>Every month</p>",
            box("staff_month", "staff_month", "Staff, whole clinic", "(X-rays carry their share of clinic revenue)"),
            box("power_month", "power_month", "Electricity and generator"),
            box("clean_month", "clean_month", "Cleaning and maintenance"),
            box("envelope_each", "envelope_each", "Envelope, per X-ray"),
            box("other_month", "other_month", "Other (your estimate)", "(aprons, repairs outside the AMC, small items)"),
            "</div>"]
    right = ["<div><p style='font-weight:700;color:#3c464e'>Bought once (paid back with interest, as a monthly charge)</p>",
             "<div class='xc-cap xp-s'><span>Item</span><span>Price</span><span>Bought</span><span>Years</span></div>"]
    caps = S.get("capital") or []
    rows = caps + [None]
    typed = None
    if posted is not None:
        cols = [posted.getlist(k) for k in ("cap_name", "cap_price", "cap_bought", "cap_years")]
        typed = [[str(x or "")[:40] for x in r] for r in zip(*cols)][:MAX_CAPITAL + 1] if cols and len(set(len(x) for x in cols)) == 1 else []
        rows = [None] * (len(typed) or 1)
    for i, c in enumerate(rows):
        if typed:
            right.append("<div class='xc-cap'><input class='xc-in xc-nm' name='cap_name' maxlength='40' aria-label='Item %d name' value='%s'>"
                         "<input class='xc-in' name='cap_price' inputmode='decimal' aria-label='Item %d price' value='%s'>"
                         "<input class='xc-in' name='cap_bought' aria-label='Item %d bought (month and year)' value='%s'>"
                         "<input class='xc-in' name='cap_years' inputmode='numeric' aria-label='Item %d years' value='%s'></div>"
                         % (i + 1, _esc(typed[i][0]), i + 1, _esc(typed[i][1]), i + 1, _esc(typed[i][2]), i + 1, _esc(typed[i][3])))
            continue
        nm = c["name"] if c else ""
        right.append("<div class='xc-cap'><input class='xc-in xc-nm' name='cap_name' maxlength='40' aria-label='Item %d name' value='%s'%s>"
                     "<input class='xc-in' name='cap_price' inputmode='decimal' aria-label='Item %d price' value='%s'>"
                     "<input class='xc-in' name='cap_bought' aria-label='Item %d bought (month and year)' placeholder='Jul 2023' value='%s'>"
                     "<input class='xc-in' name='cap_years' inputmode='numeric' aria-label='Item %d years' value='%s'></div>"
                     % (i + 1, _esc(nm), "" if c else " placeholder='New item'", i + 1, _fig(c["price"]) if c else "", i + 1,
                        _esc(_mw(c["bought"])) if c else "", i + 1, ("%d" % c["years"]) if c else ""))
        if c and r is not None:
            s0, s1 = c["bought"], _ym_of(_ym_n(c["bought"]) + c["years"] * 12 - 1)
            right.append("<p class='xp-s' style='color:#2c6e2f'>%s: paid back with interest in %d year%s (%s &ndash; %s); %s a month "
                         "in those months, Rs 0 after.</p>" % (_esc(c["name"]), c["years"], "" if c["years"] == 1 else "s", _mw(s0),
                                                              _mw(s1), _rs(annuity_month(c["price"], r, c["years"]) * 100)))
    fp, fd, ff = S.get("fund_price"), S.get("fund_due"), S.get("fund_from")
    fw = ""
    if fp is not None and fd and ff and r is not None and _ym_n(fd) > _ym_n(ff):
        fw = "%s a month from %s" % (_rs(fund_month(fp, r, _ym_n(fd) - _ym_n(ff)) * 100), _mw(ff))
    fpv = _fig(fp) if fp is not None else _esc(raw.get("fund_price") or "")
    fdv = _esc(_mw(fd)) if fd else ""
    if posted is not None:
        fpv, fdv = _esc(str(posted.get("fund_price") or "")[:40]), _esc(str(posted.get("fund_due") or "")[:40])
    right.append("<div class='xc-cap'><span>Replacement fund &middot; next machine</span>"
                 "<input class='xc-in' name='fund_price' inputmode='decimal' aria-label='Next machine price' value='%s'>"
                 "<input class='xc-in' name='fund_due' aria-label='Next machine due (month and year)' placeholder='Jul 2033' value='%s'>"
                 "<span class='xp-s'>%s</span></div>" % (fpv, fdv, _esc(fw)))
    right.append(box("interest_pct", "interest_pct", "Interest a year on money tied up (%)", width="80px"))
    right.append("<p style='font-weight:700;color:#3c464e;margin-top:6px'>Income tax (section 44ADA)</p>")
    right.append(box("tax_deemed_pct", "tax_deemed_pct", "Income taxed as profit (%)", "(44ADA: half of receipts)", width="80px"))
    right.append(box("tax_slab_pct", "tax_slab_pct", "Your tax slab (%)", width="80px"))
    right.append(box("tax_cess_pct", "tax_cess_pct", "Health and education cess (%)", width="80px"))
    right.append("<p class='xp-s'>To take an item off, clear its name and price. A box left empty is &lsquo;not set&rsquo; "
                 "and its line is left out.</p>")
    right.append("<div class='xc-btns'><button type='button' class='xp-pill' id='xc-add'>%s Add an item</button>"
                 "<button type='submit' class='xp-pill solid'>Save</button></div></div>" % _svg("plus", 14, 2.4))
    return ("<details class='xp-card' id='my-costs'%s><summary><span class='xp-ti amb'>%s</span><b style='font-size:16px;color:#14456e'>"
            "My X-ray costs</b><span class='xp-s'>&mdash; set once; every month uses them</span></summary>"
            "<form class='xc-form' method='post' action='%s/costs/settings'>%s%s</form></details>"
            "<script>(function(){var b=document.getElementById('xc-add');if(!b)return;b.addEventListener('click',function(){"
            "var rows=document.querySelectorAll('#my-costs .xc-cap');var last=null;for(var i=0;i<rows.length;i++){if(rows[i].querySelector('[name=cap_name]'))last=rows[i];}"
            "if(!last||document.querySelectorAll('#my-costs [name=cap_name]').length>=%d)return;var c=last.cloneNode(true);"
            "[].forEach.call(c.querySelectorAll('input'),function(x){x.value='';});last.parentNode.insertBefore(c,last.nextSibling);"
            "c.querySelector('input').focus();});})();</script>"
            % (" open" if opened else "", _svg("sliders", 18), BASE, "".join(left), "".join(right), MAX_CAPITAL + 1))


