#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1812.py <live folder> <to folder> -- anchored edits to lab_correct.py: a line settled on the owner's word stays closed while its two figures stay the same."""
import hashlib
import os
import sys

b = open(os.path.join(sys.argv[1], "lab_correct.py"), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == "d45fe253", "lab_correct.py not at its pin"
t = b.decode("utf-8")
for a, z in (
    (""" ON lab_fix (bkey)")
""", """ ON lab_fix (bkey)",
          "CREATE TABLE IF NOT EXISTS lab_fix_settled (key TEXT PRIMARY KEY, ours TEXT, lab TEXT, who TEXT, at TEXT, why TEXT)")          # S1812: closed once on his word
"""),
    ("""            print("lab_correct: the DTH entries were not read: %r" % ex, file=sys.stderr)
    return out
""", """            print("lab_correct: the DTH entries were not read: %r" % ex, file=sys.stderr)
    if J.has(c, "lab_fix_settled"):                                        # S1812: closed on the owner's word; another figure on either side brings the line back
        for k, ours, lab in c.execute("SELECT key, ours, lab FROM lab_fix_settled").fetchall():
            if k in out and (out[k]["ours"], out[k]["lab"]) == (ours, lab):
                del out[k]
    return out
"""),
):
    assert t.count(a) == 1, (t.count(a), a[:70])
    t = t.replace(a, z)
open(os.path.join(sys.argv[2], "lab_correct.py"), "wb").write(t.encode("utf-8"))
