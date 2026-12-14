#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1317.py -- runs walk_s1317.py on copies of the kit with one guard broken in each; every one must go red on
its own check. Then the old files (the kit's was/, the control proper): red on K1, K2, K3, K5.
  python3 control_s1317.py <to folder> <live folder> <agent lab_agent.py>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE, AGENT = [os.path.abspath(x) for x in sys.argv[1:4]]
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1317.py")
MUT = [  # name, file, old, new, the check that must go red
    ("c1 the DTH heartbeat over the lab PC's", "lab_door.py",
     "target = BEAT_FILE_DTH if _is_dth(label) else BEAT_FILE", "target = BEAT_FILE", "K1"),
    ("c2 the DTH laptop takes server jobs", "lab_door.py", "and kind in JOB_KINDS_S1317:", "and False:", "K2"),
    ("c3 copies thinned across both computers", "lab_door.py", "if str(n).startswith(pre)), now, mtime_of))",
     "if True), now, mtime_of))", "K3"),
    ("c4 the DTH copy's reader started as the NK one", "lab_door.py", '            env["LAB_SOURCES"] = "dthpc"\n',
     "            pass\n", "K4"),
    ("c5 the NK pass reads both computers", "lab_reader.py", 'else:\n    SOURCES = ("labpc",)\n',
     'else:\n    SOURCES = ("dthpc", "labpc")\n', "K5"),
    ("c6 the DTH pass into the NK database", "lab_reader.py",
     '    DB = os.environ.get("LAB_DTH_DB", os.path.join(DTH_HOME, "lab.db"))\n', "    pass\n", "K6"),
    ("c7 the DTH pass writes the NK health file", "lab_reader.py",
     '    HEALTH = os.path.join(DTH_HOME, "reader_health.json")\n', "    pass\n", "K6"),
]


def run(folder):
    p = subprocess.run([sys.executable, WALK, folder, LIVE, AGENT], capture_output=True, text=True, timeout=280)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, f, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1317_")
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
ok = all(("RED   %s " % k) in out for k in ("K1", "K2", "K3", "K5"))
reds += ok
print("%s the old files: K1, K2, K3, K5 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
