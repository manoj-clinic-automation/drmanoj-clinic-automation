#!/usr/bin/env python3
"""mutate_s1242.py <finance dir> <m1|m2|m3|m4> -- one deliberate fault in S1242's edits; the walk must go red on each."""
import sys, os
D, M = sys.argv[1], sys.argv[2]
F, A, B = {
    "m1": ("month_jobs.py", 'return _json_resp({"ok": True, "on": False, "n": 0})', 'return _json_resp({"ok": True, "on": False})'),
    "m2": ("aaj_duties.json", "c.month = (SELECT m FROM x)) AND COALESCE((SELECT s9.value FROM mj_setting s9 WHERE s9.key = 'gaadiyan.on' ORDER BY s9.id DESC LIMIT 1), '0') <> '1' THEN 1",
           "c.month = (SELECT m FROM x)) THEN 1"),
    "m3": ("aaj_seed.py", 'p["lines"].insert(ids.index("darpan.vehicle_check") + 1 if "darpan.vehicle_check" in ids else len(ids),', 'p["lines"].insert(len(ids),'),
    "m4": ("month_jobs.py", "    if gv_on(con):                                                     # S1242", "    if False:                                                          # S1242"),
}[M]
P = os.path.join(D, F)
s = open(P, encoding="utf-8").read()
assert s.count(A) == 1, (M, s.count(A))
open(P, "w", encoding="utf-8").write(s.replace(A, B))
print("MUTANT", M)
