#!/usr/bin/env python3
"""make_s1385.py <dir with the live shavez_home.py> <out dir> -- S1385: the Call Console card made compact (his 18:47), from the live bytes."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
b = open(os.path.join(SRC, "shavez_home.py"), "rb").read()
if hashlib.md5(b).hexdigest() != "2ce9956cea913506e668c7de2d7abb98":
    sys.exit("!! shavez_home.py is %s, not 2ce9956c" % hashlib.md5(b).hexdigest()[:8])
h = b.decode("utf-8")


def one(s, a, z):
    if s.count(a) != 1:
        sys.exit("!! %d hits for %r" % (s.count(a), a[:90]))
    return s.replace(a, z)


def cut(s, a, z, new):
    if s.count(a) != 1 or s.count(z) != 1:
        sys.exit("!! cut: %d / %d hits for %r .. %r" % (s.count(a), s.count(z), a[:50], z[:50]))
    i, j = s.index(a), s.index(z)
    return s[:i] + new + s[j:]


h = one(h, 'VERSION = "S1382"      # S1382', 'VERSION = "S1385"      # S1385 (his 18:47): compact, for the phone; every WhatsApp under ONE line that opens in place\n# S1382')
# ---- the look
h = cut(h, ".awc{border:1px solid #D5DBE1", ".cgh{font-size:13px", '''.wr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 8px;align-items:center;border-top:1px solid #E3E7EB;padding:7px 0}.wr:first-child{border-top:0}
.wr .a1{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;font-weight:700;color:#1B1F24}.wr .nm{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.wr .wt{white-space:nowrap;font-size:12px}.wr .wt.rose{color:#B3261E}.wr .wt.amber{color:#8A5A00}
.wr .a2{font-size:12px;line-height:1.35;color:#4A5562;overflow-wrap:anywhere}.wr .a3{font-size:13px;line-height:1.35;color:#1B1F24;overflow-wrap:anywhere;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;cursor:pointer}.wr .a3.all{display:block}
.awg{display:flex;gap:6px}.awb{min-height:40px;padding:0 10px;border:1px solid #1F5FBF;border-radius:8px;background:#fff;color:#1F5FBF;font-size:12.5px;font-weight:700;display:flex;align-items:center;justify-content:center}.awb.pri{background:#1F5FBF;color:#fff}
''')
h = one(h, "details.cold>summary{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:11px 12px;min-height:44px;", "details.cold>summary{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 10px;min-height:42px;")
h = one(h, "gap:4px 6px;vertical-align:middle}", "gap:4px 6px;vertical-align:middle;margin:0 6px}")
h = one(h, "@media (max-width:640px){.ny{flex-wrap:wrap}.ny .t{flex:1 1 100%}.ny .chain{display:flex;width:100%;margin:3px 0}.ny .btn{margin-left:auto}}\n",
        '''@media (max-width:640px){.calls{padding:8px;gap:5px}.ny{padding:6px 7px;gap:7px}.ny .t{font-size:13px;line-height:1.3}.ny .t>div{display:inline}.ny .unk{font-size:10.5px;padding:0 6px}.ny .chain{display:flex;margin:1px 0;gap:2px 5px}.ny .chain .c span{font-size:12px}
.chain .ic,#clegend .ic{width:14px;height:14px}.ny .na{font-size:12px}.ny .t .sub{display:inline;font-size:12px}.ny .t .sub::before{content:" · "}.ny .n{font-size:12.5px}.btn{font-size:12px;padding:0 9px;min-height:40px;display:inline-flex;align-items:center}
#clegend{font-size:11px!important;gap:2px 10px!important}.cchip{padding:3px 8px;font-size:11.5px}.cgh{font-size:12.5px;margin:2px 0 0}}
''')
# ---- the drawing
h = one(h, "a.appendChild(document.createTextNode('  '));var ch=el('span','chain');", "var ch=el('span','chain');")
h = one(h, " if(l.text){a.appendChild(document.createTextNode('  '));a.appendChild(el('b','na',l.text));}", " if(l.text)a.appendChild(el('b','na',l.text));")
h = cut(h, "function cChat(r){", "function cPut(box,id,list,fn,max){", r'''function cChat(r){var k=r.card||{who:r.name||r.phone_h||'',phone_h:r.phone_h||'',last_h:'',n:1,text:'',media:r.msg||r.sub||''},w=el('div','wr'),t=el('div'),a=el('div','a1');t.style.minWidth='0';
 a.appendChild(el('span','nm',k.who||''));a.appendChild(el('span','wt '+(k.tone||''),k.wait_h||''));t.appendChild(a);
 t.appendChild(el('div','a2',[k.phone_h||'',k.last_h||'',Number(k.n)>1?(k.n+' messages'):''].filter(Boolean).join(' · ')));
 var m=[k.media||'',k.text?('“'+k.text+'”'):''].filter(Boolean).join(' · ');if(m){var x=el('div','a3',m);x.onclick=function(){x.classList.toggle('all');};t.appendChild(x);}if(k.tried)t.appendChild(el('div','a2',k.tried));w.appendChild(t);
 var g=el('div','awg');[['Reply','awb pri'],['Call','awb']].forEach(function(b){var q=el('a',b[1],b[0]);q.href=cu('wa');g.appendChild(q);});w.appendChild(g);return w;}
/* S1385: one line that opens in place and stays as he left it when the page refreshes itself */
var cF={};
function cFold(L,id,title,col){var D=el('details','cold'),S=el('summary'),t=el('span',null,title),q=el('span',null,cF[id]?'band karein':'dekhiye'),B=el('div');D.id='cf_'+id;D.open=!!cF[id];t.style.color=col;q.style.color='#1D5B8C';
 S.appendChild(t);S.appendChild(q);D.appendChild(S);D.addEventListener('toggle',function(){cF[id]=D.open;q.textContent=D.open?'band karein':'dekhiye';});D.appendChild(B);L.appendChild(D);return B;}
''')
h = one(h, ",cOpen=false,cMore={};", ",cMore={};")
h = cut(h, "cGroup(L,'Aaj ke WhatsApp · '", " });}\n/* ---- his own counts (this page's api) */", r'''
 if(wa.length)cPut(cFold(L,'wa','WhatsApp · '+[w1.length?('aaj '+w1.length):'',w0.length?('pichhle din '+w0.length):''].filter(Boolean).join(' · ')+' baaki','#1e7a45'),'wa',wa.slice().sort(function(a,b){return a.day<b.day?1:(a.day>b.day?-1:0);}),cChat,30);
 if(m0.length){var B=cFold(L,'m0','Pichhle din ke missed call · '+m0.length,'#b3261e'),days={};m0.forEach(function(r){(days[r.day]=days[r.day]||{h:r.day_h,m:[]}).m.push(r);});
  Object.keys(days).sort().reverse().forEach(function(y){cGroup(B,days[y].h||y,'#3B4642','m'+y,days[y].m,cMiss,20);});}
''')
compile(h, "shavez_home.py", "exec")
o = h.encode("utf-8")
open(os.path.join(OUT, "shavez_home.py"), "wb").write(o)
print("%s  shavez_home.py" % hashlib.md5(o).hexdigest())
