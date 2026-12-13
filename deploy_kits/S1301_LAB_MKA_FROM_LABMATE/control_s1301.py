#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1301.py -- runs walk_s1301.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old file (S1300's, the control proper): the walk must be red on Q1, Q2, Q4, Q5 and Q6.
  python3 control_s1301.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1301.py")
F = "lab_masters_page.py"
MUT = [  # name, old, new, the check that must go red
    ("n1 A-1 + not paired", "MKA_LABMATE[\"A1 plus\"] = \"G00S06T01\"\n", "pass\n", "Q1"),
    ("n2 the duplicate LFT made a set", " or x[\"code\"] in NOT_SETS:", ":", "Q3"),
    ("n3 a Labmate set not priced", "        m5[\"est\"].append({\"code\": \"MKA:\" + name,",
     "        (lambda *a: None)({\"code\": \"MKA:\" + name,", "Q2"),
    ("n4 a profile with no charge made a set", " or not x.get(\"rate\") or x[\"code\"] in NOT_SETS",
     " or x[\"code\"] in NOT_SETS", "Q3"),
    ("n5 no engineer's line", "        if d.get(\"verified\") and lp and lp.get(\"rate\") and r and not _close(lp[\"rate\"], r):",
     "        if False:", "Q5"),
    ("n6 Correct on a Labmate set not handled", "    if d is None or not d.get(\"from_lm\"):\n        return _api_s1300()",
     "    if True:\n        return _api_s1300()", "Q4"),
    ("n7 the Estimate's MKA row not told", "        MKA_SETS = tuple(MKA_SETS) + tuple(names)\n", "        pass\n", "Q2"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1301_")
    for src in (LIVE, TO):
        for x in os.listdir(src):
            if x.startswith("lab_") and x.endswith(".py"):
                shutil.copy(os.path.join(src, x), d)
    p = os.path.join(d, F)
    s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("BAD   %s (anchor found %d times)" % (name, s.count(old)))
        shutil.rmtree(d, ignore_errors=True)
        continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    out = run(d)
    red = ("RED   %s" % want) in out
    reds += red
    print("%s %s -> %s %s" % ("RED  " if red else "GREEN", name, want, "" if red else out[-300:]))
    shutil.rmtree(d, ignore_errors=True)
out = run(LIVE)
n += 1
ok = all(("RED   %s " % k) in out for k in ("Q1", "Q2", "Q4", "Q5", "Q6"))
reds += ok
print("%s the old file (S1300): Q1, Q2, Q4, Q5, Q6 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
