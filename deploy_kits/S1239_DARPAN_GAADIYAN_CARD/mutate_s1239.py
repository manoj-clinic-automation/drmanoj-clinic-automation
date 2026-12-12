#!/usr/bin/env python3
"""mutate_s1239.py <finance dir> <m1|m2|m3|m4> -- one deliberate fault in month_jobs.py's S1239 block; the walk must go red on each."""
import sys, os
D, M = sys.argv[1], sys.argv[2]
P = os.path.join(D, "month_jobs.py")
s = open(P, encoding="utf-8").read()
CUT = {
    "m1": ("SELECT 1 FROM mj_gaadi_issue WHERE fixed_at='' AND kind='item' AND vehicle_id=? AND item=?", "SELECT 1 FROM mj_gaadi_issue WHERE 0 AND vehicle_id=? AND item=?"),
    "m2": ('return str(setting(con, "gaadiyan.on") or "0").strip() == "1"', 'return str(setting(con, "gaadiyan.on") or "1").strip() == "1"'),
    "m3": ("S1239_SVC_DAYS = 15 ", "S1239_SVC_DAYS = 0 "),
    "m4": ('if a == "0" and not ticked and not rep:', 'if False:'),
}[M]
assert s.count(CUT[0]) == 1, (M, s.count(CUT[0]))
open(P, "w", encoding="utf-8").write(s.replace(CUT[0], CUT[1]))
print("MUTANT", M)
