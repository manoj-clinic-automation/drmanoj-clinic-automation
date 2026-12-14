#!/usr/bin/env python3
"""S1323 mutants. python mutate_s1323.py <to darpan_kal.html> <out dir>"""
import os, sys
src = open(sys.argv[1], encoding="utf-8").read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {"m1_not_fixed": ("#s1323bar{position:fixed;top:0;", "#s1323bar{position:static;top:0;"),
     "m2_wrong_link": ('<a href="/portal/" id="s1323home">', '<a href="/finance/darpan" id="s1323home">'),
     "m3_over_sheet": ("left:0;right:0;z-index:9;", "left:0;right:0;z-index:30;"),
     "m4_page_touched": ('<h1 id="ttl">Sanjeevni — Kal ka hisaab</h1>', '<h1 id="ttl">Sanjeevni - Kal ka hisaab</h1>')}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".html"), "w", encoding="utf-8").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
