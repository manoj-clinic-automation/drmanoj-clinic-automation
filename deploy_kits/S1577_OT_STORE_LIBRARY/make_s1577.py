#!/usr/bin/env python3
"""make_s1577.py <the box's asset_register.py> <block_s1577.py> <out asset_register.py>
The kit's asset_register.py made from the box's own bytes: its FROM pin checked, the S1577 block appended once. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "fe81dcc9e19ef8756711923e9859844a"
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"KIT_S1577" in a:
    print("ALREADY HOLDS S1577"); sys.exit(1)
t = a + open(blk, "rb").read()
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
