#!/usr/bin/env python3
"""mutate_s1263_ps.py <dir> <p1..p4> -- one fault in the copy's pipeline_status.py; each turns its own case red."""
import os, sys
p = os.path.join(sys.argv[1], "pipeline_status.py"); s = open(p, encoding="utf-8").read(); m = sys.argv[2]
SUB = {
 "p1": ('if not m.group(2).strip().lower().startswith("up to date"):', 'if False:'),                     # Q3
 "p2": ('            elif re.search(r"\\bup\\b|\\bconnected\\b", ln, re.I):\n                wifi = "connected"', '            elif False:\n                wifi = "connected"'),  # Q4
 "p3": ('"text": "" if re.search(r"\\\\|\\d+\\.\\d+\\.\\d+\\.\\d+", text) else text[:160],', '"text": rest[:160],'),   # Q6
 "p4": ('"waiting": len(re.findall(r"NEW [^:;]+:[^;]*not packed", rest))}', '"waiting": 0}'),              # Q5
}
a, b = SUB[m]
if s.count(a) != 1:
    sys.exit("mutant %s: anchor found %d times" % (m, s.count(a)))
open(p, "w", encoding="utf-8").write(s.replace(a, b)); print("mutant", m)
