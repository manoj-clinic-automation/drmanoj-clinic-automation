#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1304.py -- runs walk_s1304.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old lab_door.py (S1281's, the control proper, kit's was/): the walk must be red on C1 and C3-C17.
  python3 control_s1304.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1304.py")
F = "lab_collect.py"
MUT = [  # name, old, new, the check that must go red
    ("m1 the switch ignored", '    return W.on() and str(LS.setting("lab.collect.on", "0")).strip() == "1"\n',
     '    return W.on()\n', "C2"),
    ("m2 a slip twice", "def slip_taken(c, slip, day):\n", "def slip_taken(c, slip, day):\n    return None\n", "C4"),
    ("m3 the mobile on screen", '    m = re.sub(r"\\D", "", m or "")\n    return (m[:2] + "XXXX" + m[-4:]) if len(m) >= 8 else m\n',
     '    return m\n', "C12"),
    ("m4 the tap not linked", "                    if pe:\n                        link(c, pe, sid, u)\n",
     "                    if pe:\n                        pass\n", "C7"),
    ("m5 no link to Labmate's bill", '    if not J.has(c, "bills"):\n        return 0\n', '    return 0\n', "C11"),
    ("m6 another's job", '            if r["staff"] != me:\n', '            if False:\n', "C13"),
    ("m8 the Lab tile not routed", '"s1284_check": _w_summary, "s1198_subah": _w_subah}', '"s1284_check": _w_summary}',
     "C22"),
    ("m7 no home alert", '    if not on():\n        return 0\n    n, now = 0, J.now()\n', '    return 0\n', "C15"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1304_")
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
WAS = os.path.join(HERE, "was")
out = run(WAS)
n += 1
ok = all(("RED   C%d " % k) in out for k in [1] + list(range(3, 18)))
reds += ok
print("%s the old lab_door.py (S1281): C1, C3-C17 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
