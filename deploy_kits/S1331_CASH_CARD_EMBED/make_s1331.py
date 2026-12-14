#!/usr/bin/env python3
"""make_s1331.py FROM_bhawna_home.py FROM_owner_console.html OUTDIR -- S1331 (the parent, S704, 14-Dec-2026; his 13:52 'add sanjivni new card'):
Sanjeevni's own cash card (kit S1328, /finance/darpan/kal/card, same origin) embedded
  (1) on Dr Bhawna's home in place of the 'Sanjeevni cash -- receive' tile body;
  (2) on his console in place of the Needs-you line 'Darpan's cash not marked received' (the line comes back if the card does not load).
Her Portal home bar is kept OFF the card page (it is inside a frame). Each edit must match exactly once, else STOP."""
import sys, os

def once(s, old, new, what):
    n = s.count(old)
    if n != 1:
        sys.exit("STOP: %s matched %d times" % (what, n))
    return s.replace(old, new)

bh = open(sys.argv[1], encoding="utf-8").read()
oc = open(sys.argv[2], encoding="utf-8").read()
out = sys.argv[3]

# ---- bhawna_home.py
bh = once(bh, 'VERSION = "S1326"  # S1321 + S1326 (no Check karein bar for her)',
          'VERSION = "S1331"  # S1321 + S1326 (no Check karein bar for her) + S1331 (Sanjeevni\'s cash card embedded on her home)', "VERSION")
bh = once(bh, 'BAR_PREFIXES = ("/finance/petty", "/finance/darpan/kal", "/finance/lab", "/finance/mine/")\n',
          'BAR_PREFIXES = ("/finance/petty", "/finance/darpan/kal", "/finance/lab", "/finance/mine/")\n'
          'BAR_SKIP = ("/finance/darpan/kal/card",)   # S1331: the cash card is drawn inside a frame on her home -- no bar inside it\n', "BAR_SKIP")
bh = once(bh, 'or not request.path.startswith(BAR_PREFIXES):\n',
          'or not request.path.startswith(BAR_PREFIXES) or request.path.startswith(BAR_SKIP):\n', "hook skip")
OLD_TILE = ('<a class="t snj" href="/finance/darpan/kal"><div style="display:flex;flex-direction:column;gap:1px"><span class=ttl style="color:#2E7D3A">Sanjeevni cash — receive</span>\n'
            ' <span class=l2 id=sdays>Reading…</span></div><span id=sn style="background:#2E7D3A;color:#fff;font-size:12px;font-weight:700;border-radius:999px;padding:2px 9px" hidden></span></a>\n')
NEW_TILE = ('<div class="t snj" id=snjc style="flex-direction:column;align-items:stretch;padding:4px">\n'
            ' <iframe id=cashf src="/finance/darpan/kal/card" title="Sanjeevni cash" style="border:0;width:100%;height:170px;display:block;border-radius:8px;background:transparent"></iframe>\n'
            ' <a id=snjold href="/finance/darpan/kal" hidden style="padding:6px 8px"><span class=ttl style="color:#2E7D3A">Sanjeevni cash — open Kal ka hisaab →</span></a>\n'
            '</div>\n')
bh = once(bh, OLD_TILE, NEW_TILE, "the Sanjeevni tile")
OLD_JS = (" var s=j.sanj||{},sd=document.getElementById('sdays'),sn=document.getElementById('sn');\n"
          " if(s.ok){if(!s.n){sd.textContent='Nothing pending';sn.hidden=true;}else{sd.textContent=s.days.slice(0,3).map(function(x){return dm(x.date)+' '+rs(x.handed_p);}).join(' · ')+(s.n>3?' · +'+(s.n-3)+' more':'');sn.textContent=s.n;sn.hidden=false;}}\n"
          " else sd.textContent='Could not be read just now';\n")
bh = once(bh, OLD_JS, "", "the old Sanjeevni line script")
OLD_GO = "tick();mine();lab();setInterval(function(){tick();mine();lab();},60000);\n"
NEW_GO = ("/* S1331: Sanjeevni's cash card -- its height from its own message; if it does not load, the old link instead */\n"
          "(function(){var f=document.getElementById('cashf'),o=document.getElementById('snjold');if(!f)return;\n"
          " window.addEventListener('message',function(e){if(e.origin!==location.origin||e.source!==f.contentWindow)return;var d=e.data||{};\n"
          "  if(d.kind==='s1328_height'){var h=Math.round(+d.h||0);if(h>20)f.style.height=Math.min(h+4,1400)+'px';}});\n"
          " f.addEventListener('load',function(){var ok=false;try{ok=/sanjeevni cash/i.test((f.contentDocument&&f.contentDocument.title)||'');}catch(x){}\n"
          "  if(!ok){f.hidden=true;if(o)o.hidden=false;}});})();\n" + OLD_GO)
bh = once(bh, OLD_GO, NEW_GO, "the start line")

# ---- owner_console.html
OLD_LINE = "  function line(l){\n"
NEW_LINE = ("  var S1331RX=/Darpan'?s cash not marked received/i;   // S1331: this Needs-you line becomes Sanjeevni's own cash card (kit S1328)\n"
            "  function cashLine(l){\n"
            "    var orig=line(Object.assign({},l,{s1331:1,ingrp:null,aid:null})), c=el('div','s1331');\n"
            "    if(l.aid)c.id=l.aid; if(l.ingrp){ c.setAttribute('data-g',l.ingrp); c.hidden=!openGroups[l.ingrp]; }\n"
            "    var f=document.createElement('iframe'); f.className='s1331f'; f.src='/finance/darpan/kal/card'; f.title='Sanjeevni cash';\n"
            "    f.style.cssText='border:0;width:100%;height:170px;display:block;border-radius:10px;margin:0 0 6px';\n"
            "    orig.hidden=true;\n"
            "    f.addEventListener('load',function(){ var ok=false; try{ ok=/sanjeevni cash/i.test((f.contentDocument&&f.contentDocument.title)||''); }catch(x){} if(!ok){ f.hidden=true; orig.hidden=false; } });\n"
            "    c.appendChild(f); c.appendChild(orig); return c;\n"
            "  }\n"
            "  window.addEventListener('message',function(e){ if(e.origin!==location.origin)return; var d=e.data||{}; if(d.kind!=='s1328_height')return;\n"
            "    var fs=document.querySelectorAll('iframe.s1331f'), i, h=Math.round(+d.h||0); if(h<=20)return;\n"
            "    for(i=0;i<fs.length;i++){ if(fs[i].contentWindow===e.source)fs[i].style.height=Math.min(h+4,1400)+'px'; } });\n"
            "  function line(l){\n"
            "    if(!l.s1331&&S1331RX.test((l.b||'')+' '+(l.text||'')))return cashLine(l);\n")
oc = once(oc, OLD_LINE, NEW_LINE, "function line")
OLD_INT = "setInterval(function(){ if(!document.hidden&&!document.querySelector('details.sub2[open]')){"
NEW_INT = ("setInterval(function(){ if(!document.hidden&&!document.querySelector('details.sub2[open]')"
           "&&!(document.activeElement&&document.activeElement.className==='s1331f')){")
oc = once(oc, OLD_INT, NEW_INT, "the 2-minute refresh (not while he is typing in the cash card)")

os.makedirs(os.path.join(out, "finance"), exist_ok=True)
open(os.path.join(out, "finance", "bhawna_home.py"), "w", encoding="utf-8", newline="").write(bh)
open(os.path.join(out, "finance", "owner_console.html"), "w", encoding="utf-8", newline="").write(oc)
print("made: bhawna_home.py, owner_console.html")
