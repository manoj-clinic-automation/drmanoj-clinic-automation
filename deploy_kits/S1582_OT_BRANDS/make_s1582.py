#!/usr/bin/env python3
"""make_s1582.py <live casepack_page.html> <block_s1578_v1> <block_s1578_v2> <block_s1579_v1> <block_s1579_v2> <out page> -- S1582_OT_BRANDS (the parent,
S765). The kit's page made from the box's own bytes: its FROM pin checked (S1580's); S1578's and S1579's blocks each found exactly once, byte for byte
as placed, and put in their v2; nothing else touched. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "0d265ff96ea89f2587e12f08037bd364"
src, a1, a2, b1, b2, out = sys.argv[1:7]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"S1582" in a:
    print("ALREADY HOLDS S1582"); sys.exit(1)
for old, new in ((a1, a2), (b1, b2)):
    o = open(old, "rb").read().rstrip(b"\n") + b"\n"; n = open(new, "rb").read().rstrip(b"\n") + b"\n"
    if a.count(o) != 1:
        print("BLOCK %s FOUND %d TIMES" % (old, a.count(o))); sys.exit(1)
    a = a.replace(o, n)
if b'id="s1580-store"' not in a:
    print("S1580 IS NOT IN THE PAGE"); sys.exit(1)
open(out, "wb").write(a)
print("MADE %s" % hashlib.md5(a).hexdigest())
