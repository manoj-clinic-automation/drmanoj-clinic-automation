#!/usr/bin/env python3
"""make_s1584.py <the box's asset_register.py> <block_s1584.py> <out asset_register.py>
The kit's asset_register.py made from the box's own bytes: its FROM pin checked, the S1584 block appended once. Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "bc562dd48f462f451d7b61bd16ccb95a"
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"KIT_S1584" in a:
    print("ALREADY HOLDS S1584"); sys.exit(1)
t = a + open(blk, "rb").read()
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
