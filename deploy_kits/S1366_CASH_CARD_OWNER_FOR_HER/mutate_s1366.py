#!/usr/bin/env python3
"""S1366 mutants of darpan_cash_card.js: each breaks ONE rule; walk_s1366.js (jsdom) must turn red. python mutate_s1366.py <to js> <out dir>"""
import os, sys
src = open(sys.argv[1], encoding="utf-8").read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_owner_still_blind": ("var canSave = d.handed_to === mine || owner;", "var canSave = d.handed_to === mine;"),
 "m2_owner_says_not_received": ("(nr || d.handed_to !== mine ? '' :", "(nr ? '' :"),
 "m3_anyone_saves": ("var canSave = d.handed_to === mine || owner;", "var canSave = true;"),
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".js"), "w", encoding="utf-8").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
