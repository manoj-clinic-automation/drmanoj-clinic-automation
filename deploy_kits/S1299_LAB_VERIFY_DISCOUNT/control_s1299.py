#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1299.py -- runs walk_s1297.py (+ S1298 E15, E16 + S1299 E17, E18) on copies of the kit with one rule broken in each; every one must go red on
its own check. Then the old files (S1298's, the control proper): the walk must be red on E15, E17 and E18.
  python3 control_s1297.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1297.py")
MUT = [  # name, file, old, new, the check that must go red
    ("m1 discount on a package", "lab_journey_web.py", "if(x.k!=='package'){dsb+=x.r;}", "dsb+=x.r;", "E10"),
    ("m2 one source called agree", "lab_masters_page.py", "    if len(s) >= 2:\n        return \"all sources agree\"",
     "    if len(s) >= 1:\n        return \"all sources agree\"", "E2"),
    ("m3 members counted", "lab_journey_web.py", "x in codes_ok and x not in inside and", "x in codes_ok and", "E7"),
    ("m4 markup not escaped", "lab_journey_web.py", ".replace(\"</\", \"<\\\\/\")", "", "E12"),
    ("m5 his set overwritten", "lab_masters_page.py", " or (\"m_mka\", key, \"all\") in have:", ":", "E1"),
    ("m6 open to every login", "lab_journey_web.py", "    if not may_rec(u):\n        return closed(\"Reception — Lab\")\n"
     "    try:\n        c = J.con()\n    except Exception as ex:                                                # noqa: BLE001\n"
     "        return broken(\"Reception — Lab\", ex)\n    try:\n        try:\n            items, often",
     "    try:\n        c = J.con()\n    except Exception as ex:                                                # noqa: BLE001\n"
     "        return broken(\"Reception — Lab\", ex)\n    try:\n        try:\n            items, often", "E4"),
    ("m7 no name rule for fasting", "lab_journey_web.py", "return v if v is not None else bool(FAST_RX.search((n or \"\").upper()))",
     "return bool(v)", "E9"),
    ("m8 sub-lines counted", "lab_journey_web.py", "not any(y != x and x.startswith(y) and (y in codes_ok or len(y) == 6) for y in codes))",
     "True)", "E15"),
    ("m10 rupee amount uncapped", "lab_journey_web.py", "Math.min(Math.round(DAMT),dsb)", "Math.round(DAMT)", "E17"),
    ("m11 one source still agree", "lab_masters_page.py", "not r.get(\"agreed\") and len(_sources_of(r)) == 1:",
     "not r.get(\"agreed\") and len(_sources_of(r)) == 0:", "E18"),
    ("m12 group header counted", "lab_journey_web.py", "(y in codes_ok or len(y) == 6)", "True", "E15"),
    ("m9 every bracket shortened", "lab_journey_web.py", "if m and len(s[:m.start()].strip()) > 12:", "if m:", "E16"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, fn, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1297_")
    for src in (LIVE, TO):                           # the live files first, the kit's new ones over them
        for x in os.listdir(src):
            if x.startswith("lab_") and x.endswith(".py"):
                shutil.copy(os.path.join(src, x), d)
    p = os.path.join(d, fn)
    s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("BAD   %s (anchor found %d times)" % (name, s.count(old)))
        continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    out = run(d)
    red = ("RED   %s" % want) in out
    reds += red
    print("%s %s -> %s %s" % ("RED  " if red else "GREEN", name, want, "" if red else out[-300:]))
    shutil.rmtree(d, ignore_errors=True)
out = run(LIVE)
n += 1
ok = "RED   E15" in out and "RED   E17" in out and "RED   E18" in out
reds += ok
print("%s the old files (S1298): E15, E17 and E18 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
