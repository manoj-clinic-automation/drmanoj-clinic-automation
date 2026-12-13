#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1303.py -- runs walk_s1303.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old file (S1295's, the control proper): the walk must be red on C1, C2 and C3.
  python3 control_s1303.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1303.py")
F = "lab_journey.py"
MUT = [  # name, old, new, the check that must go red
    ("q1 the top level only", '        tat = (src.get("sources") or {}).get("tat") or src.get("tat") or {}\n',
     '        tat = src.get("tat") or {}\n', "C1"),
    ("q2 the cache never follows the file", '    if _SRCSRL["sig"] == sig:\n', '    if _SRCSRL["sig"] is not None:\n', "C3"),
    ("q3 an in-house row counted SRL", '            if "SRL" in ("%s" % (x.get("by") or "")).upper():\n            '
     '    out.add(norm_name(x.get("name")))\n', '            out.add(norm_name(x.get("name")))\n', "C1"),
    ("q4 the SRL rows not added", "    if extra and not extra <= set(srl):\n        srl = set(srl) | extra\n", "", "C1"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1303_")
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
ok = all(("RED   %s " % k) in out for k in ("C1", "C2", "C3"))
reds += ok
print("%s the old file (S1295): C1, C2, C3 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
