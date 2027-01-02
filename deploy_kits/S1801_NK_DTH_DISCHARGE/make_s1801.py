#!/usr/bin/env python3
"""make_s1801.py <live dir> <to dir> -- anchored edits: lab_door.py mounts lab_dthdis after lab_slip; lab_slip.py's nightly deletion asks lab_dthdis what DTH has settled."""
import hashlib
import os
import sys

E = {"lab_door.py": ("3aac6f19", '    ("S1377", "lab_html_fix", None, "the one guard: every page\'s button code escaped"),\n',
                     '    ("S1801", "lab_dthdis", "S1482", "the DTH staff\'s discharge entry with the slip and its photo; the lab\'s check of it"),\n', True),
     "lab_slip.py": ("4a87e7a5", "    c = J.con()\n    try:\n        done, kept, left = purge(c, _days(",
                     "    import lab_dthdis as D                                                 # noqa: PLC0415 -- S1801: not before DTH's payment and any difference are settled\n"
                     "    c = J.con()\n    try:\n        done, kept, left = D.SL.purge(c, _days(", False)}
for n, (pin, a, b, before) in E.items():
    raw = open(os.path.join(sys.argv[1], n), "rb").read()
    assert hashlib.md5(raw).hexdigest()[:8] == pin, n + " is not at its pin"
    t = raw.decode("utf-8")
    assert t.count(a) == 1, n
    open(os.path.join(sys.argv[2], n), "wb").write(t.replace(a, b + a if before else b).encode("utf-8"))
