#!/usr/bin/env python3
"""make_s1579.py <live casepack_page.html> <block_casepack_s1579.html> <out file> -- S1579_CASEPACK_PREOP_DISCHARGE (the parent, S765). The kit's page
made from the box's own bytes: its FROM pin checked, the S1579 block put in once just before the page's one </body>. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "c91fcc7c34c23db2b623c4cf614762c6"
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"s1578-otlib" not in a:
    print("S1578 IS NOT IN THE PAGE"); sys.exit(1)
if b"s1579-otlib2" in a:
    print("ALREADY HOLDS S1579"); sys.exit(1)
if a.count(b"</body>") != 1:
    print("ANCHOR %d" % a.count(b"</body>")); sys.exit(1)
b = open(blk, "rb").read().rstrip(b"\n") + b"\n"
i = a.index(b"</body>")
t = a[:i] + b + a[i:]
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
