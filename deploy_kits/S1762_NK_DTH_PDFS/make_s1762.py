#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1762.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, each FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
EDITS = {
    "lab_dthpay.py": ("aeb3bf4b", [
        ('KIT = "S1522_LAB_DTHPAY_MONTH"\n', 'KIT = "S1762_NK_DTH_PDFS"\nTOP = None                                                                 # S1762: lab_dthpdf, on top of the statements page: all the PDFs at once\n'),
        ('    h = ""\n    if may_enter(u):\n        h += "<section><h2>%s</h2>%s<div class=f>', '    h = TOP(c, u, T) if TOP else ""\n    if may_enter(u):\n        h += "<section%s><h2>%s</h2>%s%s<div class=f>'),
        ('>%s</button></div></section>" % (T("नया statement", "A new statement"), stmt_form(T), HEADV, T("शुरू करें", "Start"))',
         '>%s</button></div>%s</section>" % (("",) + (T("नया statement", "A new statement"), "", stmt_form(T), HEADV, T("शुरू करें", "Start"), "") if not TOP else (                      # S1762: typed by hand, folded\n'
         '            " id=byhand", T("PDF न हो तो", "Without a PDF"), "<details><summary style=\'cursor:pointer;min-height:36px\'>%s</summary>" % T("Statement हाथ से लिखें", "Type a statement by hand"), stmt_form(T), HEADV, T("शुरू करें", "Start"), "</details>"))'),
    ]),
    "lab_door.py": ("e5ca4205", [
        ('    ("S1531", "lab_register", "S1521",', '    ("S1762", "lab_dthpdf", "S1521", "DTH\'s statements: all the PDFs at once, the kind and the month by the file\'s name"),\n    ("S1531", "lab_register", "S1521",'),
    ]),
}
for f, (pin, es) in EDITS.items():
    b = open(os.path.join(SRC, f), "rb").read()
    assert hashlib.md5(b).hexdigest()[:8] == pin, "%s is not at %s" % (f, pin)
    s = b.decode("utf-8")
    for a, z in es:
        assert s.count(a) == 1, "%s: %d times: %s" % (f, s.count(a), a[:70])
        s = s.replace(a, z)
    open(os.path.join(TO, f), "wb").write(s.encode("utf-8"))
    print(f, pin, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8])
