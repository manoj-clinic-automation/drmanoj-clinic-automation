#!/usr/bin/env python3
"""mutate_s1241.py <folder holding procroom.py> <m1|m2> -- one deliberate fault in S1241's block; its walk must go red on each."""
import sys, os
D, M = sys.argv[1], sys.argv[2]
P = os.path.join(D, "procroom.py")
s = open(P, encoding="utf-8").read()
CUT = {"m1": ('if str(day) >= today:', 'if False:'),
       "m2": ('if saved_use(db, s["ref"])[0] is not None:', 'if False:')}[M]
assert s.count(CUT[0]) == 1, (M, s.count(CUT[0]))
open(P, "w", encoding="utf-8").write(s.replace(CUT[0], CUT[1]))
print("MUTANT", M)
