#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mut_s1643.py <to> <live> -- S1643's mutants: each a small wrong change to lab_urine_later.py; the walk must go red for every one.
Prints 'MUTANTS n/m' (n = the mutants the walk caught)."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1643.py")
MUT = (
    ("window 14", "WINDOW = 7 ", "WINDOW = 14 "),
    ("kind must match", 'if b["ipd"] != r["ipd"] or', 'if b["ipd"] != r["ipd"] or b["kind"] != r["kind"] or'),
    ("reception's no ignored", 'if honour_no and r.get("rec_ans") == "no"', 'if False and r.get("rec_ans") == "no"'),
    ("reminder every tick", "state='open' AND pushed_at IS NULL\"", "state='open'\""),
    ("twice never told", "if abs(gross - s_all) <= 1:", "if abs(gross - s_all) <= -1:"),
    ("today's bill pending at once", 'if b["day"] >= t and not b["done"]:', 'if False:'),
    ("earlier bill taken as later", '<= (r["at0"] or r["day0"], r["bk0"].partition("|")[2]):', '<= ("", ""):'),
    ("same bill not closed", "if ur_done(b0, nm):", "if False:"),
)
caught = 0
for name, a, b in MUT:
    d = tempfile.mkdtemp(prefix="m1643_")
    try:
        for x in os.listdir(TO):
            if x.endswith(".py"):
                shutil.copy2(os.path.join(TO, x), d)
        p = os.path.join(d, "lab_urine_later.py")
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
