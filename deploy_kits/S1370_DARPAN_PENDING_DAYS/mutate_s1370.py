#!/usr/bin/env python3
"""S1370 mutants. python mutate_s1370.py <to dir> <out dir>: each mutant a folder holding the two files, one changed.
m* are judged by walk_s1370.py (the box and offline), j* by walk_s1370.js (offline, where node is)."""
import os, shutil, sys
src, out = sys.argv[1], sys.argv[2]
FILES = ("darpan_kal.py", "darpan_kal.html")
PY, HT = FILES
M = {"m1_to_recipient": (PY, 'if who[0] in ("staff", "owner") and not _s1370_off():\n            out["my_pending"]', 'if not _s1370_off():\n            out["my_pending"]'),
     "m2_entered_too": (PY, ' for d in _pending_days(con, ("owner", None)) if d["kind"] == "unlogged"]', ' for d in [dict(dict(expected_p=0, applied=1, online_provisional=0), **x) for x in _pending_days(con, ("owner", None))]]'),
     "m3_all_reminded": (PY, 'reminded=d["date"] in told)', 'reminded=bool(told))'),
     "m4_unsent_hidden": (PY, 'return dict(out, sheet_day=day) if out.get("unsent") else dict(out, n=0, sent=0, sheet_day=day)', 'return dict(out, n=0, sent=0, sheet_day=day)'),
     "m5_made_today_lost": (PY, "(today,)).fetchone():\n            return out\n        return dict(out, sheet_day=day)", "(today,)).fetchone():\n            pass\n        return dict(out, sheet_day=day)"),
     "m6_link_back": (HT, '<span id="stat"></span></div>', '<span id="stat"></span> <a href="/finance/darpan">din ka card</a></div>'),
     "m7_no_switch": (PY, 'if who[0] in ("staff", "owner") and not _s1370_off():', 'if who[0] in ("staff", "owner"):'),
     "j1_told_twice": (HT, 'const A=j.my_pending?a.asks.filter(x=>x.kind!=="remind"):a.asks;', 'const A=a.asks;'),
     "j2_always_kal": (HT, 'return DATE===yest()?"कल":dm1370(DATE);', 'return "कल";'),
     "j3_two_voices": (HT, 'const k=empty1370()&&document.getElementById("b27ok"); if(k) k.remove();', ''),
     "j4_refusal_lost": (HT, 'if(!o||!o.ok||!o.refused) return "";', 'return "";'),
     "j5_old_as_today": (HT, "(o.sheet_day?dm1370(o.sheet_day)+' ke order':'Aaj ke order')", "('Aaj ke order')"),
     "j6_ok_on_real_lost": (HT, "return B&&B.on&&B.locked&&!B.n_lines?B:null;", "return B&&B.on&&!B.n_lines?B:null;")}
for k, (f, a, b) in M.items():
    d = os.path.join(out, k); os.makedirs(d, exist_ok=True)
    for g in FILES:
        shutil.copyfile(os.path.join(src, g), os.path.join(d, g))
    t = open(os.path.join(d, f), encoding="utf-8").read(); assert t.count(a) == 1, (k, t.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(t.replace(a, b))
print("mutants:", " ".join(sorted(M)))
