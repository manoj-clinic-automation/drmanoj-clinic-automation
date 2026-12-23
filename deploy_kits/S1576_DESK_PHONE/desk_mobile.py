#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""desk_mobile.py -- S1576_DESK_PHONE (the Scan App chat, session 763, 23-Dec-2026). NEW file, this project's.

HIS WORD 22:06 IST: on the phone the sorting desk opens a paper with no Back button, the phone's Back lands on the portal, and the scan is
a narrow band; the Fold has no proper picture; the lines and the places to fill should be more intuitive. His FINAL 22:25 IST on the
mock-up https://claude.ai/artifact/DYBByNJyTs8yHfQCoR2H4r -- the specification:
  1. The list: each waiting paper a card with a picture of its first page, its number, supplier, one line, a tag.
  2. A paper: '‹ Desk' and 'Next ›' on top; the phone's own Back goes to the list, never the portal; the scan full width as pictures of
     its pages (Turn, Full screen, 'page n of N'); 'What was read' as a card; 'Looks right — next ›'.
  3. Kind, where it goes, the lines: three steps (Check · Kind · Where); places as big tiles in their groups, the system's suggestion on
     top with 'Use this'; the rarer groups behind 'More places ▾'; the lines as cards; 'Save' always at the bottom.
  4. The Fold opened: the scan on the left, the form on the right, the waiting list from '☰ n waiting'.
The computer screen is not changed: everything here acts only below 1100 px wide.

WHAT IT IS: a part of the scan app, mounted by one guarded block of asset_register.py. It edits no other file and changes no data.
  - GET /desk/m/pages/<bid>              {"ok", "n"}: the scan's page count (pdfinfo; a picture is one page).
  - GET /desk/m/page/<bid>/<n>[?rot=]    one page as a JPEG, ~1400 px (pdftoppm; ImageMagick for a photo), turned by rot 0/90/180/270.
    Both: the same doors as the scan's own thumbnail (a scanning login, its own papers; Personal the owner's alone).
  - The desk page (endpoint s551_desk) carries one <style> and one <script> more, for the owner always and for everyone else while the
    switch desk.mobile is ON (the Switches card, OFF at install). The script reads the desk's own page; the desk's code is untouched.
"""
import functools
import os
import re
import subprocess
import sys

from flask import abort, jsonify, request

VERSION = "S1576"
AR = None
MOUNTED = False
SWITCH = "desk.mobile"


def _setting(db, key):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return (r[0] or "") if r else ""
    except Exception:                                                # noqa: BLE001
        return ""


def on_for(u):
    """The owner always; anyone else only while desk.mobile is ON."""
    if not u:
        return False
    if u["role"] == "owner":
        return True
    return _setting(AR.get_db(), SWITCH).strip().lower() == "on"


def _paper(bid):
    """The bill row a scanning login may see the scan of, and its file path; aborts as the thumbnail door does."""
    b = AR.get_db().execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b or not b["source_stored"]:
        abort(404)
    if not AR._staff_may_see(b, image=True) or AR._private_s544(b):
        abort(403)
    path = os.path.join(AR.UPLOAD_DIR, b["source_stored"])
    if not os.path.exists(path):
        abort(404)
    return b, path


def _is_pdf(path):
    return path.rsplit(".", 1)[-1].lower() == "pdf"


def page_count(path):
    if not _is_pdf(path):
        return 1
    try:
        p = subprocess.run(["pdfinfo", path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20)
        m = re.search(rb"^Pages:\s+(\d+)", p.stdout, re.M)
        if m:
            return max(1, int(m.group(1)))
    except Exception:                                                # noqa: BLE001
        pass
    try:
        raw = open(path, "rb").read()
        return max(1, len(re.findall(rb"/Type\s*/Page(?![s\w])", raw)))
    except OSError:
        return 1


def page_jpeg(path, n, rot):
    """One page as JPEG bytes, about 1400 px on its long side, turned by rot. b'' when it cannot be made."""
    try:
        if _is_pdf(path):
            p = subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-jpeg", "-jpegopt", "quality=82", "-scale-to", "1400", path],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=40)
            raw = p.stdout
            if rot and raw[:2] == b"\xff\xd8":
                q = subprocess.run(["convert", "jpg:-", "-rotate", str(rot), "-quality", "82", "jpg:-"], input=raw,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
                raw = q.stdout if q.stdout[:2] == b"\xff\xd8" else raw
        else:
            args = ["convert", path + "[0]", "-auto-orient"] + (["-rotate", str(rot)] if rot else []) + \
                   ["-resize", "1400x1400>", "-quality", "82", "jpg:-"]
            raw = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=40).stdout
    except Exception:                                                # noqa: BLE001
        raw = b""
    return raw if raw[:2] == b"\xff\xd8" else b""


def pages_view(bid):
    _b, path = _paper(bid)
    return jsonify(ok=True, n=page_count(path))


def page_view(bid, n):
    _b, path = _paper(bid)
    total = page_count(path)
    if n < 1 or n > total:
        abort(404)
    try:
        rot = int(request.args.get("rot") or 0)
    except ValueError:
        rot = 0
    rot = rot if rot in (0, 90, 180, 270) else 0
    raw = page_jpeg(path, n, rot)
    if not raw:
        abort(404)
    resp = AR.app.response_class(raw, mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "private, max-age=86400"
    return resp


def _inject(rv):
    try:
        if not on_for(AR.current_user()):
            return rv
        if isinstance(rv, str):
            i = rv.rfind("</body>")
            return rv if i < 0 else rv[:i] + SNIPPET + rv[i:]
        if hasattr(rv, "get_data") and (getattr(rv, "mimetype", "") or "").startswith("text/html"):
            t = rv.get_data(as_text=True)
            i = t.rfind("</body>")
            if i >= 0:
                rv.set_data(t[:i] + SNIPPET + t[i:])
        return rv
    except Exception as ex:                                          # noqa: BLE001 -- the desk is never broken by this
        print("S1576 desk_mobile: %s" % ex, file=sys.stderr)
        return rv


def init(ar):
    """Mount (once): the two picture doors, the desk page's wrap, the switch."""
    global AR, MOUNTED
    if MOUNTED:
        return VERSION
    AR = ar
    app = ar.app
    app.add_url_rule("/desk/m/pages/<int:bid>", "s1576_pages", ar.scan_reader(pages_view))
    app.add_url_rule("/desk/m/page/<int:bid>/<int:n>", "s1576_page", ar.scan_reader(page_view))
    v = app.view_functions.get("s551_desk")
    if v is not None and not getattr(v, "_s1576", False):
        @functools.wraps(v)
        def _desk(*a, **kw):
            return _inject(v(*a, **kw))
        _desk._s1576 = True
        app.view_functions["s551_desk"] = _desk
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(SWITCH, "Sorting desk on phone and Fold", "Sorting desk",
                        "Shavez gets the phone and Fold layout of the desk (you always have it; the computer screen is unchanged).", "off")
    except Exception as _ex:                                         # noqa: BLE001
        print("S1576 switch: %s" % _ex, file=sys.stderr)
    MOUNTED = True
    return VERSION


SNIPPET = r"""<!-- S1576_DESK_PHONE -->
<style id=s1576css>
html:not(.dm) #dmbar,html:not(.dm) #dmscan,html:not(.dm) #dmsteps,html:not(.dm) #dmnext,html:not(.dm) #dmsug,html:not(.dm) #dmmore,html:not(.dm) #list img.dmth{display:none!important}
html:not(.dm) #list .dmtx{display:contents}
@media (max-width:1100px){
html.dm,html.dm body{height:auto;overflow:auto}
html.dm #app{height:auto;min-height:100vh}
html.dm #app>.top{flex-wrap:wrap;gap:4px 12px}
html.dm #main{display:block}
html.dm #left{width:auto;border:0;background:transparent}
html.dm #left .hd,html.dm #unfold{display:none}
html.dm #list{overflow:visible;padding:8px 12px 12px}
html.dm #list .row{display:flex;gap:12px;align-items:flex-start;background:#fff;border:1px solid #d6dde6;border-radius:12px;margin:0 0 10px;padding:10px;min-height:120px}
html.dm #list .row img.dmth{width:76px;height:98px;object-fit:cover;object-position:top;flex:none;border-radius:6px;border:1px solid #d6dde6;background:#fbfaf7}
html.dm #list .row .dmtx{flex:1;min-width:0;display:flex;flex-direction:column;gap:3px}
html.dm #list .row .r1{font-size:15px}html.dm #list .row .r2{font-size:15px;font-weight:600}html.dm #list .row .r3{font-size:13.5px;color:#3d4a57}
html.dm #openf input{font-size:15px;padding:9px 10px}html.dm #openf .b{min-height:44px}
html.dm.dm-list #mid,html.dm.dm-list #right,html.dm.dm-list #dmbar{display:none}
html.dm.dm-paper #left{display:none}html.dm.dm-paper #app>.top{display:none}
#dmbar{display:flex;align-items:center;gap:8px;background:#3a5a78;color:#fff;padding:8px 10px;position:sticky;top:0;z-index:40}
#dmbar .dmb{color:#fff;background:rgba(255,255,255,.16);border:0;border-radius:8px;padding:0 12px;min-height:44px;font-size:15px;font-weight:600;font-family:inherit;white-space:nowrap}
#dmbar .dmt{flex:1;min-width:0;text-align:center;display:flex;flex-direction:column}#dmbar .dmt b{font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#dmbar .dmt span{font-size:13px;color:#eef3f8}
#dmbar #dmdraw{display:none}
html.dm #mid{padding:0;gap:0}html.dm #mid>div:first-child{display:none}
html.dm #scanbox{display:none}
#dmscan{display:none;background:#5a6470;padding:12px 12px 8px}
html.dm #dmscan{display:block}
#dmscan .dmpgs img{display:block;width:100%;height:auto;background:#fbfaf7;border-radius:6px;margin:0 0 8px;min-height:120px}
#dmscan .dmctl{display:flex;gap:8px;align-items:center}
#dmscan .dmctl button{white-space:nowrap;font-size:14px;padding:0 14px;min-height:44px;border-radius:8px;border:0;background:rgba(255,255,255,.18);color:#fff;font-family:inherit}
#dmscan .dmctl span{flex:1;text-align:right;font-size:13px;color:#e6ebf0}
html.dm #right{width:auto;border:0;background:#eef2f6;overflow:visible}
html.dm #panel{display:block}html.dm #fields{overflow:visible;padding:10px 12px;gap:10px}
html.dm #foot{position:sticky;bottom:0;z-index:30;padding:8px 12px 10px;box-shadow:0 -2px 8px rgba(20,40,70,.08)}
html.dm #save{min-height:50px;font-size:17px}
#dmsteps{display:flex;gap:6px}#dmsteps button{flex:1;font-size:13px;min-height:38px;border-radius:8px;border:1px solid #c9d2dc;background:#fff;color:#1f2a36;font-family:inherit}
#dmsteps button.on{background:#2b5d8a;color:#fff;border-color:#2b5d8a;font-weight:700}#dmsteps button.ok{background:#eaf3ec;border-color:#9cc5a6}
html.dm .dmcard{background:#fff;border:1px solid #d6dde6;border-radius:12px;padding:10px 12px}
html.dm #readbox{background:#fff;border-radius:12px;padding:10px 12px}html.dm #readbox>summary{white-space:normal;font-size:14px;line-height:1.5}
html.dm .kinds .b{min-height:40px;font-size:14px;padding:0 12px}
html.dm #groups{display:flex;flex-direction:column;gap:8px}html.dm .grp .gt{font-size:12.5px;font-weight:700;text-transform:none;letter-spacing:0;color:#3d4a57}
html.dm .grp .dests{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
html.dm .grp .d{min-height:44px;text-align:left;font-size:14px;border-radius:9px;padding:6px 10px;max-width:none!important;line-height:1.25}
html.dm .grp.dmrare{display:none!important}html.dm #groups.dmall .grp.dmrare,html.dm .grp.dmrare.dmhas{display:flex!important}
#dmmore{font-size:13.5px;background:none;border:0;color:#2b5d8a;text-decoration:underline;min-height:40px;text-align:left;padding:0;font-family:inherit}
#dmsug{display:flex;align-items:center;gap:8px;background:#eaf3ec;border:1px solid #9cc5a6;border-radius:10px;padding:8px 10px;font-size:13.5px;margin:6px 0}
#dmsug button{min-height:44px;padding:0 14px;border-radius:8px;border:0;background:#2b6e4f;color:#fff;font-size:14px;font-weight:700;font-family:inherit;white-space:nowrap}
html.dm .l715{border:1px solid #e1e7ee;border-radius:9px;padding:7px 9px;margin-bottom:6px;background:#fff}
#dmnext{display:block;width:100%;min-height:50px;border-radius:10px;border:0;background:#2b5d8a;color:#fff;font-size:16px;font-weight:700;font-family:inherit}
html.dm.dm-check .dmsort,html.dm.dm-check #foot{display:none!important}
html.dm.dm-sort #mid,html.dm.dm-sort .dmcheck,html.dm.dm-sort #dmnext,html.dm.dm-sort #dmnx{display:none!important}
#dmthumb{display:none;padding:2px 4px}#dmthumb img{width:34px;height:44px;object-fit:cover;object-position:top;border-radius:4px;background:#fbfaf7;display:block}
html.dm.dm-sort #dmthumb{display:inline-block}
}
@media (min-width:701px) and (max-width:1100px){
html.dm.dm-paper #main{display:flex;align-items:flex-start}
html.dm.dm-paper #mid{width:390px;flex:none;position:sticky;top:60px;max-height:calc(100vh - 60px);overflow:auto;background:#5a6470;display:flex!important}
html.dm.dm-paper #right{flex:1;min-width:0;background:#fff}
html.dm.dm-paper #dmsteps,html.dm.dm-paper #dmnext{display:none!important}
html.dm.dm-paper .grp .dests{grid-template-columns:repeat(2,minmax(0,1fr))}
#dmbar #dmdraw{display:inline-block}
html.dm.dm-drawer #left{display:block!important;position:fixed;left:0;top:60px;bottom:0;width:340px;z-index:50;background:#eef2f6;overflow:auto;box-shadow:4px 0 16px rgba(20,40,70,.2)}
}
</style>
<script>
(function(){
var MQ=window.matchMedia('(max-width:1100px)'),PH=window.matchMedia('(max-width:700px)');
var H=document.documentElement,base=location.pathname.replace(/\/desk\/?$/,'');
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
var st={view:'list',step:'check',id:0,want:false,rot:0,n:1,j:null,boot:/[?&]open=/.test(location.search)};
function cls(){var c=['dm','dm-'+st.view];if(st.view=='paper'){c.push('dm-'+(PH.matches?st.step:'both'));}
 if(st.drawer){c.push('dm-drawer');}H.className=MQ.matches?c.join(' '):'';
 var bb=$('dmback');if(bb){bb.textContent=(st.view=='paper'&&st.step=='sort'&&PH.matches)?'‹ Back':'‹ Desk';}}
function idFromScan(){var s=($('scan')&&$('scan').getAttribute('src'))||'';var m=s.match(/\/bills\/(\d+)\/file/);return m?+m[1]:0;}
function rows(){return Array.prototype.slice.call(document.querySelectorAll('#list .row'));}
function decorate(){rows().forEach(function(r){if(r.getAttribute('data-dm')){return;}r.setAttribute('data-dm','1');
 var id=r.getAttribute('data-id'),tx=document.createElement('span');tx.className='dmtx';
 while(r.firstChild){tx.appendChild(r.firstChild);}
 var im=document.createElement('img');im.className='dmth';im.loading='lazy';im.alt='';im.src=base+'/bills/'+id+'/thumb';im.onerror=function(){im.style.visibility='hidden';};
 r.appendChild(im);r.appendChild(tx);});}
function bar(){if($('dmbar')){return;}var b=document.createElement('div');b.id='dmbar';
 b.innerHTML='<button type=button class=dmb id=dmback>‹ Desk</button><button type=button class=dmb id=dmdraw>☰ <span id=dmn></span> waiting</button><div class=dmt><b id=dmst>—</b><span id=dmsub></span></div><button type=button class=dmb id=dmnx>Next ›</button><button type=button class=dmb id=dmthumb aria-label="See the scan again"><img alt="" id=dmthumbimg></button>';
 $('main').parentNode.insertBefore(b,$('main'));
 $('dmback').addEventListener('click',function(){if(history.state&&history.state.dm&&history.state.dm!='list'){history.back();}else{show('list');}});
 $('dmnx').addEventListener('click',next);
 $('dmthumb').addEventListener('click',function(){if(history.state&&history.state.dm=='sort'){history.back();}});
 $('dmdraw').addEventListener('click',function(){st.drawer=!st.drawer;cls();});}
function scanbox(){if($('dmscan')){return;}var d=document.createElement('div');d.id='dmscan';
 d.innerHTML='<div class=dmpgs id=dmpgs></div><div class=dmctl><button type=button id=dmturn>Turn ↻</button><button type=button id=dmfull>Full screen ⤢</button><span id=dmpn></span></div>';
 $('mid').appendChild(d);
 $('dmturn').addEventListener('click',function(){st.rot=(st.rot+90)%360;pages();});
 $('dmfull').addEventListener('click',function(){var s=$('scan').getAttribute('src');if(s&&s!='about:blank'){window.open(s,'_blank');}});}
function pages(){var id=st.id;if(!id){$('dmpgs').innerHTML='';return;}
 fetch(base+'/desk/m/pages/'+id,{credentials:'same-origin'}).then(function(r){return r.json();}).catch(function(){return{n:1};}).then(function(j){if(id!=st.id){return;}st.n=(j&&j.n)||1;
  var h='';for(var i=1;i<=st.n;i++){h+='<img loading=lazy alt="page '+i+' of the scan" src="'+base+'/desk/m/page/'+id+'/'+i+(st.rot?'?rot='+st.rot:'')+'">';}
  $('dmpgs').innerHTML=h;$('dmpn').textContent='page'+(st.n>1?'s':'')+' 1'+(st.n>1?'–'+st.n:'')+' of '+st.n;});}
function sections(){var f=$('fields');if(!f||f.getAttribute('data-dm')){return;}f.setAttribute('data-dm','1');
 var s=document.createElement('div');s.id='dmsteps';s.innerHTML='<button type=button data-st=check>1 Check</button><button type=button data-st=kind>2 Kind</button><button type=button data-st=where>3 Where</button>';
 f.insertBefore(s,f.firstChild);s.addEventListener('click',function(e){var b=e.target.closest('button');if(!b){return;}var w=b.getAttribute('data-st');
  if(w=='check'){if(st.step!='check'){history.back();}}else{goSort(w);}});
 ['flags','rn1140','readbox','status','paidline','cnon835'].forEach(function(k){if($(k)){$(k).classList.add('dmcheck');}});
 var kw=$('kinds')&&$('kinds').closest('#fields>div');if(kw){kw.classList.add('dmsort','dmcard');}
 var gw=$('groupsbox')&&$('groupsbox').closest('#fields>div');if(gw){gw.classList.add('dmsort','dmcard');}
 var n=document.createElement('button');n.type='button';n.id='dmnext';n.textContent='Looks right — next ›';f.appendChild(n);n.addEventListener('click',function(){goSort('kind');});
 var g=$('groupsbox'),sg=document.createElement('div');sg.id='dmsug';sg.style.display='none';g.insertBefore(sg,$('groups'));
 sg.addEventListener('click',function(e){if(e.target.closest('button')&&st.j&&st.j.dest){var b=document.querySelector('#groups .d[data-d="'+st.j.dest+'"]');if(b){b.click();}setTimeout(sug,50);}});
 var mo=document.createElement('button');mo.type='button';mo.id='dmmore';g.appendChild(mo);mo.addEventListener('click',function(){$('groups').classList.toggle('dmall');more();});
 g.addEventListener('click',function(){setTimeout(function(){sug();more();steps();},50);});
 $('kinds').addEventListener('click',function(){setTimeout(steps,50);});}
function names(){var o={};Array.prototype.forEach.call(document.querySelectorAll('#groups .d'),function(b){o[b.getAttribute('data-d')]=b.textContent;});return o;}
function sug(){var s=$('dmsug');if(!s){return;}var j=st.j;if(!j||!j.dest){s.style.display='none';return;}
 var b=document.querySelector('#groups .d[data-d="'+j.dest+'"]');if(!b){s.style.display='none';return;}var on=/\bon\b/.test(b.className);
 s.innerHTML='<span style="flex:1">Suggested: <b>'+esc(b.textContent)+'</b>'+(j.dest_line?'<br><span style="font-size:12px;color:#3d4a57">'+esc(j.dest_line)+'</span>':'')+'</span>'+(on?'<b style="color:#2b6e4f;white-space:nowrap">✓ chosen</b>':'<button type=button>Use this</button>');
 s.style.display='flex';}
function more(){var gs=Array.prototype.slice.call(document.querySelectorAll('#groups .grp'));var rare=0;
 gs.forEach(function(g,i){g.classList.toggle('dmrare',i>=2);g.classList.toggle('dmhas',!!g.querySelector('.d.on'));if(i>=2){rare++;}});
 var mo=$('dmmore');if(mo){mo.style.display=rare?'block':'none';var all=$('groups').classList.contains('dmall');
  mo.textContent=all?'Fewer places ▴':'More places ('+gs.slice(2).map(function(g){var t=g.querySelector('.gt');return t?t.textContent.split('—')[0].trim().toLowerCase():'';}).join(', ')+') ▾';}}
function steps(){var s=$('dmsteps');if(!s){return;}var kind=!!document.querySelector('#kinds .b.on'),dest=!!document.querySelector('#groups .d.on');
 Array.prototype.forEach.call(s.querySelectorAll('button'),function(b){var w=b.getAttribute('data-st');b.className='';
  if(w=='check'){b.className=st.step=='check'?'on':'ok';b.textContent=st.step=='check'?'1 Check':'1 Check ✓';}
  if(w=='kind'){b.className=(st.step=='sort'&&!kind)?'on':(kind?'ok':'');b.textContent=kind?'2 Kind ✓':'2 Kind';}
  if(w=='where'){b.className=(st.step=='sort'&&kind)?'on':(dest?'ok':'');b.textContent=dest?'3 Where ✓':'3 Where';}});}
function goSort(w){if(!PH.matches){var t=w=='where'?$('groupsbox'):$('kinds');if(t){t.scrollIntoView({block:'start'});}return;}
 if(st.step!='sort'){st.step='sort';history.pushState({dm:'sort'},'');cls();}steps();window.scrollTo(0,0);
 var t=w=='where'?$('groupsbox'):null;if(t){t.scrollIntoView({block:'start'});}}
function head(){var rs=rows(),i=-1;rs.forEach(function(r,k){if(+r.getAttribute('data-id')==st.id){i=k;}});
 $('dmst').textContent=($('hstamp').textContent||'—');$('dmsub').textContent=(i>=0?(i+1)+' of '+rs.length+' · ':'')+($('hwhen').textContent||'');
 $('dmn').textContent=rs.length;$('dmnx').style.visibility=(i>=0&&i<rs.length-1)?'visible':'hidden';}
function next(){var rs=rows(),i=-1;rs.forEach(function(r,k){if(+r.getAttribute('data-id')==st.id){i=k;}});
 if(i>=0&&i<rs.length-1){st.want='replace';rs[i+1].click();}}
function show(v){st.view=v;if(v=='list'){st.step='check';st.drawer=false;if(!history.state||history.state.dm!='list'){history.replaceState({dm:'list'},'');}}cls();
 if(v=='list'){var r=document.querySelector('#list .row.on');if(r&&r.scrollIntoView){r.scrollIntoView({block:'center'});}}}
function opened(){var id=idFromScan();if(!id){if(st.view=='paper'&&!$('panel').offsetParent){show('list');}return;}
 var fresh=id!=st.id;st.id=id;st.rot=0;
 if(fresh){$('dmthumbimg').src=base+'/bills/'+id+'/thumb';pages();fetch(base+'/desk/api/paper/'+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){if(id==st.id){st.j=j;sug();}}).catch(function(){});}
 if(st.want||st.boot){st.want=false;st.boot=false;st.drawer=false;
  if(st.view!='paper'){st.view='paper';history.pushState({dm:'paper'},'');}else if(history.state&&history.state.dm=='sort'){history.back();}
  st.step='check';}
 else if(st.view=='paper'){st.step='check';if(history.state&&history.state.dm=='sort'){history.back();}}
 cls();head();more();sug();steps();if(st.view=='paper'){window.scrollTo(0,0);}}
window.addEventListener('popstate',function(e){var v=(e.state&&e.state.dm)||'list';if(v=='list'){show('list');}else{st.view='paper';st.step=(v=='sort'?'sort':'check');cls();steps();window.scrollTo(0,0);}});
document.addEventListener('click',function(e){var r=e.target.closest&&e.target.closest('#list .row');if(r&&MQ.matches){if(!st.want){st.want=true;}if(+r.getAttribute('data-id')==st.id&&st.view!='paper'){st.want=false;st.view='paper';st.step='check';history.pushState({dm:'paper'},'');cls();head();window.scrollTo(0,0);}}},true);
function start(){if(!$('list')||!$('scan')){return;}bar();scanbox();sections();decorate();
 new MutationObserver(function(){decorate();head();}).observe($('list'),{childList:true});
 new MutationObserver(opened).observe($('scan'),{attributes:true,attributeFilter:['src']});
 new MutationObserver(function(){more();sug();steps();}).observe($('groups'),{childList:true,subtree:true,attributes:true,attributeFilter:['class']});
 history.replaceState({dm:'list'},'');if(st.boot&&idFromScan()){opened();}else{cls();}
 MQ.addEventListener?MQ.addEventListener('change',cls):MQ.addListener(cls);PH.addEventListener?PH.addEventListener('change',cls):PH.addListener(cls);}
if(document.readyState=='loading'){document.addEventListener('DOMContentLoaded',start);}else{start();}
})();
</script>
"""
