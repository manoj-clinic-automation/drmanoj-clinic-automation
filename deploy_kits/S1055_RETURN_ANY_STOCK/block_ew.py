

# ---- S1055_RETURN_ANY_STOCK (01-Dec-2026, Sanjeevni session 589; his "YES" 20:55 IST after his live check of S1053_RETURN_BOX) ----------
#  Add to return reaches EVERY row: a near row whose batch is on no bill keeps the shelf's own batch and expiry on the slip (the dealer and
#  rate from that item's bill, the dealer changeable among its dealers); an item with no purchase bill since 1-Apr asks for the dealer
#  from all dealers (a search box), its slip line has no value. The data island gains each row's expiry (mm/yy) and packing and the dealer
#  list; the script is S1053's with the form's three cases. The page itself unchanged.
KIT_S1055 = "S1055_RETURN_ANY_STOCK"
_s1053_data_before_s1055 = _s1053_data


def _s1053_data(con, today):                                         # noqa: F811 -- S1055
    d = _s1053_data_before_s1055(con, today)
    if not d:
        return d
    import purchase_return as _PR1055                                # noqa: PLC0415
    run_, sec = newest(con)
    sec = now_view(sec, today)
    for key, rows in (("near", sec.get("near", [])), ("dump", sec.get("dump", []))):
        for o, x in zip(d.get(key) or [], rows):
            o["expiry"] = mmyy(x["expiry"]) if (key == "near" and x.get("expiry")) else ""
            o["packing"] = str(x.get("packing") or "")
    d["dealers"] = _PR1055.dealers(con) if hasattr(_PR1055, "dealers") else []
    return d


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
function form(tr,item,batch,units,pack,reason,exp,packing){
 var nx=tr.nextSibling;if(nx&&nx.getAttribute&&nx.getAttribute('data-s1053')){nx.parentNode.removeChild(nx);return;}
 var cols=tr.children.length,f=E('tr',{'data-s1053':'1',style:'background:#FFFBF2'}),td=E('td',{colspan:String(cols),style:'padding:12px 14px'});f.appendChild(td);tr.parentNode.insertBefore(f,tr.nextSibling);
 td.appendChild(E('div',{style:'color:#4A5057;font-size:13px'},'Reading the purchase bills of '+item+'…'));
 fetch(U+'/items?q='+encodeURIComponent(item),{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
  td.textContent='';var h=null;(j.hits||[]).forEach(function(x){if(!h&&N(x.item)===N(item))h=x;});
  var bs=h?(h.batches||[]):[];var exact=-1;if(batch)bs.forEach(function(b,i){if(exact<0&&B(b.batch)===B(batch))exact=i;});
  var mode=!bs.length?'nobill':((batch&&exact<0)?'shelf':'bill');
  var g=E('div',{style:'display:flex;gap:14px;align-items:flex-end;flex-wrap:wrap'});td.appendChild(g);
  var L=function(t){return E('label',{style:'display:flex;flex-direction:column;gap:5px;font-size:12px;color:#4A5057;font-weight:600'},t);};
  var SEL='min-height:44px;border:1px solid #C9CED4;border-radius:8px;padding:0 10px;background:#fff;color:#1F2328;font:inherit;max-width:520px';
  var unit=pack>1?'strip':'piece';var opts=[];var sel=E('select',{style:SEL});var flt=null;
  function dd(s){s=String(s||'');return s.slice(8,10)+'-'+s.slice(5,7);}
  if(mode==='bill'){bs.forEach(function(b,i){opts.push({sup:b.sup,supplier:b.supplier,batch:b.batch,rate:b.rate_p,t:b.supplier+' · '+b.batch+' · bill '+b.bill_no+', '+dd(b.bill_date)+' · ₹'+rs(b.rate_p)+' a '+unit});});}
  else if(mode==='shelf'){var seen={};bs.forEach(function(b){if(seen[b.sup])return;seen[b.sup]=1;opts.push({sup:b.sup,supplier:b.supplier,batch:b.batch,rate:b.rate_p,t:b.supplier+' · rate from bill '+b.bill_no+', '+dd(b.bill_date)+' (batch '+b.batch+') · ₹'+rs(b.rate_p)+' a '+unit});});}
  else{(D.dealers||[]).forEach(function(d){opts.push({sup:d.sup,supplier:d.supplier,t:d.supplier});});}
  function fill(q){sel.textContent='';if(mode==='nobill')sel.appendChild(E('option',{value:''},'— pick the dealer it came from —'));var n=0;opts.forEach(function(o,i){if(q&&N(o.supplier).indexOf(N(q))<0)return;sel.appendChild(E('option',{value:String(i)},o.t));n++;});return n;}
  var l1=L(mode==='nobill'?'Dealer (no purchase bill since 1-Apr)':(mode==='shelf'?'Dealer · rate (from its bill)':'Dealer · batch (from its purchase bill)'));
  if(mode==='nobill'){flt=E('input',{type:'search',placeholder:'Type to find the dealer',style:SEL+';margin-bottom:4px'});l1.appendChild(flt);flt.oninput=function(){fill(flt.value);val();};}
  fill('');if(mode==='bill')sel.value=String(exact>=0?exact:0);l1.appendChild(sel);g.appendChild(l1);
  var l2=L(pack>1?'Strips':'Pieces');
  var q=E('input',{type:'number',min:'1',step:'1',inputmode:'numeric',value:String(Math.max(1,Math.floor((units||0)/(pack||1)))),style:'min-height:44px;border:1px solid #C9CED4;border-radius:8px;padding:0 10px;width:90px;box-sizing:border-box;font:inherit'});
  l2.appendChild(q);g.appendChild(l2);
  var l3=E('div',{style:'display:flex;flex-direction:column;gap:5px;font-size:12px;color:#4A5057;font-weight:600'},'Reason');var rw=E('div',{style:'display:flex;gap:6px;flex-wrap:wrap'});l3.appendChild(rw);g.appendChild(l3);
  var rsn=reason;var rb=[];(D.reasons||[]).forEach(function(x){var b=E('button',{type:'button'},x.label);rb.push([b,x.k]);b.onclick=function(){rsn=x.k;paint();};rw.appendChild(b);});
  function paint(){rb.forEach(function(p){p[0].setAttribute('style','min-height:44px;border-radius:8px;padding:0 12px;cursor:pointer;'+(p[1]===rsn?'border:0;background:#0F5F5F;color:#fff;font-weight:600':'border:1px solid #C9CED4;background:#fff;color:#1F2328'));});}
  paint();
  var act=E('div',{style:'display:flex;gap:8px'});g.appendChild(act);
  var cn=E('button',{type:'button',style:'min-height:44px;border:1px solid #C9CED4;background:#fff;border-radius:8px;padding:0 12px;cursor:pointer'},'Cancel');
  var go=E('button',{type:'button',style:'min-height:44px;border:0;background:#0F5F5F;color:#fff;border-radius:8px;padding:0 16px;font-weight:600;cursor:pointer'});
  act.appendChild(cn);act.appendChild(go);
  var words=mode==='nobill'?('No purchase bill of '+item+' since 1-Apr: pick the dealer it came from. The slip shows no value -- Amir\'s Marg return sets it.')
   :(mode==='shelf'?('The slip prints the shelf\'s batch '+batch+(exp?', exp '+exp:'')+' -- not on any bill of '+item+'; the dealer and rate are from its bill. Pick another dealer if this batch came from them.')
   :'Goes on that dealer\'s open return (a new R-number if none is open). Darpan or reception prints the slip as today.');
  var msg=E('div',{style:'font-size:13px;color:#4A5057;margin-top:8px'},words);td.appendChild(msg);
  function cur(){var v=sel.value;return v===''?null:opts[+v];}
  function val(){var o=cur(),n=parseInt(q.value,10)||0;go.textContent='Add to return'+(o&&o.rate&&n>0?' · ₹'+rs(o.rate*n):'');}
  sel.onchange=val;q.oninput=val;val();cn.onclick=function(){f.parentNode.removeChild(f);};
  go.onclick=function(){var o=cur(),n=parseInt(q.value,10)||0;
   if(!o){msg.textContent='Pick the dealer it came from.';msg.style.color='#8A3B12';return;}
   if(n<1){msg.textContent='The strips must be a whole number, 1 or more.';msg.style.color='#8A3B12';return;}
   var body={do:'add',item:(h?h.item:item),qty:n,reason:rsn,sup:o.sup};
   if(mode==='bill')body.batch=o.batch;else if(mode==='shelf'){body.bill_batch=o.batch;body.shelf_batch=batch;body.shelf_expiry=exp||'';}
   else{body.nobill=true;body.shelf_batch=batch||'';body.shelf_expiry=exp||'';body.packing=packing||'';}
   go.disabled=true;fetch(U+'/act?lang=en',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
   .then(function(r){return r.json().catch(function(){return {ok:false};});}).then(function(j){
    if(j&&j.ok){D.box=(D.box||[]).concat([{item:body.item,batch:(mode==='bill'?o.batch:(batch||'')),rno:j.rno,supplier:o.supplier,qty:n,unit:(pack>1?'strips':'pcs')}]);f.parentNode.removeChild(f);chip(tr.lastChild,chipOf(item,batch));}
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
 var b=E('button',{type:'button',style:BTN},'Add to return');b.onclick=function(){form(tr,x?x.item:item,batch,x?x.units:0,x?x.pack:1,reason,x?x.expiry:'',x?x.packing:'');};c.appendChild(b);});}
wire(2,D.near||[],'expiry');wire(3,D.dump||[],'slow');
})();</script>"""
# ---- S1055 end --------------------------------------------------------------------------------------------------------------------------
