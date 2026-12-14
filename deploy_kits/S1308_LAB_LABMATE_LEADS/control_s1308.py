#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1308.py -- runs walk_s1308.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old files (the kit's was/, the control proper): red on S1, S2, S3 and S4.
  python3 control_s1308.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1308.py")
MUT = [  # name, file, old, new, the check that must go red
    ("k1 Labmate never leads", "lab_journey.py", '    if lead() != "labmate":\n        return tiles, rows, seq\n',
     '    return tiles, rows, seq\n', "S1"),
    ("k2 no grace before 'not billed'", "lab_journey.py", "NOT_BILLED_HOURS = 3\n", "NOT_BILLED_HOURS = 0\n", "S2"),
    ("k3 the referrer not read", "lab_journey.py", '    r = ("%s" % (refby or "")).upper()\n', '    r = ""\n', "S3"),
    ("k4 a scheme bill given a centre", "lab_journey.py",
     '    if SCHEME_RX.search(("%s" % (company or "")).upper()):\n        return None\n', "", "S4"),
    ("k5 two candidates, the first taken", "lab_collect.py", "            out.append((src, ref, bd))\n    return out\n",
     "            out.append((src, ref, bd))\n    return out[:1]\n", "S4"),
    ("k6 the cron line not checked", "cron_s1308.py", "    if tagged != [a]:\n", "    if False:\n", "R1"),
]


def run(folder, walk=WALK):
    p = subprocess.run([sys.executable, walk, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, fname, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1308_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy(os.path.join(TO, x), d)
    for x in ("walk_s1308.py", "cron_s1308.py"):
        shutil.copy(os.path.join(HERE, x), d)
    p = os.path.join(d, fname)
    s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("BAD   %s (anchor found %d times)" % (name, s.count(old)))
        shutil.rmtree(d, ignore_errors=True)
        continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    out = run(d, os.path.join(d, "walk_s1308.py"))
    red = ("RED   %s " % want) in out
    reds += red
    print("%s %s -> %s %s" % ("RED  " if red else "GREEN", name, want, "" if red else out[-300:]))
    shutil.rmtree(d, ignore_errors=True)
out = run(os.path.join(HERE, "was"))
n += 1
ok = all(("RED   %s " % k) in out for k in ("S1", "S2", "S3", "S4"))
reds += ok
print("%s the old files: S1, S2, S3, S4 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
