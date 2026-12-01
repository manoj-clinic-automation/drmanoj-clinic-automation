

# ---- S1053_RETURN_BOX (01-Dec-2026, Sanjeevni session 589; purchase returns part 3, his "ok" 20:08 IST on board 5; D1177) ---------------
#  ADD TO RETURN on his Expiry watch: every row of 2 · Near expiry and of 3 · Dump (orthotics and medicines) gets a button; it opens a small
#  form on the row -- the dealer and batch from that item's purchase bills (purchase_return's own list: a near-expiry row opens on its batch,
#  a dump row on the newest bought), the strips (its stock, whole), the reason (Near expiry for section 2, Not selling for section 3) -- and
#  posts to the returns desk's own door (/finance/porders/api/preturn/act, do=add): the line joins that dealer's open return as if Darpan
#  had set it aside; Darpan or reception prints the slip as today. A row already in the return box shows its chip instead. The page itself
#  is drawn by the S638 code unchanged; this block adds one data island and one script at its end. Nothing when the returns desk is off.
KIT_S1053 = "S1053_RETURN_BOX"
_owner_page_before_s1053 = owner_page
_S1053_JS = r"""<script>(function(){
var D;try{D=JSON.parse(document.getElementById('s1053d').textContent);}catch(e){return;}
var U='/finance/porders/api/preturn';
function N(s){return String(s||'').toUpperCase().replace(/\s+/g,' ').trim();}
function B(s){return N(s).replace(/[^A-Z0-9]/g,'');}
function E(t,a,s){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(s)e.textContent=s;return e;}
function rs(p){return (Math.round(p)/100).toLocaleString('en-IN',{maximumFractionDigits:2});}
var BTN='min-height:40px;border:1px solid #0F5F5F;color:#0F5F5F;background:#fff;border-radius:8px;padding:0 12px;font-weight:600;cursor:pointer';
var CHIP='display:inline-block;background:#E3F1EF;color:#0F5F5F;border-radius:8px;padding:6px 10px;font-size:13px;font-weight:600';
function chipOf(item,batch){var it=N(item),bt=B(batch);return (D.box||[]).filter(function(x){return N(x.item)===it&&(!bt||B(x.batch)===bt);});}
function chip(c,ls){c.textContent='';ls.forEach(function(x){c.appendChild(E('span',{style:CHIP},'In return '+x.rno+' · '+x.supplier+' · '+x.qty+' '+x.unit));c.appendChild(document.createTextNode(' '));});}
function sec(n){var ds=document.querySelectorAll('details');for(var i=0;i<ds.length;i++){var h=ds[i].querySelector('summary h3');if(h&&h.textContent.trim().indexOf(n+' ')===0&&!ds[i].classList.contains('inner'))return ds[i];}return null;}
function rowsOf(d){var out=[];if(!d)return out;var ts=d.querySelectorAll('table');for(var i=0;i<ts.length;i++){var trs=ts[i].querySelectorAll('tr');for(var j=0;j<trs.length;j++)out.push(trs[j]);}return out;}
function first(td){var n=td.firstChild;return n&&n.nodeType===3?n.nodeValue:td.textContent;}
function form(tr,item,batch,units,pack,reason){
 var nx=tr.nextSibling;if(nx&&nx.getAttribute&&nx.getAttribute('data-s1053')){nx.parentNode.removeChild(nx);return;}
 var cols=tr.children.length,f=E('tr',{'data-s1053':'1',style:'background:#FFFBF2'}),td=E('td',{colspan:String(cols),style:'padding:12px 14px'});f.appendChild(td);tr.parentNode.insertBefore(f,tr.nextSibling);
 td.appendChild(E('div',{style:'color:#4A5057;font-size:13px'},'Reading the purchase bills of '+item+'…'));
 fetch(U+'/items?q='+encodeURIComponent(item),{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
  td.textContent='';var h=null;(j.hits||[]).forEach(function(x){if(!h&&N(x.item)===N(item))h=x;});
  if(!h||!(h.batches||[]).length){td.appendChild(E('div',{style:'font-size:13px;color:#8A3B12'},'No purchase bill of '+item+' found in the last 900 days -- record it on Purchase orders (+ Record a return).'));return;}
  var g=E('div',{style:'display:flex;gap:14px;align-items:flex-end;flex-wrap:wrap'});td.appendChild(g);
  var l1=E('label',{style:'display:flex;flex-direction:column;gap:5px;font-size:12px;color:#4A5057;font-weight:600'},'Dealer · batch (from its purchase bill)');
  var sel=E('select',{style:'min-height:44px;border:1px solid #C9CED4;border-radius:8px;padding:0 10px;background:#fff;color:#1F2328;font:inherit'});
  var pick=0;h.batches.forEach(function(b,i){var o=E('option',{value:String(i)},b.supplier+' · '+b.batch+' · bill '+b.bill_no+', '+String(b.bill_date||'').slice(8,10)+'-'+String(b.bill_date||'').slice(5,7)+' · ₹'+rs(b.rate_p)+' a '+(pack>1?'strip':'piece'));sel.appendChild(o);if(batch&&B(b.batch)===B(batch))pick=i;});
  sel.value=String(pick);l1.appendChild(sel);g.appendChild(l1);
  var l2=E('label',{style:'display:flex;flex-direction:column;gap:5px;font-size:12px;color:#4A5057;font-weight:600'},pack>1?'Strips':'Pieces');
  var q=E('input',{type:'number',min:'1',step:'1',inputmode:'numeric',value:String(Math.max(1,Math.floor((units||0)/(pack||1)))),style:'min-height:44px;border:1px solid #C9CED4;border-radius:8px;padding:0 10px;width:90px;box-sizing:border-box;font:inherit'});
  l2.appendChild(q);g.appendChild(l2);
  var l3=E('div',{style:'display:flex;flex-direction:column;gap:5px;font-size:12px;color:#4A5057;font-weight:600'},'Reason');var rw=E('div',{style:'display:flex;gap:6px;flex-wrap:wrap'});l3.appendChild(rw);g.appendChild(l3);
  var rsn=reason;var rb=[];(D.reasons||[]).forEach(function(x){var b=E('button',{type:'button'},x.label);rb.push([b,x.k]);b.onclick=function(){rsn=x.k;paint();};rw.appendChild(b);});
  function paint(){rb.forEach(function(p){p[0].setAttribute('style','min-height:44px;border-radius:8px;padding:0 12px;cursor:pointer;'+(p[1]===rsn?'border:0;background:#0F5F5F;color:#fff;font-weight:600':'border:1px solid #C9CED4;background:#fff;color:#1F2328'));});}
  paint();
  var act=E('div',{style:'display:flex;gap:8px'});g.appendChild(act);
  var cn=E('button',{type:'button',style:'min-height:44px;border:1px solid #C9CED4;background:#fff;border-radius:8px;padding:0 12px;cursor:pointer'},'Cancel');
  var go=E('button',{type:'button',style:'min-height:44px;border:0;background:#0F5F5F;color:#fff;border-radius:8px;padding:0 16px;font-weight:600;cursor:pointer'});
  act.appendChild(cn);act.appendChild(go);var msg=E('div',{style:'font-size:13px;color:#4A5057;margin-top:8px'},'Goes on that dealer\'s open return (a new R-number if none is open). Darpan or reception prints the slip as today.');td.appendChild(msg);
  function val(){var b=h.batches[+sel.value]||{},n=parseInt(q.value,10)||0;go.textContent='Add to return'+(n>0?' · ₹'+rs((b.rate_p||0)*n):'');}
  sel.onchange=val;q.oninput=val;val();cn.onclick=function(){f.parentNode.removeChild(f);};
  go.onclick=function(){var b=h.batches[+sel.value],n=parseInt(q.value,10)||0;if(!b||n<1){msg.textContent='The strips must be a whole number, 1 or more.';return;}
   go.disabled=true;fetch(U+'/act?lang=en',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({do:'add',item:h.item,batch:b.batch,sup:b.sup,qty:n,reason:rsn})})
   .then(function(r){return r.json().catch(function(){return {ok:false};});}).then(function(j){
    if(j&&j.ok){D.box=(D.box||[]).concat([{item:h.item,batch:b.batch,rno:j.rno,supplier:b.supplier,qty:n,unit:(pack>1?'strips':'pcs')}]);f.parentNode.removeChild(f);chip(tr.lastChild,chipOf(item,batch));}
    else{go.disabled=false;msg.textContent=(j&&j.message)||'Not added -- try again.';msg.style.color='#8A3B12';}}).catch(function(){go.disabled=false;msg.textContent='Not added -- try again.';msg.style.color='#8A3B12';});};
 }).catch(function(){td.textContent='The purchase bills could not be read just now -- try again.';});
}
function wire(n,rows,reason){var d=sec(n);rowsOf(d).forEach(function(tr){
 if(tr.getAttribute('data-s1053'))return;var tds=tr.querySelectorAll('td');var ths=tr.querySelectorAll('th');
 if(ths.length){tr.appendChild(E('th',null,''));return;}
 if(tds.length<4||tr.className==='grp'||tr.className==='sep'){if(tds.length===1)tds[0].setAttribute('colspan',String((+tds[0].getAttribute('colspan')||4)+1));return;}
 var item=N(first(tds[0])),batch=n===2?N(tds[1].textContent):'',x=null;
 rows.forEach(function(r){if(!x&&N(r.item)===item&&(n!==2||B(r.batch)===B(batch)))x=r;});
 var c=E('td',{style:'text-align:right;white-space:nowrap'});tr.appendChild(c);var ls=chipOf(item,batch);
 if(ls.length){chip(c,ls);return;}
 var b=E('button',{type:'button',style:BTN},'Add to return');b.onclick=function(){form(tr,item,batch,x?x.units:0,x?x.pack:1,reason);};c.appendChild(b);});}
wire(2,D.near||[],'expiry');wire(3,D.dump||[],'slow');
})();</script>"""


def _s1053_data(con, today):
    import purchase_return as _PR1053                                # noqa: PLC0415 -- beside this file
    if not _PR1053.on(con):
        return None
    run_, sec = newest(con)
    if not run_:
        return None
    sec = now_view(sec, today)
    near = [dict(item=x["item"], batch=x["batch"], units=int(round(float(x["units"] or 0))), pack=int(x["pack"] or 1)) for x in sec.get("near", [])]
    dump = [dict(item=x["item"], batch="", units=int(round(float(x["units"] or 0))), pack=int(x["pack"] or 1)) for x in sec.get("dump", [])]
    box = [dict(item=ln["item"], batch=ln["batch"], rno=ln["rno"], supplier=ln["supplier"], qty=ln["qty"],
                unit=_PR1053.unit_word(ln["packing"], "en")) for ln in _PR1053.box_lines(con)]
    return dict(near=near, dump=dump, box=box, reasons=[dict(k=k, label=en) for k, _hi, en, _ro in _PR1053.REASONS])


def owner_page(con, today=None, saved=None):                         # noqa: F811 -- S1053: Add to return on Near expiry and Dump
    h = _owner_page_before_s1053(con, today=today, saved=saved)
    try:
        d = _s1053_data(con, today or now_ist().date())
        if not d:
            return h
        add = ('<script type="application/json" id="s1053d">%s</script>' % json.dumps(d, ensure_ascii=False).replace("</", "<\\/")) + _S1053_JS
        i = h.rfind("</body>")
        return (h[:i] + add + h[i:]) if i >= 0 else (h + add)
    except Exception as e:                                           # noqa: BLE001 -- the page as before
        print("expiry_watch S1053 Add to return skipped: %s" % str(e)[:160], file=sys.stderr)
        return h
# ---- S1053 end --------------------------------------------------------------------------------------------------------------------------


