#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1302.py -- runs walk_s1302.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old file (S1299's, the control proper): the walk must be red on B1 to B8.
  python3 control_s1302.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1302.py")
F = "lab_journey_web.py"
MUT = [  # name, old, new, the check that must go red
    ("k1 the discount on a package", "    dsb = sum(x[\"r\"] for x in sel if x[\"k\"] != \"package\")\n", "    dsb = sub\n", "B2"),
    ("k2 the page's amount trusted", "            if abs(float(j.get(\"amt\")) - amt) > 0.5:", "            if False:", "B5"),
    ("k3 no name for a later day", "    if slot != \"now\" and len(name) < 2:", "    if False:", "B5"),
    ("k4 the Save not tied to the booking",
     "        h = h.replace(\"{a:'save',kind:'lab',\", \"{a:'save',bk:%d,kind:'lab',\" % b[\"id\"], 1)\n", "", "B3"),
    ("k5 the booking never arrives", "UPDATE lab_booking SET state='arrived'", "UPDATE lab_booking SET state='open'", "B4"),
    ("k6 any date taken", "    if d < t or d > t + dt.timedelta(days=BOOK_AHEAD):", "    if False:", "B6"),
    ("k7 a cancelled booking still listed", "now = _bk_rows(c, \"state='open' AND day>=? AND day<=?\"",
     "now = _bk_rows(c, \"state<>'arrived' AND day>=? AND day<=?\"", "B8"),
    ("k8 any login may book", "    if not may_rec(u):\n        return _bad(\"ये आपके लिए नहीं\", 403)\n    try:\n        c = J.con()\n",
     "    try:\n        c = J.con()\n", "B8"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1302_")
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
ok = all(("RED   B%d " % k) in out for k in range(1, 9))
reds += ok
print("%s the old file (S1299): B1 to B8 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
