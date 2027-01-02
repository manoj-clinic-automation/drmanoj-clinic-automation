#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1809.py <live folder> <to folder> -- anchored edits to lab_dthpay.py: the owner's Excel button and its address. lab_dthxl.py is a new file."""
import hashlib
import os
import sys

b = open(os.path.join(sys.argv[1], "lab_dthpay.py"), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == "0d38a5e6", "lab_dthpay.py not at its pin"
t = b.decode("utf-8")
for a, z in (
    ("TOP = None  ", """XL = None                                                                  # S1809: lab_dthxl, the month's DTH Excel, the owner's alone
TOP = None  """),
    ("""    h = TOP(c, u, T) if TOP else ""
""", """    h = TOP(c, u, T) if TOP else ""
    try:
        h += XL.box(u, BASE) if XL else ""                                 # S1809
    except Exception as ex:                                                # noqa: BLE001 -- the page without the button
        print("lab_dthpay: lab_dthxl: %r" % ex, file=sys.stderr)
"""),
    ("""    bp.add_url_rule(BASE + "/do", "s1521_do", do, methods=["POST"])
""", """    global XL
    try:                                                                   # S1809
        import lab_dthxl as XL                                             # noqa: PLC0415
        bp.add_url_rule(BASE + "/excel", "s1809_excel", frame(XL.get))
    except Exception as ex:                                                # noqa: BLE001 -- the pages without the Excel
        XL = None
        print("lab_dthpay: lab_dthxl NOT mounted: %r" % ex, file=sys.stderr)
    bp.add_url_rule(BASE + "/do", "s1521_do", do, methods=["POST"])
"""),
):
    assert t.count(a) == 1, (t.count(a), a[:70])
    t = t.replace(a, z)
if "\nimport sys\n" not in t:
    assert t.count("\nimport re\n") == 1
    t = t.replace("\nimport re\n", "\nimport re\nimport sys\n")
open(os.path.join(sys.argv[2], "lab_dthpay.py"), "wb").write(t.encode("utf-8"))
