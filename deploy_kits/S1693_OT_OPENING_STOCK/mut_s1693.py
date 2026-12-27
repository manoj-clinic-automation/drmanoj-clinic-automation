#!/usr/bin/env python3
"""mut_s1693.py · kit S1693 · the session's mutant run (read-only, need not be run on the box): seven small breaks of the kit's code,
each must turn walk_s1693.py red.   python3 mut_s1693.py --live <assetapp copy> --kit <kit folder>"""
import os, shutil, subprocess, sys, tempfile


def opt(k):
    return sys.argv[sys.argv.index(k) + 1]


LIVE, KIT = opt("--live"), opt("--kit")
M = [("M1 no opening found", "ot_store.py", "    out = {}\n    for iid, ms in by.items():", "    out = {}\n    for iid, ms in {}.items():"),
     ("M2 the opening shows a change figure", "ot_store.py", '"opening stock", None, r[6], "the one-time count"', '"opening stock", r[5], r[6], "the one-time count"'),
     ("M3 the count page not ordered", "ot_count.py", 'sorted(ls[k], key=lambda r: bool(r["done"])) if step == 1 else ls[k]', 'ls[k]'),
     ("M4 no 'baaki' on the heading", "ot_count.py", "(d+' / '+rs.length+' हो गए · '+(rs.length-d)+' बाकी')", "(d+' / '+rs.length+' हो गए')"),
     ("M5 the data step writes 0", "data_s1693.py", "SET qty=NULL, expiry=NULL,", "SET qty=0, expiry=NULL,"),
     ("M6 re-types not carried", "ot_store.py", "        while (j + 1 < len(ms)", "        while False and (j + 1 < len(ms)"),
     ("M7 the data step takes counted lines too", "data_s1693.py", "(counted_at IS NULL OR counted_at<?)", "(counted_at IS NULL OR counted_at<=? OR 1)")]
red = 0
for name, f, a, b in M:
    d = tempfile.mkdtemp(prefix="mut1693_")
    for g in ("ot_store.py", "ot_count.py", "data_s1693.py"):
        shutil.copy(os.path.join(KIT, g), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, name
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    o = subprocess.run([sys.executable, "-B", os.path.join(KIT, "walk_s1693.py"), "--live", LIVE, "--files", d, "--data", os.path.join(d, "data_s1693.py")],
                       capture_output=True, text=True).stdout
    ok = "RESULT RED" in o
    red += ok
    print(("RED  " if ok else "MISS ") + name)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d red" % (red, len(M)))
sys.exit(0 if red == len(M) else 1)
