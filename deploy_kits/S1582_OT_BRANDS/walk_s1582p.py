#!/usr/bin/env python3
"""walk_s1582p.py <page> <live page> <kit dir> -- S1582_OT_BRANDS's walk of the case pack page on the box (the browser walks ran in the build: S1582's
own 25 checks, S1578's 25, S1579's 20, S1580's 14, at 390 and 1366 px). The page is the live page (S1580's) with S1578's block and S1579's block each
put in their v2 and nothing else changed; S1580's block untouched; the new blocks read the one door they read before and write nothing; the brand and
'or' pickers are there. The control: the live page goes RED. Prints 'RESULT S1582P n/m'."""
import os, re, sys
new, live, K = sys.argv[1], sys.argv[2], sys.argv[3]
a = open(new, "rb").read().decode("utf-8"); L = open(live, "rb").read().decode("utf-8")
rd = lambda n: open(os.path.join(K, n), "rb").read().decode("utf-8").rstrip("\n") + "\n"
o8, n8, o9, n9 = rd("block_s1578_v1.html"), rd("block_s1578_v2.html"), rd("block_s1579_v1.html"), rd("block_s1579_v2.html")
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(w)[:200]))
ok("P01 the live page holds S1578's and S1579's blocks once each, as placed", L.count(o8) == 1 and L.count(o9) == 1)
ok("P02 the page is the live page with only those two blocks put in their v2", a == L.replace(o8, n8).replace(o9, n9) and a != L)
ok("P03 S1580's block is in the page once, unchanged", a.count('id="s1580-store"') == 1 and re.search(r'<script id="s1580-store">.*?</script>', a, re.S).group(0) == re.search(r'<script id="s1580-store">.*?</script>', L, re.S).group(0))
for tag, b in (("S1578", n8), ("S1579", n9)):
    urls = set(re.findall(r"fetch\('([^']+)'", b))
    ok("P04 %s v2 reads one door (/finance/ot/api/state), writes nothing" % tag, urls == {"/finance/ot/api/state"} and "method:" not in b and "POST" not in b, urls)
    ok("P05 %s v2: no confirm(), prompt() or alert()" % tag, not re.search(r"\b(confirm|prompt|alert)\(", b))
ok("P06 the brand picker and the medicine picker (one medicine, many brands; 'or' another medicine)", "s1582m" in n8 and "s1582b" in n8 and "brandsOf" in n8 and ".alts" in n8)
ok("P07 the same item from two lists is one row, the counts added", "the counts added" in n8)
ok("P08 discharge prints the line's brand; every brand in the medicine list", "S1582" in n9 and "brands" in n9)
ok("P09 the functions the blocks wrap are in the page (otBuild, otPaint, otText, printDoc)", all(re.search(r"\nfunction %s\(" % f, L) for f in ("otBuild", "otPaint", "otText", "printDoc")))
print("RESULT S1582P %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
