#!/usr/bin/env python3
"""make_s1562.py <the box's asset_register.py> <block_s1562.py> <out asset_register.py>
The kit's asset_register.py made from the box's own bytes: its FROM pin checked, the S1562 block appended once. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "de3707e77e6fdb25173bbb281dbb9704"
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"KIT_S1562" in a:
    print("ALREADY HOLDS S1562"); sys.exit(1)
b = open(blk, "rb").read()
t = a + b
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
