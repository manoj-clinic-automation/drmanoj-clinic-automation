#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1311.py -- runs walk_s1311.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old file (the kit's was/, the control proper): red on L1, L3 and L4.
  python3 control_s1311.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1311.py")
F = "lab_collect.py"
MUT = [  # name, old, new, the check that must go red
    ("n1 the clock in the stamp (a page would reload itself for ever)",
     '("staff_balance", "SELECT IFNULL(MAX(id),0) FROM staff_balance", "0")',
     '("staff_balance", "SELECT strftime(\'%s\',\'now\')||random()", "0")', "L2"),
    ("n2 the taps not in the stamp", '("lab_event", "SELECT IFNULL(MAX(id),0) FROM lab_event", "0")',
     '("lab_event", "SELECT 0", "0")', "L3"),
    ("n3 Labmate's copy not in the stamp", "\"SELECT IFNULL(MAX(CASE WHEN k='last_read' THEN v END),'') FROM settings\"",
     '"SELECT \'\'"', "L3"),
    ("n4 the Samples page not live", 'LIVE_PAGES = ("s1282_samples", ', 'LIVE_PAGES = (', "L4"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1311_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy(os.path.join(TO, x), d)
    p = os.path.join(d, F)
    s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("BAD   %s (anchor found %d times)" % (name, s.count(old)))
        shutil.rmtree(d, ignore_errors=True)
        continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    out = run(d)
    red = ("RED   %s " % want) in out
    reds += red
    print("%s %s -> %s %s" % ("RED  " if red else "GREEN", name, want, "" if red else out[-300:]))
    shutil.rmtree(d, ignore_errors=True)
out = run(os.path.join(HERE, "was"))
n += 1
ok = all(("RED   %s " % k) in out for k in ("L1", "L3", "L4"))
reds += ok
print("%s the old file: L1, L3, L4 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
