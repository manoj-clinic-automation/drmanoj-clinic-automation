#!/usr/bin/env python3
"""make_s1580.py <live casepack_page.html> <block_casepack_s1580.html> <out file> -- S1580_CASEPACK_STORE_COUNTS (the parent, S765). The kit's page
made from the box's own bytes: its FROM pin checked, the S1580 block put in once just before the page's one </body>. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "8dfb1edeec2a3ce2ca3ed9400f6d18b7"
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"s1579-otlib2" not in a:
    print("S1579 IS NOT IN THE PAGE"); sys.exit(1)
if b"s1580-store" in a:
    print("ALREADY HOLDS S1580"); sys.exit(1)
if a.count(b"</body>") != 1:
    print("ANCHOR %d" % a.count(b"</body>")); sys.exit(1)
b = open(blk, "rb").read().rstrip(b"\n") + b"\n"
i = a.index(b"</body>")
t = a[:i] + b + a[i:]
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
