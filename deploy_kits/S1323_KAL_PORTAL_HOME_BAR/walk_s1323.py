#!/usr/bin/env python3
"""S1323_KAL_PORTAL_HOME_BAR walk. python walk_s1323.py <darpan_kal.html under test> <the live (old) darpan_kal.html>
Reads the two files only; serves nothing, writes nothing."""
import re, sys
new, old = open(sys.argv[1], encoding="utf-8").read(), open(sys.argv[2], encoding="utf-8").read()
R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))
bar = re.search(r'<div id="s1323bar">.*?</div>\n', new)
check("B1 the bar is there once, first thing in the body", new.count('id="s1323bar"') == 1 and "\n<body>\n<div id=\"s1323bar\">" in new)
check("B2 its one link is Portal home, to /portal/", bool(bar) and re.findall(r'href="([^"]+)"', bar.group(0)) == ["/portal/"] and "Portal home</a>" in bar.group(0))
css = re.search(r"#s1323bar\{([^}]*)\}", new)
c = css.group(1) if css else ""
check("B3 it stays at the top while the page scrolls (fixed, top 0)", "position:fixed" in c and "top:0" in c)
z = int((re.search(r"z-index:(\d+)", c) or [0, 999])[1])
check("B4 it sits under the order sheet (z 10) and the message line (z 20)", z < 10, "z=%d" % z)
check("B5 the page's first line clears it (body padding-top >= its height)", "body{padding-top:74px}" in new and "min-height:64px" in c)
check("B6 its colours are the mock-up's (green #0E6E5C, white button)", "background:#0E6E5C" in c and re.search(r"#s1323bar a\{[^}]*background:#fff", new) is not None)
rest = re.sub(r'<div id="s1323bar">.*?</div>\n', "", new, count=1)
rest = re.sub(r"\n\n /\* S1323_KAL_PORTAL_HOME_BAR.*?#s1323bar span\{[^}]*\}\n", "\n", rest, count=1, flags=re.S)
check("B7 everything else is the old page, byte for byte (scripts, styles, words)", rest == old, "differs" if rest != old else "")
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
