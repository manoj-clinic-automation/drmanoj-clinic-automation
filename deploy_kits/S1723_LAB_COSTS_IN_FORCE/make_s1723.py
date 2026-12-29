#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1723.py <folder of the live files> <out folder> -- the two changed files of S1723_LAB_COSTS_IN_FORCE, by anchored edits (each anchor exactly once)."""
import hashlib
import os
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"lab_master.py": "589650eb", "lab_test_costs.py": "9b1aaa8b"}


def build(name, edits):
    b = open(os.path.join(SRC, name), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != FROM[name]:
        sys.exit("STOP: %s is not at %s" % (name, FROM[name]))
    t = b.decode("utf-8")
    for old, new in edits:
        if t.count(old) != 1:
            sys.exit("STOP: %s: an anchor occurs %d times: %r" % (name, t.count(old), old[:90]))
        t = t.replace(old, new)
    compile(t, name, "exec")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(t.encode("utf-8"))
    print(hashlib.md5(t.encode("utf-8")).hexdigest(), name)


# a cost written from a bill says which bill; one he types says the day, as before
build("lab_master.py", [('None if v is None else "Typed on %s." % _day(o["at"])', 'None if v is None else o.get("note") or "Typed on %s." % _day(o["at"])      # S1723: its own source')])
# the reader takes a zero for a D now and then: "2DX1ML" is 20 x 1 ml
build("lab_test_costs.py", [("            name, rate = M._clean(x[5]),", "            name, rate = re.sub(r\"\\b(\\d+)[DO](?=\\s*X\\s*\\d)\", r\"\\g<1>0\", M._clean(x[5])),")])
