#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1300.py -- runs walk_s1300.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old file (S1299's, the control proper): the walk must be red on P1 to P6.
  python3 control_s1300.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1300.py")
F = "lab_masters_page.py"
MUT = [  # name, old, new, the check that must go red
    ("m1 the sets fixed to five", "    MKA_SETS = MKA_BASE + tuple(added_sets(c))\n", "    MKA_SETS = MKA_BASE\n", "P10"),
    ("m2 an added package not in the model", "        m[\"pkgs\"].append(d)\n", "        pass\n", "P6"),
    ("m3 the group not given to the Estimate", "        if d.get(\"section\"):\n            e[\"section\"] = d[\"section\"]",
     "        if False:\n            e[\"section\"] = d[\"section\"]", "P8"),
    ("m4 a name already there accepted", "        if _sq(name) in _taken_names(m5):\n            return _bad(\"A package or set of"
     " this name is already there — open it instead.\")\n        grp = ", "        grp = ", "P7"),
    ("m5 Website right takes the master", "\"web\": d.get(\"webv\")", "\"web\": d.get(\"mastv\")", "P4"),
    ("m6 a camp-sheet set counted verified", "d[\"seed\"] = bool(d[\"v\"]) and who.startswith(SEED_WHO)",
     "d[\"seed\"] = False", "P2"),
    ("m7 Change drops the added mark", "        if d.get(\"added\"):\n            val[\"added\"] = True\n", "", "P8"),
    ("m8 a profile never beside its set", "(d for d in m5[\"mka\"] if _sq(d[\"key\"]) == _sq(x[\"name\"]))",
     "(d for d in m5[\"mka\"] if False)", "P2"),
    ("m9 a website-only package not grouped", "or _guess_section(", "or (lambda n: \"\")(", "P5"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1300_")
    for src in (LIVE, TO):                           # the live files first, the kit's new one over them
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
ok = all(("RED   P%d " % k) in out for k in range(1, 7))
reds += ok
print("%s the old file (S1299): P1 to P6 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
