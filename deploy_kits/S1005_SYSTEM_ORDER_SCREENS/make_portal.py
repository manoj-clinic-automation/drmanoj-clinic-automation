#!/usr/bin/env python3
"""S1005: the portal's System order box (the owner's home strip). FROM -> TO by exact, counted replacements. argv: FROM TO"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
R = []
# 1 the box, beside Expiry watch (hidden until its door says show)
a = '<a class="chipbox" href="/register/review"'
b = ('<a class="chipbox" id="chipSysBox" href="/finance/porders#today" target="_blank" rel="noopener" title="The system\'s medicine order of today (S1005)" hidden>\n'
     '      <div class="cv" id="chipSys">\\u2013</div><div class="cl" id="chipSysL">System order</div></a>\n    ' + a)
R.append((a, b))
# 2 the strip's columns when five boxes show (desktop widths only; a phone keeps its four-wide wrap)
a = "@media(min-width:901px){.strip.c3{grid-template-columns:minmax(320px,1.4fr) repeat(3,minmax(140px,1fr))}}   /* S657 */"
b = a + ("\n@media(min-width:901px){.strip.c5{grid-template-columns:minmax(300px,1.3fr) repeat(5,minmax(110px,1fr))}}   /* S1005 */"
         "\n@media(min-width:700px){.wrap .strip.c5{grid-template-columns:minmax(0,2fr) repeat(5,minmax(0,1fr))}}   /* S1005 */")
R.append((a, b))
# 3 the Expiry box hiding itself asks the one relayout (when present) instead of writing c3 on its own
a = "function off(){box.hidden=true; if(box.parentNode&&box.parentNode.classList)box.parentNode.classList.add('c3');}"
b = ("function off(){box.hidden=true; if(window.s1005relayout){window.s1005relayout();return;} "
     "if(box.parentNode&&box.parentNode.classList)box.parentNode.classList.add('c3');}")
R.append((a, b))
# 4 the box's own fetch, after the Expiry box's script
a = "/* S487: the staff's 'Aaj ka kaam' tile."
b = ("/* S1005 (D1150, K-B2): the System medicine order box -- today's list, final or not, from the porders unit's light door.\n"
     "   Not the owner, no list today, or the unit down: the box stays hidden. One relayout counts the boxes that show (3, 4 or 5). */\n"
     "window.s1005relayout=function(){\n"
     "  var box=document.getElementById('chipSysBox'); var st=box&&box.parentNode; if(!st||!st.classList)return;\n"
     "  var n=0; Array.prototype.forEach.call(st.querySelectorAll('.chipbox'),function(x){if(!x.hidden)n++;});\n"
     "  st.classList.remove('c3','c5'); if(n===3)st.classList.add('c3'); if(n===5)st.classList.add('c5');\n"
     "};\n"
     "(function(){\n"
     "  var box=document.getElementById('chipSysBox'), c=document.getElementById('chipSys'), l=document.getElementById('chipSysL');\n"
     "  if(!box||!c||!l)return;\n"
     "  fetch('/finance/porders/api/today/count',{credentials:'same-origin',cache:'no-store'})\n"
     "   .then(function(r){return r.ok?r.json():null;})\n"
     "   .then(function(d){\n"
     "     if(!d||!d.ok||!d.show)return;\n"
     "     c.textContent=d.n; l.textContent=d.final?('System order \\u00b7 final '+(d.at||'')):'System order \\u00b7 not final';\n"
     "     box.classList.toggle('due',!!d.due); box.hidden=false; window.s1005relayout();\n"
     "   })\n"
     "   .catch(function(){});\n"
     "})();\n" + a)
R.append((a, b))
for a, b in R:
    n = s.count(a)
    if n != 1:
        sys.exit("STOP: anchor found %d times: %r" % (n, a[:70]))
    s = s.replace(a, b, 1)
open(dst, "w", encoding="utf-8").write(s)
print("portal TO written: %d replacements" % len(R))
