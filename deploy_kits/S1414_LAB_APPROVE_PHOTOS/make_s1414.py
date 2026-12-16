"""make_s1414.py <old dir> <new dir> -- bhawna_home.py, staff_home.py and xray_name_guard.py of S1414 from the live ones; every piece there exactly once."""
import re, sys
O, N = sys.argv[1:3]
def edit(f, pairs, ver=None):
    s = open(O + "/" + f, encoding="utf-8").read()
    for a, b in pairs:
        if s.count(a) != 1: raise SystemExit("%s: %d times: %s" % (f, s.count(a), a[:100]))
        s = s.replace(a, b)
    if ver:
        s, n = re.subn(r'(?m)^VERSION = "S1409"( +# )', r'VERSION = "S1414"\1S1414 (a critical value: approve in two taps, a corrected value not yet printed) + ', s)
        if n != 1: raise SystemExit("%s: VERSION" % f)
    open(N + "/" + f, "w", encoding="utf-8").write(s)
edit("bhawna_home.py", [
 ("t.appendChild(cl);}d.appendChild(t);\n", "t.appendChild(cl);}\n"
  "  if(x.corrected!==null&&typeof x.corrected!=='undefined'){var co=el('span',null,'now '+x.corrected+', not printed again yet');co.style.cssText='font-size:12px;font-weight:700';t.appendChild(co);}d.appendChild(t);   /* S1414 */\n"),
 ("var bt=el('button',null,'Called ✓');bt.type='button';bt.onclick=function(){if(!(typeof j.called_url==='string'&&j.called_url.indexOf('/finance/lab/')===0))return;bt.disabled=true;",
  "var bt=el('button',null,'Approve'),sure=0,hs;bt.type='button';bt.onclick=function(){if(!(typeof j.called_url==='string'&&j.called_url.indexOf('/finance/lab/')===0))return;   /* S1414: NK's door records her approval */\n"
  "   if(!sure){sure=1;bt.textContent='Sure? Approve';hs=setTimeout(function(){sure=0;bt.textContent='Approve';},6000);return;}clearTimeout(hs);bt.disabled=true;"),
 ("if(k&&k.ok){d.remove();}else{", "if(k&&k.ok){bt.textContent='Approved ✓';setTimeout(function(){d.remove();},1200);}else{"),
], 1)
edit("staff_home.py", [
 ("and takes a value off once the doctor has been called */", "and takes a value off when the corrected report is printed or the doctor approves it (S1414: no button here) */"),
 ("c1.appendChild(cl);}ch.appendChild(c1);});", "c1.appendChild(cl);}\n"
  "  if(x.corrected!==null&&typeof x.corrected!=='undefined'){var co=el('span',null,'अब '+x.corrected+', रिपोर्ट दोबारा नहीं छपी');co.style.cssText='font-size:12px;font-weight:700';c1.appendChild(co);}ch.appendChild(c1);});"),
], 1)
edit("xray_name_guard.py", [
 ("    hit = [c for c, p in ppl.items() if str(c) != frm and any(has(n) for n in p[\"names\"])]\n",
  "    hit = [c for c, p in ppl.items() if str(c) != frm and any(has(n) for n in p[\"names\"])]\n"
  "    if not hit:                                                     # S1414: a letter of a short word wrong, another word exact, and the ID one keystroke off\n"
  "        t0 = R.xray_id(row[\"orig_name\"])[0] or frm\n"
  "        hit = [c for c, p in ppl.items() if str(c) != frm and C._s791_near(t0, str(c)) and any(\n"
  "            len(words(n)) == len(w) >= 2 and any(x == y and len(x) >= 4 for x, y in zip(w, words(n))) and\n"
  "            all(difflib.SequenceMatcher(None, x, y).ratio() >= 0.7 for x, y in zip(w, words(n))) for n in p[\"names\"])]\n"),
 ("  python3 xray_name_guard.py --back                         moves everything this tool moved back (from the audit log)\n",
  "  python3 xray_name_guard.py --back [--from D] [--to D]     moves everything this tool moved back (from the audit log); the days are the photos' before the move\n"),
 ("            b, z = json.loads(r[\"before_json\"]), json.loads(r[\"after_json\"])\n",
  "            b, z = json.loads(r[\"before_json\"]), json.loads(r[\"after_json\"])\n            if not (\"--from\" not in a or b[\"day\"] >= since) or b[\"day\"] > until:\n                continue\n"),
])
