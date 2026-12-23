#!/usr/bin/env python3
"""make_s1576.py <the box's asset_register.py> <block_s1576.py> <out asset_register.py>
The kit's asset_register.py made from the box's own bytes: its FROM pin checked, the S1576 block appended once. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "c9e52f546be205380f57419634baea27"
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"KIT_S1576" in a:
    print("ALREADY HOLDS S1576"); sys.exit(1)
t = a + open(blk, "rb").read()
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
