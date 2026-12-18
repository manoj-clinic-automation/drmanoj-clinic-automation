#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""desk_charges.py -- S1465_SLIP_DESK_COMPACT (the parent, S735, 18-Dec-2026). His words 13:25: "a list of the X-rays and procedures and their
charges which I want to access from here only so that I can add a new one or edit a existing one"; FINAL 13:56 on the drawing.

One button on the slip desk, "Charge list: add / edit", and the panel it opens over the desk: X-rays / Procedures, a find box, a row to add a
line, and Edit on every line -- name, charge, film size and films, asks right / left, "Take off the list" (two taps; nothing is deleted, the
line waits under "Off the list" and one tap puts it back).

It WRITES NOTHING ITSELF: every change goes through his price list's own doors (owner_sheets: /finance/clinic/sheets/add, /rename, /price,
/film, /side, /status), with their rules and their audit lines. Its one door reads: GET /finance/slips/desk/api/charges -- every line, on or off.
The login manoj only, here and there. Slips already saved keep the charge they were saved with.
Mounted by parchi_desk.init (guarded); box() is '' for every other login. No patient name, number or secret in this file (F-185).
"""
import json

from flask import Blueprint, jsonify

VERSION = "S1465-CHARGES-1.0"
OWNER = "manoj"
API = "/finance/slips/desk/api/charges"
SHEETS = "/finance/clinic/sheets"
bp = Blueprint("desk_charges", __name__)
_db = _gate = None


def init(app, db_getter, gate):
    """Mount only; touches no database (F-303)."""
    global _db, _gate
    _db, _gate = db_getter, gate
    app.register_blueprint(bp)
    return bp


def _is_owner(u):
    return str((u or {}).get("user") or "").strip().lower() == OWNER


@bp.route(API)
def api_charges():
    """Every line of the X-ray / procedure charge list: on = the desk offers it."""
    u, err = _gate()
    if err:
        return err
    if not _is_owner(u):
        return jsonify(ok=False, err="This list is the doctor's own."), 403
    import owner_sheets                                  # noqa: PLC0415 -- beside this file
    out = []
    for r in owner_sheets.services(_db()):
        f = r.get("film") or ("", 1, 0)
        out.append(dict(id=r["id"], k=r["kind"], n=r["name"], p=int(r["price_p"] or 0), side=1 if r["side"] == "ask" else 0,
                        on=bool(r["active"]) and r["status"] == "approved", act=bool(r["active"]),
                        size=f[0] or "", films=int(f[1] or 1), both=int(f[2] or 0)))
    out.sort(key=lambda r: r["n"].lower())
    return jsonify(ok=True, rows=out)


def box(u):
    """The button and the closed panel -- his login only."""
    if not _is_owner(u) or _gate is None:
        return ""
    return HTML.replace("__API__", json.dumps(API)).replace("__SH__", json.dumps(SHEETS))


HTML = r"""<style>
#chgb{font:inherit;font-size:14px;font-weight:700;min-height:34px;padding:0 12px;border:1px solid #14456e;border-radius:8px;background:#e3edf6;color:#14456e;cursor:pointer}
#chgh{margin:0 0 8px}#chgh:not(:has(button)){margin:0}
#chg{position:fixed;inset:0;background:rgba(11,45,74,.45);display:flex;justify-content:center;align-items:flex-start;padding:44px 12px 12px;z-index:40;color:#14181c;font-size:15px}
#chg section{background:#fff;border-radius:12px;width:100%;max-width:980px;max-height:100%;display:flex;flex-direction:column;gap:10px;padding:14px;min-height:0}
#chg .hd,#chg .ad,#chg .r{display:flex;flex-wrap:wrap;align-items:center;gap:8px}#chg h2{margin:0;font-size:18px;color:#14456e}
#chg button{font:inherit;min-height:34px;padding:0 14px;border:1px solid #14456e;border-radius:7px;background:#fff;color:#14456e;font-weight:600;cursor:pointer}
#chg button.on,#chg button.pr{background:#14456e;color:#fff;font-weight:700}#chg button.gy{border-color:#6b7b86;color:#14181c}#chg button.dg{border-color:#9c2a20;color:#9c2a20}#chg button.dg.sure{background:#9c2a20;color:#fff}
#chg button:disabled{opacity:.5}#chg button:focus-visible,#chgb:focus-visible{outline:3px solid #9dc0e0;outline-offset:1px}
#chg input:not([type=checkbox]),#chg select{height:34px;min-height:0;border:1px solid #6b7b86;border-radius:7px;background:#fffbe6;padding:0 8px;font-size:15px;width:auto;min-width:0}
#chg input[type=checkbox]{width:18px;height:18px;min-height:0;margin:0}#chg .ad{align-items:end;background:#e3edf6;border-radius:8px;padding:8px 10px}
#chg label.l{font-size:13px;font-weight:600;color:#3c464e}#chg label.l>*{display:block;margin-top:1px}#chg label.c{display:inline-flex;align-items:center;gap:6px;font-size:14px;min-height:34px}
#chg .nm{flex:1;min-width:200px}#chg label.nm input,#chg .r input.nm{width:100%}#chg .r input.nm{width:auto}#chg .ch{width:92px!important}
#chg .ls{overflow:auto;min-height:120px;flex:1}#chg .r{min-height:42px;border-bottom:1px solid #e1e7eb;padding:3px 2px}#chg .r.ed>span:not([style]){align-self:center;margin-top:14px}#chg .r.ed{align-items:end;background:#f1f6fa;padding:8px;border-radius:8px}
#chg .r b{width:84px;text-align:right}#chg .r .fl{width:104px;font-size:13px;color:#3c464e}#chg .r .sd{width:60px;font-size:13px;color:#3c464e}
#chg .ms{font-weight:600;min-height:20px;color:#1f6b3a}#chg .ms.bad{color:#9c2a20}#chg .of{font-size:14px;font-weight:700;color:#3c464e;margin:12px 0 2px}
</style><div id="chgh"><button type="button" id="chgb" aria-haspopup="dialog">Charge list: add / edit</button></div>
<div id="chg" hidden><section role="dialog" aria-modal="true" aria-labelledby="chgt">
<div class="hd"><h2 id="chgt">Charge list</h2><button type="button" data-k="xray">X-rays</button><button type="button" data-k="proc">Procedures</button>
<input id="chgq" class="nm" aria-label="Find in the list" placeholder="find: knee, slab" autocomplete="off"><button type="button" class="gy" id="chgx">Close</button></div>
<div class="ad"><label class="l nm"><span id="chgw">New X-ray</span><input id="chgn" maxlength="80" autocomplete="off" placeholder="name, as it should read on the slip"></label>
<label class="l">Charge (Rs)<input id="chgp" class="ch" inputmode="numeric" autocomplete="off"></label><span id="chgf" style="display:contents"></span>
<label class="c"><input type="checkbox" id="chgs">Ask R / L</label><button type="button" class="pr" id="chga">Add</button></div>
<div class="ms" id="chgm" aria-live="polite"></div><div class="ls" id="chgl"></div></section></div>
<script>(function(){var A=__API__,H=__SH__,L=[],k='xray',ed=0,busy=false,by=function(i){return document.getElementById(i);},P=by('chg'),B=by('chgb');
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function btn(c,x,f){var b=el('button',c,x);b.type='button';b.onclick=f;return b;}
function say(ok,t){var m=by('chgm');m.className='ms'+(ok?'':' bad');m.textContent=t||'';}
function rs(p){return '\u20b9'+(p/100).toLocaleString('en-IN');}
function num(p){return String(p/100);}
function film(size,n,s0){var w=el('span');w.style.display='contents';var a=el('label','l'),s=el('select');a.appendChild(document.createTextNode('Film'));
 (s0?[['','not set']]:[]).concat([['8x10','8 \u00d7 10'],['11x14','11 \u00d7 14']]).forEach(function(o){var x=el('option','',o[1]);x.value=o[0];s.appendChild(x);});s.value=size||(s0?'':'8x10');a.appendChild(s);
 var b=el('label','l'),c=el('select');b.appendChild(document.createTextNode('Films'));for(var i=1;i<7;i++){var y=el('option','',i);y.value=i;c.appendChild(y);}c.value=n||1;b.appendChild(c);w.appendChild(a);w.appendChild(b);return {w:w,s:s,c:c};}
var nf=film('8x10',1,false);by('chgf').appendChild(nf.w);
function post(path,o){var b=Object.keys(o).map(function(x){return encodeURIComponent(x)+'='+encodeURIComponent(o[x]);}).join('&');
 return fetch(H+path,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/x-www-form-urlencoded','X-Requested-With':'fetch'},body:b})
 .then(function(r){return r.json().catch(function(){return {ok:false,msg:'HTTP '+r.status};});}).catch(function(){return {ok:false,msg:'no answer from the server'};});}
function chain(S){return S.reduce(function(p,s){return p.then(function(r){return r.ok?post(s[0],s[1]):r;});},Promise.resolve({ok:true}));}
function load(){return fetch(A,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(function(r){if(r&&r.ok){L=r.rows;draw();}else say(false,(r&&(r.err||r.message))||'The list could not be read.');}).catch(function(){say(false,'The list could not be read. Try again.');});}
function after(ok,t,bad){busy=false;return load().then(function(){say(ok,ok?t:'Not saved: '+(bad||'try again'));if(window.DESK&&DESK.tiles)DESK.tiles();});}
function run(S,t){if(busy)return;busy=true;say(true,'Saving\u2026');chain(S).then(function(r){if(r.ok)ed=0;after(r.ok,t,r.msg||r.message||r.error);});}
function edit(x){var d=el('div','r ed'),n=el('input','nm'),p=el('input','ch');n.value=x.n;n.maxLength=80;n.setAttribute('aria-label','Name');p.value=num(x.p);p.inputMode='numeric';p.setAttribute('aria-label','Charge (Rs)');
 d.appendChild(n);d.appendChild(el('span','','\u20b9'));d.appendChild(p);var f=null;if(x.k==='xray'){f=film(x.size,x.films,!x.size);d.appendChild(f.w);}
 var c=el('label','c'),s=el('input');s.type='checkbox';s.checked=!!x.side;c.appendChild(s);c.appendChild(document.createTextNode('Ask R / L'));d.appendChild(c);
 function save(){var S=[],nn=n.value.trim().replace(/\s+/g,' '),pp=p.value.trim();if(!nn){say(false,'A name is needed.');n.focus();return;}if(!/^[0-9,]+(\.\d{1,2})?$/.test(pp)){say(false,'The charge is a number, like 500.');p.focus();return;}
  if(nn!==x.n)S.push(['/rename',{id:x.id,name:nn}]);if(Math.round(Number(pp.replace(/,/g,''))*100)!==x.p)S.push(['/price',{id:x.id,price:pp}]);
  if(f&&(f.s.value!==x.size||Number(f.c.value)!==x.films))S.push(['/film',{id:x.id,size:f.s.value,films:f.c.value,both_one:x.both}]);
  if(s.checked!==!!x.side)S.push(['/side',{id:x.id,ask:s.checked?1:0}]);if(!S.length){ed=0;say(true,'');draw();return;}run(S,'Saved: '+nn+' '+rs(Math.round(Number(pp.replace(/,/g,''))*100))+'. The desk shows it now.');}
 d.appendChild(btn('pr','Save',save));d.appendChild(btn('gy','Cancel',function(){ed=0;say(true,'');draw();}));
 var o=btn('dg','Take off the list',function(){if(!o._s){o._s=1;o.className='dg sure';o.textContent='Tap again to take it off';setTimeout(function(){o._s=0;o.className='dg';o.textContent='Take off the list';},5000);return;}run([['/status',{id:x.id,s:'rejected'}]],x.n+' is off the list. It waits below; one tap puts it back.');});d.appendChild(o);
 [n,p].forEach(function(e){e.onkeydown=function(v){if(v.key==='Enter'){v.preventDefault();save();}};});setTimeout(function(){p.focus();p.select();},0);return d;}
function row(x){if(x.on&&x.id===ed)return edit(x);var d=el('div','r');d.appendChild(el('span','nm',x.n));if(x.k==='xray')d.appendChild(el('span','fl',(x.size?x.size.replace('x',' \u00d7 '):'film not set')+(x.films>1?' \u00b7 '+x.films+' films':'')));
 d.appendChild(el('span','sd',x.side?'R / L':''));d.appendChild(el('b','',rs(x.p)));
 d.appendChild(x.on?btn('','Edit',function(){ed=x.id;say(true,'');draw();}):btn('','Put back',function(){run((x.act?[]:[['/active',{id:x.id,on:1}]]).concat([['/status',{id:x.id,s:'approved'}]]),x.n+' is on the list again.');}));return d;}
function draw(){var q=by('chgq').value.trim().toLowerCase(),l=by('chgl'),t=l.scrollTop;l.innerHTML='';
 [].forEach.call(P.querySelectorAll('[data-k]'),function(b){var on=b.getAttribute('data-k')===k;b.className=on?'on':'';b.setAttribute('aria-pressed',on?'true':'false');});
 by('chgw').textContent=k==='xray'?'New X-ray':'New procedure';by('chgf').style.display=k==='xray'?'contents':'none';
 var M=L.filter(function(x){return x.k===k&&(!q||x.n.toLowerCase().indexOf(q)>=0);}),on=M.filter(function(x){return x.on;}),off=M.filter(function(x){return !x.on;});
 on.forEach(function(x){l.appendChild(row(x));});if(!on.length)l.appendChild(el('p','',q?'Nothing on the list by that name.':'Nothing on the list.'));
 if(off.length){l.appendChild(el('div','of','Off the list: '+off.length));off.forEach(function(x){l.appendChild(row(x));});}l.scrollTop=t;}
function add(){if(busy)return;var n=by('chgn').value.trim().replace(/\s+/g,' '),p=by('chgp').value.trim(),a=by('chgs').checked,kk=k;if(!n){say(false,'Write the name.');by('chgn').focus();return;}
 if(!/^[0-9,]+(\.\d{1,2})?$/.test(p)){say(false,'Write the charge, a number like 500.');by('chgp').focus();return;}
 var was=L.filter(function(x){return x.k===kk&&x.n.toLowerCase()===n.toLowerCase();})[0];if(was){by('chgq').value=was.n;ed=was.on?was.id:0;draw();say(false,was.on?'It is already on the list, open below: change it there.':'It was taken off the list. "Put back" below brings it back.');return;}
 busy=true;say(true,'Saving\u2026');post('/add',{kind:kk,name:n,price:p,size:nf.s.value,films:nf.c.value}).then(function(r){if(!r.ok){after(false,'',r.msg||r.message||r.error);return;}
  by('chgn').value='';by('chgp').value='';by('chgs').checked=false;nf.s.value='8x10';nf.c.value='1';by('chgq').value='';
  load().then(function(){var x=L.filter(function(y){return y.k===kk&&y.n.toLowerCase()===n.toLowerCase();})[0];return a&&x?post('/side',{id:x.id,ask:1}):{ok:true};}).then(function(r2){after(r2.ok,'Added: '+n+'. It is on the desk now.','added, but "Ask R / L" did not save: open it and tick it again');by('chgn').focus();});});}
function open(){P.hidden=false;ed=0;say(true,'');by('chgq').value='';draw();load();by('chgq').focus();}
function shut(){P.hidden=true;B.focus();}
B.onclick=open;by('chgx').onclick=shut;by('chga').onclick=add;by('chgq').oninput=draw;by('chgp').onkeydown=by('chgn').onkeydown=function(e){if(e.key==='Enter'){e.preventDefault();add();}};
P.addEventListener('mousedown',function(e){if(e.target===P)shut();});P.addEventListener('keydown',function(e){if(e.key==='Escape'){shut();return;}
 if(e.key==='Tab'){var F=[].filter.call(P.querySelectorAll('button,input,select'),function(x){return x.offsetParent!==null&&!x.disabled;}),a=F[0],z=F[F.length-1];if(e.shiftKey&&document.activeElement===a){e.preventDefault();z.focus();}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus();}}});
[].forEach.call(P.querySelectorAll('[data-k]'),function(b){b.onclick=function(){k=b.getAttribute('data-k');ed=0;say(true,'');draw();};});})();</script>"""
