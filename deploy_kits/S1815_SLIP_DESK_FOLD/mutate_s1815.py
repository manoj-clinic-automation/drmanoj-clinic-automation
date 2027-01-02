#!/usr/bin/env python3
"""mutate_s1815.py <finance dir> <m1..m5> -- one fault put into the new page; the walk must go red on each."""
import sys
F, m = sys.argv[1] + "/parchi_desk.py", sys.argv[2]
M = {"m1": ("@media(min-width:600px) and (max-width:1100px) and (any-pointer:coarse){\nbody{font-size:16px}", "@media(min-width:600px) and (max-width:1100px){\nbody{font-size:16px}"),
     "m2": (".kinds button{flex:1;min-height:44px;font-size:15px}#b-xp>#q", ".kinds button{flex:1;min-height:30px;font-size:15px}#b-xp>#q"),
     "m3": ("q('.cx').addEventListener('click',function(){fixOpen(id);});", ""),
     "m4": ("main{max-width:none;padding:8px 10px 10px}", "main{max-width:none;padding:8px 10px 11px}"),
     "m5": ("\n}\n@media(min-width:600px) and (max-width:799px)", "\n@media(min-width:600px) and (max-width:799px)")}
a, b = M[m]
s = open(F, encoding="utf-8").read()
assert s.count(a) == 1, (m, s.count(a))
open(F, "w", encoding="utf-8").write(s.replace(a, b))
