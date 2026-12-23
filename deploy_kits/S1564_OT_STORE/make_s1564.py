#!/usr/bin/env python3
"""make_s1564.py <the box's asset_register.py> <block_s1564.py> <out asset_register.py>
The kit's asset_register.py made from the box's own bytes: its FROM pin checked, the S1564 block appended once. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "3ef64c4f9a4724f9f18b5a8eadfe7d6c"
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"KIT_S1564" in a:
    print("ALREADY HOLDS S1564"); sys.exit(1)
b = open(blk, "rb").read()
t = a + b
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
