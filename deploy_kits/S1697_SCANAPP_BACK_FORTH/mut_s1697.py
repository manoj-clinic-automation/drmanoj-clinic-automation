#!/usr/bin/env python3
"""mut_s1697.py · kit S1697 · the session's mutant run (read-only, need not be run on the box): small breaks of portal_bar.py, each must
turn walk_s1697.py red.   python3 mut_s1697.py --live <assetapp copy> --kit <kit folder> --home-frame <the parent's home_frame.py>"""
import os, shutil, subprocess, sys, tempfile


def opt(k):
    return sys.argv[sys.argv.index(k) + 1]


LIVE, KIT, HF = opt("--live"), opt("--kit"), opt("--home-frame")
M = [("M1 no Back / Forward on the bar", "        return (BAR[:css] + \"#s1324bar span", "        return BAR\n        return (BAR[:css] + \"#s1324bar span"),
     ("M2 no pill for a login with no bar", "            piece, mark = pill(who), 'id=\"' + NAV_ID + '\"'", "            piece, mark = '', 'id=\"' + NAV_ID + '\"'"),
     ("M3 the pill on the owner's pages too", "        elif who and not _owner():", "        elif who:"),
     ("M4 the parent's switch not honoured", "        if HF is None or HF.off(HF.NAV):", "        if HF is None:"),
     ("M5 Dr Bhawna in Hindi", 'ENGLISH = ("bhawna",)', 'ENGLISH = ()'),
     ("M6 the pill shown on paper", "@media print{#' + NAV_ID + '{display:none!important}}", "@media screen{#' + NAV_ID + '{opacity:1}}"),
     ("M7 the pill kept inside a frame", "if(window.top!==window.self){", "if(false){")]
red = 0
for name, a, b in M:
    d = tempfile.mkdtemp(prefix="mut1697_")
    s = open(os.path.join(KIT, "portal_bar.py"), encoding="utf-8").read()
    assert s.count(a) == 1, name
    open(os.path.join(d, "portal_bar.py"), "w", encoding="utf-8").write(s.replace(a, b))
    o = subprocess.run([sys.executable, "-B", os.path.join(KIT, "walk_s1697.py"), "--live", LIVE, "--files", d, "--home-frame", HF],
                       capture_output=True, text=True).stdout
    ok = "RESULT RED" in o
    red += ok
    print(("RED  " if ok else "MISS ") + name)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d red" % (red, len(M)))
sys.exit(0 if red == len(M) else 1)
