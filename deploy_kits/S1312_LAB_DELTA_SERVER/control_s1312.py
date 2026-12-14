#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1312.py -- runs walk_s1312.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old files (the kit's was/, the control proper): red on D1 and R1.
  python3 control_s1312.py <to folder> <live folder> <agent lab_agent.py>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE, AGENT = [os.path.abspath(x) for x in sys.argv[1:4]]
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1312.py")
MUT = [  # name, file, old, new, the check that must go red
    ("m1 a kept update not marked as one", "lab_door.py", 'idx[name]["delta"] = True', 'idx[name]["delta"] = False', "D1"),
    ("m2 a key may send the other computer's names", "lab_door.py",
     "and not name.startswith(_own_prefix(label)):", "and False:", "D2"),
    ("m3 updates never thinned", "lab_door.py", "DELTA_KEEP_HOURS = 6\n", "DELTA_KEEP_HOURS = 6000\n", "D3"),
    ("m4 an update's partial log marks the lines it leaves out gone", "lab_reader.py",
     'lm = data.pop("lab_moniter", None)\n    n, new, ch = load_file(c, name, source, "DELTA.json", asof, data, live=False)',
     'lm = None\n    n, new, ch = load_file(c, name, source, "DELTA.json", asof, data, live=True)', "R2"),
    ("m5 an update of an unknown format read anyway", "lab_reader.py",
     'if not isinstance(j, dict) or j.get("format") != 1 or', 'if not isinstance(j, dict) or', "R3"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE, AGENT], capture_output=True, text=True, timeout=280)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, f, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1312_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy(os.path.join(TO, x), d)
    p = os.path.join(d, f)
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
ok = all(("RED   %s " % k) in out for k in ("D1", "R1"))
reds += ok
print("%s the old files: D1, R1 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
