#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1322.py -- runs walk_s1322.py on copies of the kit with one rule broken in each; every one must go red on its
own check. Then the old file (the kit's was/: no lab_bhawna), the control proper: red on B1-B6.
  python3 control_s1322.py <to folder> <live folder>   -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.join(HERE, "walk_s1322.py")
F = "lab_bhawna.py"
MUT = [
    ("m1 any login may read her feed", "return bool(u) and (LS.is_owner(u) or (W.on() and u in W.desk_logins()))",
     "return bool(u)", "B1"),
    ("m2 'Called' not kept", '        c.execute("INSERT OR IGNORE INTO lab_crit_call', '        0 and c.execute("INSERT OR IGNORE INTO lab_crit_call', "B3"),
    ("m3 Hb's panic limit lost", '(r"HAEMOGLOBIN|HEMOGLOBIN|^HB\\b|\\bHB\\b", None, 7.0, 20.0)',
     '(r"HAEMOGLOBIN|HEMOGLOBIN|^HB\\b|\\bHB\\b", None, 5.0, 20.0)', "B2"),
    ("m4 the bar for every login", "if not u or LS.is_owner(u) or u not in W.desk_logins() or not W.on():",
     "if not u:", "B6"),
    ("m5 the correction never reaches the lab", "                    add = _fix_cards(c, u)", "                    add = ''", "B5"),
    ("m6 out of range not red", "\" bad\" if (o or cr) else \"\"", "\" bad\" if cr else \"\"", "B4"),
    ("m7 a printed report counted pending", 'pend = [d for d in its if not d["printed"] and not d["over"]',
     'pend = [d for d in its if not d["over"]', "B2"),
]


def run(folder):
    p = subprocess.run([sys.executable, "-W", "ignore", WALK, folder, LIVE], capture_output=True, text=True, timeout=170)
    return p.stdout + p.stderr


reds, n = 0, 0
for name, old, new, want in MUT:
    n += 1
    d = tempfile.mkdtemp(prefix="c1322_")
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
ok = all(("RED   %s " % k) in out for k in ("B1", "B2", "B3", "B4", "B5", "B6"))
reds += ok
print("%s the old file: B1-B6 red" % ("RED  " if ok else "GREEN"))
print("CONTROL %d/%d red" % (reds, n))
