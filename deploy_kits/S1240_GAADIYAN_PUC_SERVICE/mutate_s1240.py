#!/usr/bin/env python3
"""mutate_s1240.py <finance dir> <m1|m2|m3|m4> -- one deliberate fault in month_jobs.py's S1240 block; the walk must go red on each."""
import sys, os
D, M = sys.argv[1], sys.argv[2]
P = os.path.join(D, "month_jobs.py")
s = open(P, encoding="utf-8").read()
CUT = {
    "m1": ('or d <= (row["expiry"] or "")', 'or False'),
    "m2": ('r["paper"] == "pollution" and rid and r.get("renewal_id") == rid', 'rid'),
    "m3": ('if not S1240_KM_RE.match(km) or int(km) == 0:', 'if False:'),
    "m4": ('every = _s1240_int(r["every_months"]) or 6', 'every = 0'),
}[M]
assert s.count(CUT[0]) == 1, (M, s.count(CUT[0]))
open(P, "w", encoding="utf-8").write(s.replace(CUT[0], CUT[1]))
print("MUTANT", M)
