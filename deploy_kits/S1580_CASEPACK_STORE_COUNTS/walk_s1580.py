#!/usr/bin/env python3
"""walk_s1580.py <page> <live page> -- S1580_CASEPACK_STORE_COUNTS's walk on the box (the browser walk, 14 checks at 390 and 1366 px, ran in the build).
The page is the live page (S1579's) with the S1580 block alone added before </body>; S1578's and S1579's blocks untouched; every function it wraps or
calls is in the page; one door read (the Scan App's counts), nothing written. The control: the live page goes RED. Prints 'RESULT S1580 n/m'."""
import re, sys
new, live = sys.argv[1], sys.argv[2]
a = open(new, "rb").read().decode("utf-8"); L = open(live, "rb").read().decode("utf-8")
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(w)[:200]))
m = re.search(r'<script id="s1580-store">.*?</script>\n', a, re.S)
ok("F01 the S1580 block is in the page once", m is not None and a.count('id="s1580-store"') == 1)
blk = m.group(0) if m else ""
ok("F02 the page is the live page with the block alone added before </body>", bool(m) and a.replace(blk, "", 1) == L and a.index(blk) == L.index("</body>"))
ok("F03 S1578's and S1579's blocks are in the live page", L.count('id="s1578-otlib"') == 1 and L.count('id="s1579-otlib2"') == 1)
ok("F04 the functions it wraps are the page's (otPaint, otText, printDoc; escapeHtml)", all(re.search(r"\nfunction %s\(" % f, L) for f in ("otPaint", "otText", "printDoc", "escapeHtml")) and "otPaint=function" in L)
urls = set(re.findall(r"fetch\('([^']+)'", blk))
ok("F05 it reads one door, the Scan App's counts; no POST", urls == {"/scanapp/ot/store/api/counts"} and "method:" not in blk, urls)
ok("F06 otState read only through try", "try{ return otState; }" in blk and "window.otState" not in blk)
ok("F07 the elements it reads are in the live page (ot_libnote, otRows, caseModal, printArea)", all(('id="%s"' % i) in L or ("id='%s'" % i) in L or ("id=\'%s\'" % i) in L or ("n.id='%s'" % i) in L for i in ("otRows", "caseModal", "printArea")) and "ot_libnote" in L)
ok("F08 no confirm(), prompt() or alert()", not re.search(r"\b(confirm|prompt|alert)\(", blk))
print("RESULT S1580 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
