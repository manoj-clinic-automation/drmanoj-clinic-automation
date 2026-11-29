"""make_s1003 -- kit S1003_REPEAT_ASKS_ONCE (the parent, S562, 29-Nov-2026; D1109 screen 5 of the six, FINAL).
Remakes /root/finance/parchi_desk.py from its live bytes (FROM fd60dc09, S1002's TO): on the X-ray / Proc slip, a line written
twice asks ONE question before Save -- a study with sides (two lines): "dono taraf ka X-ray hua?" [Haan -- Left + Right]
[Ek hi tha -- doosri hatao] (and, smaller, "Ek hi taraf -- do baar"); with no sides (or a third copy, or a 'B' line): "do baar hua?" [Haan -- do baar] [Ek hi tha --
doosri hatao]. The repeat is worked out afresh on every redraw; Save stays grey until it is answered and while a save is in
flight. Every anchor must be found exactly once, or nothing is written. Usage: make_s1003.py <FROM> <TO>"""
import hashlib, os, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, "rb").read()
if not hashlib.md5(raw).hexdigest().startswith("fd60dc09"):
    sys.exit("!! FROM is not fd60dc09 -- nothing written")
t = raw.decode("utf-8")
R = []
R.append(("""keep:["Dono rakhein","Keep both"],rem:["Yeh wali hatao","Remove this one"]""",
          """keep:["Dono rakhein","Keep both"],rem:["Yeh wali hatao","Remove this one"],"""
          """rep_side:["Yeh line do baar hai — dono taraf ka %s hua?","This line is here twice — was the %s done on both sides?"],"""
          """rep_lr:["Haan — Left + Right","Yes — Left + Right"],rep_one:["Ek hi tha — doosri hatao","Only one — remove the second"],"""
          """rep_two_q:["Yeh line do baar hai — do baar hua?","This line is here twice — was it done twice?"],"""
          """rep_two:["Haan — do baar","Yes — twice"],rep_help:["Haan dabane par parchi par likha jaayega: ","Yes will write on the slip: "],"""
          """save_wait:["Save (pehle upar jawab dein)","Save (answer above first)"],rep_same:["Ek hi taraf — do baar","Same side — twice"]"""))
R.append(("""function drawSel(){var el=$('sel');el.innerHTML='';var tot=0;""",
          """var xpBusy=false;   /* S1003 (D1109 screen 5): a save in flight */
function repOf(x,ix){return sel.some(function(y,iy){return iy<ix&&y.id===x.id&&(y.side===x.side||y.side===''||x.side==='');});}
function drawSel(){sel.forEach(function(x,ix){x.dup=!x.repok&&repOf(x,ix);});   /* S1003: the repeat worked out afresh */
 var el=$('sel');el.innerHTML='';var tot=0;"""))
R.append(("""  if(x.dup)h+='<div class="dupw">'+esc(x.n+(x.side?' '+x.side:''))+' '+w('dup')+'<br><button type="button" data-a="keep">'+w('keep')+'</button><button type="button" data-a="rm">'+w('rem')+'</button></div>';""",
          """  if(x.dup){var mates=sel.filter(function(y){return y.id===x.id;}),o=sel.filter(function(y,iy){return iy!==ix&&y.id===x.id;})[0];
   var sd2=x.ask&&mates.length===2&&x.side!=='B'&&o&&o.side!=='B';   /* S1003: a repeated line asks once -- both sides, or twice */
   h+='<div class="dupw">'+esc(w(sd2?'rep_side':'rep_two_q').replace('%s',x.k==='proc'?'procedure':'X-ray'))+'<br>'+
    (sd2?'<button type="button" data-a="lr">'+esc(w('rep_lr'))+'</button>':'<button type="button" data-a="keep">'+esc(w('rep_two'))+'</button>')+
    '<button type="button" data-a="rm">'+esc(w('rep_one'))+'</button>'+
    (sd2?'<button type="button" data-a="keep" style="font-weight:400">'+esc(w('rep_same'))+'</button>':'')+   /* e.g. before and after a reduction */
    (sd2?'<div class="sm">'+esc(w('rep_help')+x.n+' — Left · '+x.n+' — Right')+'</div>':'')+'</div>';}"""))
R.append(("""   if(a==='rm'){sel.splice(ix,1);}else if(a==='keep'){x.dup=false;}else if(a==='side'){""",
          """   if(a==='rm'){sel.splice(ix,1);}else if(a==='keep'){x.dup=false;x.repok=true;}
   else if(a==='lr'){var o2=sel.filter(function(y,iy){return iy!==ix&&y.id===x.id;})[0];   /* S1003: Left + Right */
    if(o2&&(o2.side==='R'||o2.side==='L')){x.side=o2.side==='R'?'L':'R';}
    else if(o2&&o2.side===''){if(x.side==='R'||x.side==='L'){o2.side=x.side==='R'?'L':'R';}else{o2.side='L';x.side='R';}}}
   else if(a==='side'){"""))
R.append((""" $('tot').hidden=!sel.length;$('tot').textContent=w('tot')+rs(tot);}
function saveXp(extra){""", """ $('tot').hidden=!sel.length;$('tot').textContent=w('tot')+rs(tot);
 var wait=sel.some(function(x){return x.dup;}),g=$('xp_go');g.disabled=wait||xpBusy;g.textContent=wait?w('save_wait'):t('save_xp');}   /* S1003 */
function saveXp(extra){"""))
R.append((""" $('xp_go').disabled=true;api('/finance/slips/desk/api/save',b).then(function(r){$('xp_go').disabled=false;""",
          """ xpBusy=true;$('xp_go').disabled=true;api('/finance/slips/desk/api/save',b).then(function(r){xpBusy=false;$('xp_go').disabled=false;"""))
R.append(("""  else{msg(false,r.err);if(r.state)draw(r.state);askFor('xp_ask',""",
          """  else{drawSel();msg(false,r.err);if(r.state)draw(r.state);askFor('xp_ask',"""))
for old, new in R:
    n = t.count(old)
    if n != 1:
        sys.exit("!! anchor found %d times (want 1): %r -- nothing written" % (n, old[:90]))
    t = t.replace(old, new)
_pins = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TO_PINS.md5")
if os.path.exists(_pins):
    want = dict(reversed(l.split()) for l in open(_pins) if l.strip()).get("to/parchi_desk.py")
    if not want or hashlib.md5(t.encode("utf-8")).hexdigest() != want:
        sys.exit("!! the remade TO is not the kit's (TO_PINS.md5) -- nothing written")
else:
    print("(no TO_PINS.md5 beside the patcher: the TO is not pinned here -- the installer compares it)")
open(dst, "wb").write(t.encode("utf-8"))
print("TO written", hashlib.md5(t.encode("utf-8")).hexdigest()[:8], len(R), "anchors")
