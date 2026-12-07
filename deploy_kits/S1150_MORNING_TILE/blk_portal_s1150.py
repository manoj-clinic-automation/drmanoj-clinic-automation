# ================================================================ S1150 (S641, 07-Dec-2026; mock-up v6 FINAL, his 'Okay' 19:03 06-Dec; his 'build'
# 05:51 07-Dec): THE STAFF HOME'S BLUE TILE CARRIES TWO LINES -- "Subah ki entry . N baaki" (it opens the morning card, S1145) above
# "Aaj ka kaam . N baaki" (as before). Nothing is locked and no box is added: the morning line is drawn into the same tile, from the
# card's own door, only for a login that has a card on a card day while it is switched on. HIS VEHICLES TILE (S1144) gets its small
# line: today's scooty, bike and genset as the card reads them (owner only). Both are one script added to the home page; finance
# down or no card: the home exactly as before. A fault here: the home as before, and said.
S1150_JS = r"""<script>/* S1150 */(function(){
var t=document.getElementById('kaamTile');if(!t||document.getElementById('s1150row'))return;
fetch('/finance/subah/api/card',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
 var c=j&&j.ok&&j.card;if(!c||!c.open||!c.on||!c.total)return;
 var left=c.total-c.done,late=0;(c.lines||[]).forEach(function(s){if(!s.done&&s.late)late++;});
 var r=document.createElement('div');r.id='s1150row';r.setAttribute('role','link');
 r.style.cssText='font-size:17px;padding:0 0 10px;margin:0 0 10px;border-bottom:1px solid rgba(255,255,255,.25);cursor:pointer;'+(late?'color:#ffd0c9;font-weight:700':'');
 r.textContent='Subah ki entry '+(left?('· '+left+' baaki'+(late?(' · '+late+' late'):'')):'✓')+'  — kholiye →';
 function draw(){r.textContent='Subah ki entry '+(left?('· '+left+' baaki'+(late?(' · '+late+' late'):'')):'✓')+'  — kholiye →';}
 r.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();var w=window.open('/finance/subah','_blank');if(w){w.opener=null;}});
 t.insertBefore(r,t.firstChild);t.hidden=false;if(typeof window.s1005relayout==='function'){window.s1005relayout();}
 (c.lines||[]).forEach(function(s){if(s.done||!s.fetch)return;fetch(s.fetch,{credentials:'same-origin'}).then(function(x){return x.ok?x.json():null;}).then(function(k){
  if(!k||k.open!==0)return;left--;if(s.late){late--;}draw();}).catch(function(){});});
}).catch(function(){});})();
(function(){var as=document.querySelectorAll('a[href$="/scanapp/rm/vehicles"]');if(!as.length)return;
fetch('/finance/subah/api/owner',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
 if(!j||!j.ok||!j.open||!j.lines)return;var N={scooty:'Scooty',bike:'Bike',genset:'Genset'},p=[];
 ['scooty','bike','genset'].forEach(function(k){var s=j.lines[k];if(s){p.push(N[k]+' '+(s.done?'✓':(s.late?'✗':'·')));}});
 if(!p.length)return;Array.prototype.forEach.call(as,function(a){var d=document.createElement('div');d.className='s1150veh';d.style.cssText='font-size:13px;margin-top:4px;opacity:.9';
 d.textContent='Today: '+p.join(' · ');a.appendChild(d);});
}).catch(function(){});})();</script>"""


def _s1150_add_js():
    global PORTAL_HTML
    if "/* S1150 */" in PORTAL_HTML:
        return
    if PORTAL_HTML.count("</body>") != 1:
        raise RuntimeError("PORTAL_HTML has %d </body>" % PORTAL_HTML.count("</body>"))
    PORTAL_HTML = PORTAL_HTML.replace("</body>", S1150_JS + "</body>", 1)


try:
    _s1150_add_js()
except Exception as _ex_s1150:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1150_sys                             # noqa: PLC0415
    _s1150_sys.stderr.write("portal S1150: the morning line was not added: %s\n" % _ex_s1150)


