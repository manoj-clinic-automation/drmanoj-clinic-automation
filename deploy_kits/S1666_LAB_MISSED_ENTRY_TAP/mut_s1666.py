#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mut_s1666.py <to> <live> -- S1666's mutants: each a small wrong change to lab_missed_tap.py; the walk must go red for every one.
Prints 'MUTANTS n/m' (n = the mutants the walk caught)."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1666.py")
MUT = (
    ("yesterday opens today", 'q = ["din=kal"] if day == y else []', 'q = []'),
    ("Ayushman as IPD paid", 'if "AYUSH" in w or "AYUSH" in co:', 'if False:'),
    ("never fills a box", 'r"id=\'%s\' inputmode=\'numeric\'(?! value=)"', 'r"id=\'%s\' inputmode=\'numericX\'(?! value=)"'),
    ("entered still filled", "    if not still:\n", "    if not still and False:\n"),
    ("today's box without buttons", "        DR.rec_box = _rec_box(DR.rec_box)\n", "        pass\n"),
    ("switch ignored", "    return os.path.exists(OFF)\n", "    return False\n"),
    ("report buttons for any login", "if off() or not _W().may_rec(LS.user()):\n                return r\n            d = request",
     "if off():\n                return r\n            d = request"),
    ("report from any day", "            if d and d != y:\n", "            if False:\n"),
)
caught = 0
for name, a, b in MUT:
    d = tempfile.mkdtemp(prefix="m1666_")
    try:
        for x in os.listdir(TO):
            if x.endswith(".py"):
                shutil.copy2(os.path.join(TO, x), d)
        p = os.path.join(d, "lab_missed_tap.py")
        s = open(p, encoding="utf-8").read()
        if s.count(a) != 1:
            print("BROKEN %s: the text to change is there %d times" % (name, s.count(a)))
            continue
        open(p, "w", encoding="utf-8").write(s.replace(a, b, 1))
        r = subprocess.run([sys.executable, "-W", "ignore", "-B", WALK, d, LIVE], capture_output=True, text=True, timeout=600)
        reds = [ln[6:10].strip() for ln in r.stdout.splitlines() if ln.startswith("RED")]
        if reds:
            caught += 1
            print("CAUGHT %-28s red: %s" % (name, " ".join(reds)))
        else:
            print("ALIVE  %-28s %s" % (name, (r.stdout.splitlines() or ["?"])[-1]))
    finally:
        shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (caught, len(MUT)))
