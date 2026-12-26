#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mut_s1679.py <to> <live> -- S1679's mutants: each a small wrong change to lab_labno.py (and lab_missed_tap.py); the walk must go red for every one.
Prints 'MUTANTS n/m' (n = the mutants the walk caught)."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1679.py")
MUT = (
    ("lab_labno.py", "never fills the box", "if(j.lab&&j.lab.length==1&&l&&!typed){l.value=j.lab[0]}", "if(false){}"),
    ("lab_labno.py", "no question on another number", "        if other and not j.get(\"confirm\"):\n", "        if False:\n"),
    ("lab_labno.py", "not joined entry ignored", "    if r.get(\"kind\") != \"centre\" or not J.has(c, \"bills\"):\n        return set()", "    return set()"),
    ("lab_labno.py", "claimed bills offered", "    keys = (keys & set(bills)) - _claimed(c)", "    keys = keys & set(bills)"),
    ("lab_labno.py", "IPD not read", "    if ipd and indoor:\n        keys |=", "    if False:\n        keys |="),
    ("lab_labno.py", "held anyway", "                    if expected(c, str(j.get(\"day\") or \"\"), \"lab\", j.get(\"slip\")):\n                        return None",
     "                    pass"),
    ("lab_labno.py", "door open to all", "    if off() or not _W().may_rec(u):\n        return jsonify({\"ok\": False}), 403", "    if off():\n        return jsonify({\"ok\": False}), 403"),
    ("lab_labno.py", "refusal not near the button", "+ NEAR % _W().API", ""),
    ("lab_missed_tap.py", "no box today", 'bx = box(c) if request.args.get("din") == "kal" else box(c, J.today())', 'bx = box(c) if request.args.get("din") == "kal" else ""'),
    ("lab_missed_tap.py", "collector money ignored", '            if kind == "lab" and own:', '            if False:'),
)
import shutil                                                              # noqa: E402
if not shutil.which("node"):                                               # its only witness is L18, run where node is (the PC)
    MUT = tuple(m for m in MUT if m[1] != "never fills the box")
caught = 0
for fname, name, a, b in MUT:
    d = tempfile.mkdtemp(prefix="m1666_")
    try:
        for x in os.listdir(TO):
            if x.endswith(".py"):
                shutil.copy2(os.path.join(TO, x), d)
        p = os.path.join(d, fname)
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
